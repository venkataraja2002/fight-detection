import React from 'react';
import { Camera, ArrowRight } from 'lucide-react';
import { EventItem } from '../types/surveillance';

interface RecentSnapshotsProps {
  snapshots: EventItem[];
  onViewAll?: () => void;
  onSelectSnapshot?: (event: EventItem) => void;
}

export const RecentSnapshots: React.FC<RecentSnapshotsProps> = ({
  snapshots,
  onViewAll,
  onSelectSnapshot,
}) => {
  // Default sample snapshots matching reference screenshot if API loading
  const isDemo = !(snapshots && snapshots.length > 0);
  const displaySnapshots = snapshots && snapshots.length > 0 ? snapshots.slice(0, 3) : [
    {
      id: 1,
      event_id: 'EVT-000001',
      camera_id: 'Cam 01',
      activity: 'Fighting',
      status: 'SUSPICIOUS',
      confidence: 0.94,
      person_ids: '01, 02',
      location: 'Main Corridor',
      timestamp: '17:25:32',
      snapshot_path: null,
      created_at: '',
    },
    {
      id: 5,
      event_id: 'EVT-000005',
      camera_id: 'Cam 03',
      activity: 'Falling',
      status: 'SUSPICIOUS',
      confidence: 0.89,
      person_ids: '05',
      location: 'Parking Area',
      timestamp: '16:45:20',
      snapshot_path: null,
      created_at: '',
    },
    {
      id: 7,
      event_id: 'EVT-000007',
      camera_id: 'Cam 01',
      activity: 'Trespassing',
      status: 'SUSPICIOUS',
      confidence: 0.91,
      person_ids: '07',
      location: 'Main Corridor',
      timestamp: '16:21:09',
      snapshot_path: null,
      created_at: '',
    },
  ] as EventItem[];

  return (
    <div className="bg-[#0f172a] rounded-xl border border-slate-800 p-4 shadow-xl flex flex-col h-full">
      <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-3">
        <h3 className="text-xs font-bold text-slate-200 tracking-wider uppercase flex items-center gap-2">
          <Camera className="w-4 h-4 text-emerald-400" />
          Recent Snapshots (Suspicious)
          {isDemo && (
            <span className="px-1.5 py-0.5 bg-amber-600/20 text-amber-400 border border-amber-500/30 rounded text-[9px] font-bold tracking-wider">
              SAMPLE DATA
            </span>
          )}
        </h3>
        <button
          onClick={onViewAll}
          className="text-xs text-blue-400 hover:text-blue-300 font-semibold flex items-center gap-1 transition"
        >
          View All <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="grid grid-cols-3 gap-3 flex-1">
        {displaySnapshots.map((item) => {
          const apiHost = `${window.location.hostname}:8000`;
          const imgUrl = item.snapshot_path?.startsWith('http')
            ? item.snapshot_path
            : item.snapshot_path ? `http://${apiHost}${item.snapshot_path}` : null;

          return (
            <div
              key={item.event_id || item.id}
              onClick={() => onSelectSnapshot && onSelectSnapshot(item)}
              className="group relative rounded-lg overflow-hidden border border-slate-800 bg-[#1e293b] cursor-pointer hover:border-red-500/80 transition flex flex-col"
            >
              {/* Snapshot Image Container */}
              <div className="relative h-24 sm:h-28 overflow-hidden bg-black flex items-center justify-center">
                {imgUrl ? (
                  <img
                    src={imgUrl}
                    alt={item.activity}
                    className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
                    onError={(e) => {
                      (e.target as HTMLImageElement).style.display = 'none';
                      (e.target as HTMLImageElement).parentElement!.querySelector('.snapshot-fallback')?.classList.remove('hidden');
                    }}
                  />
                ) : null}
                <div className={`snapshot-fallback flex flex-col items-center text-slate-500 ${imgUrl ? 'hidden' : ''}`}>
                  <Camera className="w-6 h-6 mb-1 text-slate-600" />
                  <span className="text-[9px] font-bold">No Snapshot</span>
                </div>
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent opacity-60"></div>
              </div>

              {/* Snapshot Label Footer */}
              <div className="p-2 bg-[#1e293b] flex flex-col text-xs">
                <span className="font-bold text-white font-sans">{item.activity}</span>
                <span className="text-[10px] text-slate-400 font-mono">{item.timestamp}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
