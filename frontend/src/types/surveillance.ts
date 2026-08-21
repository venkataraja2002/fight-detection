export interface Camera {
  id: number;
  camera_id: string;
  name: string;
  location: string;
  source: string;
  status: 'Online' | 'Offline';
  is_active: boolean;
}

export interface EventItem {
  id: number;
  event_id: string;
  camera_id: string;
  activity: string;
  status: 'SUSPICIOUS' | 'NORMAL';
  confidence: number;
  person_ids: string;
  location: string;
  timestamp: string;
  snapshot_path?: string | null;
  video_path?: string | null;
  created_at: string;
}

export interface DetectedPerson {
  track_id: string;
  activity: string;
  status: 'SUSPICIOUS' | 'NORMAL';
  confidence: number;
  crop_url: string;
}

export interface ActiveAlert {
  camera_id: string;
  activity: string;
  status: 'SUSPICIOUS';
  confidence: number;
  person_ids: string;
  persons_count: number;
  location: string;
  timestamp: string;
  snapshot_path?: string;
}

export interface TelemetryData {
  camera_id: string;
  persons_count: number;
  activity: string;
  status: 'SUSPICIOUS' | 'NORMAL';
  fps: number;
  inference_ms: number;
  timestamp: string;
  active_alert: ActiveAlert | null;
  detected_persons: DetectedPerson[];
}

export interface SystemSettings {
  id?: number;
  confidence_threshold: number;
  alert_cooldown: number;
  loitering_threshold: number;
  alert_enabled: boolean;
  sound_enabled: boolean;
  active_camera_id: string;
}

export interface DistributionItem {
  name: string;
  value: number;
  color: string;
}

export interface AnalyticsDistribution {
  total_events: number;
  distribution: DistributionItem[];
}
