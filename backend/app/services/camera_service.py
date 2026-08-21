import cv2
import time
import asyncio
import logging
from typing import Generator
from sqlalchemy.orm import Session

from app.ai.pipeline import SurveillancePipeline
from app.websocket.manager import ws_manager

logger = logging.getLogger("surveillance.camera_service")

class CameraManager:
    def __init__(self):
        self.pipeline = SurveillancePipeline(camera_id="CAM-01")
        self.pipeline.set_source("0", is_demo=True) # Default to Demo Mode or Webcam fallback
        self.active_camera_id = "CAM-01"
        self._event_loop = None  # Will be set on startup by main.py

    def set_event_loop(self, loop: asyncio.AbstractEventLoop):
        """Store reference to FastAPI's running event loop for thread-safe broadcast."""
        self._event_loop = loop

    def apply_settings(self, confidence_threshold: float, alert_cooldown: int, loitering_threshold: int):
        """Propagate Admin Panel settings changes to the live AI pipeline."""
        self.pipeline.detector.conf_thresh = confidence_threshold
        self.pipeline.suspicious_engine.conf_threshold = confidence_threshold
        self.pipeline.suspicious_engine.alert_cooldown = alert_cooldown
        self.pipeline.activity_recognizer.loitering_threshold = loitering_threshold
        logger.info(f"Settings applied: conf={confidence_threshold}, cooldown={alert_cooldown}s, loiter={loitering_threshold}s")

    def get_latest_telemetry(self):
        # Generate dummy/synthetic frame if no feed
        frame = self.pipeline.generate_synthetic_frame()
        _, telemetry = self.pipeline.process_frame(frame)
        return telemetry

    def generate_mjpeg_stream(self):
        """
        Generator yielding MJPEG multipart frame bytes for browser video element.
        """
        cap = None
        is_demo = self.pipeline.demo_mode

        if not is_demo and self.pipeline.video_source != "demo":
            source_val = 0 if self.pipeline.video_source == "0" else self.pipeline.video_source
            cap = cv2.VideoCapture(source_val)

        try:
            while True:
                if cap is not None and cap.isOpened():
                    ret, frame = cap.read()
                    if not ret or frame is None:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # Loop video
                        continue
                else:
                    frame = self.pipeline.generate_synthetic_frame()

                annotated_frame, telemetry = self.pipeline.process_frame(frame)

                if annotated_frame is not None:
                    # Broadcast telemetry via WebSocket (thread-safe into FastAPI's event loop)
                    if self._event_loop and not self._event_loop.is_closed():
                        try:
                            asyncio.run_coroutine_threadsafe(
                                ws_manager.broadcast({
                                    "type": "telemetry",
                                    "data": telemetry
                                }),
                                self._event_loop
                            )
                        except RuntimeError:
                            pass  # Event loop may have shut down

                    ret, jpeg = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                    if ret:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
                
                time.sleep(0.04) # ~25 FPS
        except Exception as e:
            logger.error(f"Error in MJPEG stream generator: {e}")
        finally:
            if cap is not None:
                cap.release()

camera_manager = CameraManager()
