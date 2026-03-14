import {
  Activity,
  Clock,
  Zap,
  Play,
  Square,
  RefreshCw,
} from "lucide-react";
import {
  useStats,
  useEpisodes,
  useRecorderStatus,
  useStartRecorder,
  useStopRecorder,
  useTriggerProcessing,
} from "../hooks/useApi";
import { formatDistanceToNow } from "date-fns";

function StatCard({
  label,
  value,
  icon: Icon,
  color,
}: {
  label: string;
  value: string | number;
  icon: React.ElementType;
  color: string;
}) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-400">{label}</p>
          <p className="text-2xl font-bold mt-1">{value}</p>
        </div>
        <div className={`p-3 rounded-lg ${color}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data: stats, isLoading } = useStats();
  const { data: recentEpisodes } = useEpisodes({ limit: "8" });
  const { data: recorderStatus } = useRecorderStatus();
  const startRecorder = useStartRecorder();
  const stopRecorder = useStopRecorder();
  const triggerProcessing = useTriggerProcessing();

  const isRecording = recorderStatus?.running ?? false;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-6 h-6 animate-spin text-gray-500" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Dashboard</h2>
        <div className="flex gap-2">
          <button
            onClick={() => triggerProcessing.mutate({ days_back: 1, skip_labelling: true })}
            disabled={triggerProcessing.isPending}
            className="px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm flex items-center gap-2 transition-colors disabled:opacity-50"
          >
            <RefreshCw
              className={`w-4 h-4 ${triggerProcessing.isPending ? "animate-spin" : ""}`}
            />
            Process Events
          </button>
          <button
            onClick={() =>
              isRecording
                ? stopRecorder.mutate()
                : startRecorder.mutate()
            }
            className={`px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition-colors ${
              isRecording
                ? "bg-red-500/20 text-red-300 hover:bg-red-500/30"
                : "bg-green-500/20 text-green-300 hover:bg-green-500/30"
            }`}
          >
            {isRecording ? (
              <>
                <Square className="w-4 h-4" /> Stop Recording
              </>
            ) : (
              <>
                <Play className="w-4 h-4" /> Start Recording
              </>
            )}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Events Today"
          value={stats?.events_today?.toLocaleString() ?? 0}
          icon={Activity}
          color="bg-blue-500/20 text-blue-400"
        />
        <StatCard
          label="Episodes Today"
          value={stats?.episodes_today ?? 0}
          icon={Clock}
          color="bg-purple-500/20 text-purple-400"
        />
        <StatCard
          label="Total Episodes"
          value={stats?.total_episodes?.toLocaleString() ?? 0}
          icon={Clock}
          color="bg-indigo-500/20 text-indigo-400"
        />
        <StatCard
          label="Automation Candidates"
          value={stats?.total_candidates ?? 0}
          icon={Zap}
          color="bg-amber-500/20 text-amber-400"
        />
      </div>

      {stats?.top_candidate && (
        <div className="bg-gradient-to-r from-indigo-500/10 to-purple-500/10 border border-indigo-500/30 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-2">
            <Zap className="w-5 h-5 text-amber-400" />
            <h3 className="font-semibold text-amber-300">Top Automation Candidate</h3>
          </div>
          <p className="text-lg font-medium">{stats.top_candidate.episode_cluster}</p>
          <div className="flex gap-6 mt-2 text-sm text-gray-400">
            <span>ROI: <strong className="text-white">{stats.top_candidate.roi_score}</strong></span>
            <span>{stats.top_candidate.frequency_week.toFixed(1)}x/week</span>
            <span>{stats.top_candidate.avg_duration_min.toFixed(1)} min avg</span>
          </div>
        </div>
      )}

      <div>
        <h3 className="text-lg font-semibold mb-3">Recent Episodes</h3>
        <div className="space-y-2">
          {recentEpisodes?.map((ep) => (
            <div
              key={ep.id}
              className="bg-gray-900 border border-gray-800 rounded-lg p-4 flex items-center justify-between hover:border-gray-700 transition-colors"
            >
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-lg bg-indigo-500/20 flex items-center justify-center">
                  <Activity className="w-5 h-5 text-indigo-400" />
                </div>
                <div>
                  <p className="font-medium">{ep.task_description}</p>
                  <p className="text-sm text-gray-500">
                    {ep.primary_application} &middot; {ep.step_count} steps &middot;{" "}
                    {formatDistanceToNow(new Date(ep.start_datetime), {
                      addSuffix: true,
                    })}
                  </p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-mono text-gray-400">
                  {ep.duration_minutes.toFixed(1)} min
                </p>
              </div>
            </div>
          ))}
          {(!recentEpisodes || recentEpisodes.length === 0) && (
            <div className="text-center py-12 text-gray-500">
              <Clock className="w-8 h-8 mx-auto mb-3 opacity-50" />
              <p>No episodes yet. Start recording and process events to see activity here.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
