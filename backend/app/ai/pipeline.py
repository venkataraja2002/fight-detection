import cv2
import numpy as np
import time
import os
import uuid
import math
import logging
import asyncio
from sqlalchemy.orm import Session

from app.ai.detector import YoloDetector
from app.ai.tracker import PersonTracker
from app.ai.activity_recognizer import ActivityRecognizer
from app.ai.suspicious_detector import SuspiciousDetector
from app.models.models import Event, PersonTrack, SystemSetting, Camera
from app.database.session import SessionLocal

logger = logging.getLogger("surveillance.pipeline")

class SurveillancePipeline:
    def __init__(self, camera_id: str = "CAM-01"):
        self.camera_id = camera_id
        self.detector = YoloDetector(conf_thresh=0.50)
        self.tracker = PersonTracker(max_age=30)
        self.activity_recognizer = ActivityRecognizer()
        self.suspicious_engine = SuspiciousDetector(conf_threshold=0.60, alert_cooldown=10)
        
        self.demo_mode = False
        self.video_source = "0"
        self.cap = None
        self.fps = 24.0
        self.last_frame_time = time.time()
        self.is_running = False

        # Directory for snapshot images and person crops
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.snapshots_dir = os.path.join(self.base_dir, "storage", "snapshots")
        self.crops_dir = os.path.join(self.base_dir, "storage", "crops")
        os.makedirs(self.snapshots_dir, exist_ok=True)
        os.makedirs(self.crops_dir, exist_ok=True)

    def set_source(self, source: str, is_demo: bool = False):
        self.video_source = source
        self.demo_mode = is_demo
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def _init_capture(self):
        if self.cap is not None and self.cap.isOpened():
            return True

        if self.demo_mode or not self.video_source or self.video_source == "demo":
            return True # Handled in synthetic generator

        source_val = 0 if self.video_source == "0" else self.video_source
        self.cap = cv2.VideoCapture(source_val)
        
        if not self.cap.isOpened():
            logger.warning(f"Unable to open video source {self.video_source}. Falling back to Demo Mode.")
            self.demo_mode = True
            return True
        return True

    def process_frame(self, frame: np.ndarray, db: Session = None):
        """
        Processes a single video frame through all AI layers.
        Annotates bounding boxes, detects activities, logs events if suspicious, and saves snapshots.
        """
        start_time = time.time()

        if frame is None or frame.size == 0:
            return None, {}

        h, w = frame.shape[:2]

        # 1. Person Detection (YOLOv8)
        detections = self.detector.detect(frame)

        # 2. Identity Tracking (ByteTrack / SORT)
        tracked_persons = self.tracker.update(detections)

        # 3. Activity Recognition
        activities = self.activity_recognizer.predict_activities(tracked_persons, start_time)

        # 4. Save live person bounding box crops
        detected_persons_payload = []
        for p in tracked_persons:
            tid = p["track_id"]
            bbox = p["bbox"]
            x1, y1, x2, y2 = bbox
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)

            crop_filename = f"crop_{tid}.jpg"
            if x2 > x1 and y2 > y1:
                crop_img = frame[y1:y2, x1:x2]
                if crop_img.size > 0:
                    crop_path = os.path.join(self.crops_dir, crop_filename)
                    cv2.imwrite(crop_path, crop_img)

            act_data = activities.get(tid, {})
            detected_persons_payload.append({
                "track_id": tid,
                "activity": act_data.get("activity", "Walking"),
                "status": act_data.get("status", "NORMAL"),
                "confidence": act_data.get("confidence", 0.90),
                "crop_url": f"/storage/crops/{crop_filename}"
            })

        # 5. Suspicious Activity Evaluation
        is_suspicious, alert_payload = self.suspicious_engine.evaluate(activities, self.camera_id)

        # 6. Save Snapshot & Database Event if alert triggered
        snapshot_filename = None
        if is_suspicious and alert_payload and alert_payload.get("is_new_event"):
            snapshot_filename = self._save_snapshot_and_db_event(frame, alert_payload, db)
            if snapshot_filename:
                alert_payload["snapshot_path"] = f"/storage/snapshots/{snapshot_filename}"

        # 7. Annotate Frame with Red (Suspicious) and Green (Normal) Bounding Boxes
        annotated_frame = self._annotate_frame(frame, tracked_persons, activities, is_suspicious)

        inference_ms = round((time.time() - start_time) * 1000.0, 1)

        # Build telemetry state
        telemetry = {
            "camera_id": self.camera_id,
            "persons_count": len(tracked_persons),
            "activity": self._get_overall_activity(activities),
            "status": "SUSPICIOUS" if is_suspicious else "NORMAL",
            "fps": round(self.fps, 1),
            "inference_ms": inference_ms,
            "timestamp": time.strftime("%H:%M:%S"),
            "active_alert": alert_payload if is_suspicious else None,
            "detected_persons": detected_persons_payload
        }

        return annotated_frame, telemetry

    def _get_overall_activity(self, activities: dict) -> str:
        if not activities:
            return "Walking"
        act_list = [v["activity"] for v in activities.values()]
        if "Fighting" in act_list:
            return "Fighting"
        if "Falling" in act_list:
            return "Falling"
        if "Loitering" in act_list:
            return "Loitering"
        if "Running" in act_list:
            return "Running"
        return "Walking"

    def _annotate_frame(self, frame: np.ndarray, tracked_persons: list, activities: dict, is_suspicious_global: bool):
        annotated = frame.copy()
        
        for person in tracked_persons:
            tid = person['track_id']
            x1, y1, x2, y2 = person['bbox']
            
            act_info = activities.get(tid, {'activity': 'Walking', 'status': 'NORMAL', 'confidence': 0.90})
            act_name = act_info['activity']
            status = act_info['status']
            conf = act_info['confidence']

            is_suspicious = (status == "SUSPICIOUS" or act_name in ["Fighting", "Falling", "Loitering"])

            # Color scheme: Red (#EF4444) for Suspicious, Emerald Green (#10B981) for Normal
            box_color = (68, 68, 239) if is_suspicious else (129, 185, 16) # BGR
            bg_color = (68, 68, 239) if is_suspicious else (129, 185, 16)

            # Draw Bounding Box (thick rectangle)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 3)

            # Person ID Header Label Box (Top Left of Box)
            id_text = f"Person {tid}"
            (w_id, h_id), _ = cv2.getTextSize(id_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(annotated, (x1, max(0, y1 - 30)), (x1 + w_id + 12, max(0, y1)), bg_color, -1)
            cv2.putText(annotated, id_text, (x1 + 6, max(18, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Activity & Status Badge (Bottom of Box or Inside Box)
            status_text = f"{act_name} {status}"
            (w_st, h_st), _ = cv2.getTextSize(status_text, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            
            label_y = y2 + 25 if y2 + 35 < annotated.shape[0] else y2 - 10
            cv2.rectangle(annotated, (x1, label_y - 22), (x1 + w_st + 16, label_y + 6), bg_color, -1)
            cv2.putText(annotated, status_text, (x1 + 8, label_y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        # Overlay System Header on Frame
        cv2.rectangle(annotated, (10, 10), (160, 42), (0, 0, 0), -1)
        cv2.circle(annotated, (25, 26), 6, (0, 0, 255) if is_suspicious_global else (0, 255, 0), -1)
        cv2.putText(annotated, "● LIVE", (38, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        cam_text = f"{self.camera_id} - Main Corridor"
        cv2.putText(annotated, cam_text, (15, annotated.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        time_text = time.strftime("%d-%m-%Y %H:%M:%S")
        cv2.putText(annotated, time_text, (annotated.shape[1] - 240, annotated.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return annotated

    def _save_snapshot_and_db_event(self, frame: np.ndarray, alert_payload: dict, db: Session = None):
        """
        Saves snapshot JPEG file to disk and logs Event record to SQLite database.
        """
        evt_uuid = f"EVT-{uuid.uuid4().hex[:6].upper()}"
        alert_payload["event_id"] = evt_uuid

        filename = f"{evt_uuid}.jpg"
        filepath = os.path.join(self.snapshots_dir, filename)

        # Annotate snapshot frame
        annotated_snapshot = frame.copy()
        cv2.putText(annotated_snapshot, f"ALERT: {alert_payload['activity']}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
        cv2.putText(annotated_snapshot, f"TIME: {alert_payload['timestamp']}", (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.imwrite(filepath, annotated_snapshot)

        # Save to database
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True

        try:
            db_event = Event(
                event_id=evt_uuid,
                camera_id=alert_payload["camera_id"],
                activity=alert_payload["activity"],
                status="SUSPICIOUS",
                confidence=alert_payload["confidence"],
                person_ids=alert_payload["person_ids"],
                location=alert_payload["location"],
                timestamp=alert_payload["timestamp"],
                snapshot_path=f"/storage/snapshots/{filename}"
            )
            db.add(db_event)
            db.commit()
            logger.info(f"Logged suspicious event {evt_uuid} to database.")
        except Exception as e:
            logger.error(f"Error saving event to database: {e}")
            if db:
                db.rollback()
        finally:
            if close_db:
                db.close()

        return filename

    def _get_mock_crop_avatar(self, track_id: str, activity: str) -> str:
        return f"https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80"

    def generate_synthetic_frame(self):
        """
        Generates realistic synthetic video frames showing persons walking or fighting
        for seamless Demo Mode operation when physical camera is unavailable.
        """
        img = np.zeros((720, 1280, 3), dtype=np.uint8)
        
        # Corridor background design
        cv2.rectangle(img, (0, 0), (1280, 720), (30, 35, 45), -1)
        cv2.line(img, (0, 500), (1280, 500), (60, 65, 75), 3)
        cv2.line(img, (400, 500), (200, 720), (50, 55, 65), 2)
        cv2.line(img, (880, 500), (1080, 720), (50, 55, 65), 2)
        
        # Title background
        cv2.putText(img, "SMART SURVEILLANCE CORRIDOR (DEMO MODE)", (40, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (180, 190, 200), 2)

        t = time.time()
        phase = math.sin(t * 0.5)

        # Draw Person 01 & 02 (Fighting with heavy overlap & rapid motion turbulence when phase > 0, smooth walking when phase <= 0)
        if phase > 0:
            # Fighting Scenario: Heavy overlapping boxes with rapid high-frequency movement turbulence
            p1_jitter = int(math.sin(t * 25) * 12)
            p2_jitter = int(math.cos(t * 30) * 12)

            # Person 01 (Fighting)
            cv2.rectangle(img, (540 + p1_jitter, 240), (670 + p1_jitter, 580), (45, 45, 65), -1)
            cv2.circle(img, (605 + p1_jitter, 280), 30, (180, 150, 130), -1) # Head
            cv2.line(img, (605 + p1_jitter, 310), (585 + p1_jitter, 420), (30, 30, 30), 12) # Body
            cv2.line(img, (585 + p1_jitter, 420), (665 + p1_jitter, 380), (180, 150, 130), 8) # Arm

            # Person 02 (Fighting)
            cv2.rectangle(img, (600 + p2_jitter, 250), (730 + p2_jitter, 590), (55, 55, 75), -1)
            cv2.circle(img, (665 + p2_jitter, 290), 30, (170, 140, 120), -1)
            cv2.line(img, (665 + p2_jitter, 320), (675 + p2_jitter, 430), (40, 40, 40), 12)
            cv2.line(img, (675 + p2_jitter, 430), (565 + p2_jitter, 370), (170, 140, 120), 8) # Arm
        else:
            # Walking Normal Scenario: Smooth, steady walking trajectory across corridor
            p1_x = int(320 + math.sin(t * 1.5) * 40)
            p2_x = int(780 - math.sin(t * 1.5) * 40)

            # Person 01 (Walking Normal)
            cv2.rectangle(img, (p1_x, 220), (p1_x + 120, 550), (45, 55, 65), -1)
            cv2.circle(img, (p1_x + 60, 260), 28, (180, 150, 130), -1)

            # Person 02 (Walking Normal)
            cv2.rectangle(img, (p2_x, 230), (p2_x + 110, 560), (55, 65, 75), -1)
            cv2.circle(img, (p2_x + 55, 270), 28, (170, 140, 120), -1)

        # Person 03 (Background walking normal)
        p3_x = int(180 + (t * 25) % 180)
        cv2.rectangle(img, (p3_x, 180), (p3_x + 80, 450), (40, 50, 60), -1)
        cv2.circle(img, (p3_x + 40, 210), 22, (180, 150, 130), -1)

        return img
