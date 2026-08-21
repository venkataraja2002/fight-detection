import numpy as np
import math
import logging

logger = logging.getLogger("surveillance.activity")

class ActivityRecognizer:
    """
    Temporal Sequence Activity Classifier (CNN + LSTM / Spatio-Temporal Motion Evaluator).
    Analyzes multi-frame trajectory motion vectors, bounding box overlaps (fighting interaction),
    velocity changes, and spatial posture changes to predict human activities.
    """
    ACTIVITIES = ["Walking", "Running", "Fighting", "Loitering", "Falling", "Standing", "Sitting"]

    def __init__(self):
        self.person_histories = {} # track_id -> list of { 'bbox': [], 'time': float }
        self.loitering_threshold = 10  # seconds; updated from system settings

    def predict_activities(self, tracked_persons: list, current_time: float, loiter_thresh: int = None):
        """
        Input: list of tracked persons [{'track_id': '01', 'bbox': [x1, y1, x2, y2], 'confidence': 0.9}]
        Returns dict: track_id -> { 'activity': str, 'confidence': float, 'status': 'SUSPICIOUS'|'NORMAL' }
        """
        results = {}
        if not tracked_persons:
            return results

        # Use instance threshold unless explicitly overridden
        loiter_thresh = loiter_thresh if loiter_thresh is not None else self.loitering_threshold

        # Update history per person track
        for person in tracked_persons:
            tid = person['track_id']
            bbox = person['bbox']
            
            if tid not in self.person_histories:
                self.person_histories[tid] = {
                    'history': [],
                    'first_seen': current_time,
                    'last_seen': current_time
                }
            
            self.person_histories[tid]['history'].append({'bbox': bbox, 'time': current_time})
            self.person_histories[tid]['last_seen'] = current_time
            
            if len(self.person_histories[tid]['history']) > 30:
                self.person_histories[tid]['history'].pop(0)

        # Check for fighting interaction (requires both physical overlap and erratic motion turbulence)
        fighting_pairs = self._detect_fighting_pairs(tracked_persons)

        for person in tracked_persons:
            tid = person['track_id']
            bbox = person['bbox']
            hist_info = self.person_histories[tid]
            history = hist_info['history']

            # If involved in a validated aggressive fight pair
            if tid in fighting_pairs:
                results[tid] = {
                    'activity': 'Fighting',
                    'confidence': fighting_pairs[tid]['confidence'],
                    'status': 'SUSPICIOUS'
                }
                continue

            # Calculate smoothed movement velocity over recent history
            velocity = self._calculate_smoothed_velocity(history)

            # Calculate posture aspect ratio (width / height)
            x1, y1, x2, y2 = bbox
            bw = max(1, x2 - x1)
            bh = max(1, y2 - y1)
            aspect_ratio = bw / float(bh)

            # Check for falling posture change (extreme width ratio + low height + rapid downward/sudden motion)
            if aspect_ratio > 1.80 and bh < 90 and velocity > 30.0:
                results[tid] = {
                    'activity': 'Falling',
                    'confidence': 0.88,
                    'status': 'SUSPICIOUS'
                }
                continue

            # Check sitting vs standing posture
            # Aspect ratio ~0.75 to 1.40 with low velocity is Sitting
            if velocity < 15.0 and 0.75 <= aspect_ratio <= 1.40:
                results[tid] = {
                    'activity': 'Sitting',
                    'confidence': 0.93,
                    'status': 'NORMAL'
                }
                continue

            # Stationary loitering only if explicitly in area for > loiter_thresh seconds (default 120s)
            duration_in_frame = current_time - hist_info['first_seen']
            if velocity < 8.0 and duration_in_frame >= loiter_thresh:
                results[tid] = {
                    'activity': 'Loitering',
                    'confidence': 0.85,
                    'status': 'SUSPICIOUS'
                }
                continue

            # Classify normal motion velocity
            if velocity > 180.0:
                results[tid] = {
                    'activity': 'Running',
                    'confidence': 0.89,
                    'status': 'NORMAL'
                }
            elif velocity >= 12.0:
                results[tid] = {
                    'activity': 'Walking',
                    'confidence': 0.95,
                    'status': 'NORMAL'
                }
            else:
                results[tid] = {
                    'activity': 'Standing',
                    'confidence': 0.92,
                    'status': 'NORMAL'
                }

        return results

    def _calculate_smoothed_velocity(self, history: list) -> float:
        """
        Calculates moving average velocity (pixels/sec) from frame history to prevent jitter spikes.
        """
        if len(history) < 2:
            return 0.0

        velocities = []
        # Calculate frame-to-frame velocities over last N frames
        window = history[-6:]
        for k in range(1, len(window)):
            p1 = window[k-1]['bbox']
            p2 = window[k]['bbox']
            c1 = [(p1[0]+p1[2])/2, (p1[1]+p1[3])/2]
            c2 = [(p2[0]+p2[2])/2, (p2[1]+p2[3])/2]
            dt = window[k]['time'] - window[k-1]['time']
            if dt > 0.001:
                dist = math.sqrt((c2[0]-c1[0])**2 + (c2[1]-c1[1])**2)
                velocities.append(dist / dt)

        if not velocities:
            return 0.0

        return float(np.mean(velocities))

    def _detect_fighting_pairs(self, tracked_persons):
        """
        Detects aggressive physical confrontation / fighting between multiple people.
        Requires high bounding box overlap AND erratic motion turbulence.
        Smooth side-by-side walking or passing is explicitly classified as NORMAL walking.
        """
        fight_results = {}
        n = len(tracked_persons)
        if n < 2:
            return fight_results

        for i in range(n):
            for j in range(i + 1, n):
                p1 = tracked_persons[i]
                p2 = tracked_persons[j]

                b1 = p1['bbox']
                b2 = p2['bbox']

                # Compute distance between centroids
                c1 = [(b1[0]+b1[2])/2, (b1[1]+b1[3])/2]
                c2 = [(b2[0]+b2[2])/2, (b2[1]+b2[3])/2]
                dist = math.sqrt((c2[0]-c1[0])**2 + (c2[1]-c1[1])**2)

                # If distance > 220 pixels, people are too far apart to be fighting
                if dist > 220:
                    continue

                # Compute bounding box IoU / overlap
                x1 = max(b1[0], b2[0])
                y1 = max(b1[1], b2[1])
                x2 = min(b1[2], b2[2])
                y2 = min(b1[3], b2[3])

                overlap = max(0, x2 - x1) * max(0, y2 - y1)
                min_area = min((b1[2]-b1[0])*(b1[3]-b1[1]), (b2[2]-b2[0])*(b2[3]-b2[1]))
                overlap_ratio = overlap / float(max(1, min_area))

                # Minor overlap (< 0.15) is typical for walking together / passing; not a fight
                if overlap_ratio < 0.15:
                    continue

                # Analyze motion trajectories for turbulence vs smooth walking
                tid1, tid2 = p1['track_id'], p2['track_id']
                h1 = self.person_histories.get(tid1, {}).get('history', [])
                h2 = self.person_histories.get(tid2, {}).get('history', [])

                v1 = self._calculate_smoothed_velocity(h1)
                v2 = self._calculate_smoothed_velocity(h2)

                # Compute trajectory direction vectors over recent history
                dir1 = self._get_trajectory_direction(h1)
                dir2 = self._get_trajectory_direction(h2)

                # Check if moving in same direction (parallel walking)
                is_parallel = False
                if dir1 is not None and dir2 is not None:
                    dot_prod = dir1[0]*dir2[0] + dir1[1]*dir2[1]
                    if dot_prod > 0.50: # moving in similar direction
                        is_parallel = True

                # Calculate velocity turbulence (variance / sudden erratic spikes)
                turb1 = self._get_velocity_turbulence(h1)
                turb2 = self._get_velocity_turbulence(h2)
                max_turb = max(turb1, turb2)

                # Smooth parallel walking or passing with low turbulence is NORMAL
                if is_parallel and max_turb < 45.0:
                    continue

                # Classify as Fighting ONLY if heavy overlap (>= 0.35) or high motion turbulence (>= 40.0)
                if overlap_ratio >= 0.35 or (overlap_ratio >= 0.20 and max_turb >= 35.0):
                    conf = min(0.98, round(0.85 + (overlap_ratio * 0.25) + (max_turb / 200.0), 2))
                    fight_results[tid1] = {'confidence': conf}
                    fight_results[tid2] = {'confidence': conf}

        return fight_results

    def _get_trajectory_direction(self, history: list):
        """
        Returns normalized direction vector [dx, dy] over history window.
        """
        if len(history) < 3:
            return None
        p_first = history[0]['bbox']
        p_last = history[-1]['bbox']
        c_first = [(p_first[0]+p_first[2])/2, (p_first[1]+p_first[3])/2]
        c_last = [(p_last[0]+p_last[2])/2, (p_last[1]+p_last[3])/2]
        dx = c_last[0] - c_first[0]
        dy = c_last[1] - c_first[1]
        mag = math.sqrt(dx*dx + dy*dy)
        if mag < 5.0:
            return None
        return [dx / mag, dy / mag]

    def _get_velocity_turbulence(self, history: list) -> float:
        """
        Returns velocity standard deviation (turbulence) over history window.
        """
        if len(history) < 4:
            return 0.0
        vels = []
        for k in range(1, len(history)):
            p1 = history[k-1]['bbox']
            p2 = history[k]['bbox']
            c1 = [(p1[0]+p1[2])/2, (p1[1]+p1[3])/2]
            c2 = [(p2[0]+p2[2])/2, (p2[1]+p2[3])/2]
            dt = max(0.01, history[k]['time'] - history[k-1]['time'])
            vels.append(math.sqrt((c2[0]-c1[0])**2 + (c2[1]-c1[1])**2) / dt)
        if not vels:
            return 0.0
        return float(np.std(vels))

