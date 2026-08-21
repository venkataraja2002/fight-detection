import React, { useState } from 'react';
import { Video, Cpu, Activity, AlertCircle, RefreshCw } from 'lucide-react';
import { TelemetryData } from '../types/surveillance';

interface LiveCameraFeedProps {
  telemetry: TelemetryData | null;
  cameraName?: string;
  selectedSource: string;
  selectedCamera?: string;
  onSourceChange: (src: string) => void;
}

export const LiveCameraFeed: React.FC<LiveCameraFeedProps> = ({
  telemetry,
  cameraName,
  selectedSource,
  selectedCamera = 'CAM-01',
  onSourceChange,
}) => {
  const [streamError, setStreamError] = useState(false);
  const apiHost = `${window.location.hostname}:8000`;
  const videoFeedUrl = `http://${apiHost}/api/stream/video_feed?source=${selectedSource}&camera_id=${selectedCamera}`;
  const displayName = cameraName || `${selectedCamera.replace('-', ' ')} - Main Corridor`;

  const isSuspicious = telemetry?.status === 'SUSPICIOUS';

  return (
    <div className="relative bg-[#0f172a] rounded-xl border border-slate-800 overflow-hidden shadow-2xl flex flex-col h-full">
      {/* Top Bar Controls */}
      <div className="bg-[#1e293b]/90 px-4 py-2.5 flex items-center justify-between border-b border-slate-800 text-xs">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2 w-2">
            <span className={`animate-ping absolute inline-flex h-full w-full rounded-full ${isSuspicious ? 'bg-red-400' : 'bg-emerald-400'} opacity-75`}></span>
            <span className={`relative inline-flex rounded-full h-2 w-2 ${isSuspicious ? 'bg-red-500' : 'bg-emerald-500'}`}></span>
          </span>
          <span className="font-bold text-white tracking-wide">{displayName}</span>
        </div>

        {/* Source Selector (Real AI vs Demo Mode) */}
        <div className="flex items-center gap-2">
          <span className="text-slate-400 hidden sm:inline">Mode:</span>
          <button
            onClick={() => onSourceChange('demo')}
            className={`px-2.5 py-1 rounded text-[11px] font-semibold transition ${
              selectedSource === 'demo'
                ? 'bg-blue-600 text-white'
                : 'bg-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            ● DEMO VIDEO
          </button>
          <button
            onClick={() => onSourceChange('0')}
            className={`px-2.5 py-1 rounded text-[11px] font-semibold transition ${
              selectedSource === '0'
                ? 'bg-blue-600 text-white'
                : 'bg-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            ● WEBCAM (AI)
          </button>
        </div>
      </div>

      {/* Main Video Stream Container */}
      <div className="relative flex-1 bg-black min-h-[360px] lg:min-h-[460px] flex items-center justify-center overflow-hidden">
        {streamError ? (
          <div className="flex flex-col items-center justify-center p-8 text-center text-slate-400">
            <AlertCircle className="w-12 h-12 text-amber-500 mb-3" />
            <p className="font-semibold text-white">Video Stream Unavailable</p>
            <p className="text-xs text-slate-400 mt-1 max-w-sm">
              Please ensure the Python backend server is running on port 8000 or switch to Demo Mode.
            </p>
            <button
              onClick={() => {
                setStreamError(false);
                onSourceChange('demo');
              }}
              className="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-semibold flex items-center gap-2"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Switch to Demo Mode
            </button>
          </div>
        ) : (
          <img
            src={videoFeedUrl}
            alt="Live Surveillance Feed"
            onError={() => setStreamError(true)}
            className="w-full h-full object-cover"
          />
        )}

        {/* Live Camera Watermark & Timestamp Overlay */}
        <div className="absolute bottom-3 left-3 bg-black/70 backdrop-blur-md px-3 py-1.5 rounded border border-white/10 text-white text-xs font-mono">
          <div className="font-bold tracking-wider text-slate-200">{displayName}</div>
        </div>

        <div className="absolute bottom-3 right-3 bg-black/70 backdrop-blur-md px-3 py-1.5 rounded border border-white/10 text-white text-xs font-mono">
          {telemetry?.timestamp || '17:25:32'}
        </div>

        {/* Live Status Tag (Top Left of Frame) */}
        <div className="absolute top-3 left-3">
          <span className="bg-red-600/90 text-white px-2.5 py-1 rounded text-[11px] font-bold flex items-center gap-1.5 tracking-wider shadow-lg">
            <span className="w-2 h-2 rounded-full bg-white animate-pulse"></span>
            LIVE
          </span>
        </div>
      </div>

      {/* Performance Footer Stats */}
      <div className="bg-[#1e293b] px-4 py-2 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-emerald-400" />
            <span>FPS: <strong className="text-white font-mono">{telemetry?.fps || 24}</strong></span>
          </div>
          <div className="flex items-center gap-1.5 border-l border-slate-700 pl-4">
            <Cpu className="w-3.5 h-3.5 text-blue-400" />
            <span>Inference: <strong className="text-white font-mono">{telemetry?.inference_ms || 42} ms</strong></span>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <Video className="w-3.5 h-3.5 text-purple-400" />
          <span>Persons Detected: <strong className="text-white font-mono">{telemetry?.persons_count || 4}</strong></span>
        </div>
      </div>
    </div>
  );
};
