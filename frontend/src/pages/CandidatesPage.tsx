import { RefreshCw, Zap, ArrowUpDown } from "lucide-react";
import { useCandidates, useRefreshCandidates } from "../hooks/useApi";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

function getRoiColor(roi: number): string {
  if (roi >= 5) return "#22c55e";
  if (roi >= 2) return "#eab308";
  if (roi >= 1) return "#f97316";
  return "#ef4444";
}

function getRoiBadge(roi: number): string {
  if (roi >= 5) return "bg-green-500/20 text-green-300";
  if (roi >= 2) return "bg-yellow-500/20 text-yellow-300";
  if (roi >= 1) return "bg-orange-500/20 text-orange-300";
  return "bg-red-500/20 text-red-300";
}

export default function CandidatesPage() {
  const { data: candidates, isLoading } = useCandidates();
  const refreshCandidates = useRefreshCandidates();

  const chartData =
    candidates?.slice(0, 10).map((c) => ({
      name:
        c.episode_cluster.replace("task:", "").replace(/_/g, " ").slice(0, 25),
      roi: c.roi_score,
      frequency: c.frequency_week,
      duration: c.avg_duration_min,
    })) ?? [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Automation Candidates</h2>
        <button
          onClick={() => refreshCandidates.mutate()}
          disabled={refreshCandidates.isPending}
          className="px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm flex items-center gap-2 transition-colors disabled:opacity-50"
        >
          <RefreshCw
            className={`w-4 h-4 ${
              refreshCandidates.isPending ? "animate-spin" : ""
            }`}
          />
          Refresh Rankings
        </button>
      </div>

      {chartData.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h3 className="font-semibold mb-4">ROI Score — Top 10</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData} layout="vertical" margin={{ left: 120 }}>
              <XAxis type="number" stroke="#6b7280" fontSize={12} />
              <YAxis
                type="category"
                dataKey="name"
                stroke="#6b7280"
                fontSize={12}
                width={120}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1f2937",
                  border: "1px solid #374151",
                  borderRadius: "8px",
                  fontSize: 13,
                }}
                labelStyle={{ color: "#e5e7eb" }}
              />
              <Bar dataKey="roi" radius={[0, 4, 4, 0]}>
                {chartData.map((entry, i) => (
                  <Cell key={i} fill={getRoiColor(entry.roi)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center justify-center h-32 text-gray-500">
          <RefreshCw className="w-6 h-6 animate-spin" />
        </div>
      ) : candidates && candidates.length > 0 ? (
        <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800 text-gray-400">
                <th className="text-left p-4 w-12">#</th>
                <th className="text-left p-4">Task</th>
                <th className="text-right p-4">
                  <span className="flex items-center justify-end gap-1">
                    Freq/wk <ArrowUpDown className="w-3 h-3" />
                  </span>
                </th>
                <th className="text-right p-4">Avg Duration</th>
                <th className="text-right p-4">Variance</th>
                <th className="text-right p-4">Complexity</th>
                <th className="text-right p-4">ROI Score</th>
              </tr>
            </thead>
            <tbody>
              {candidates.map((c) => (
                <tr
                  key={c.id}
                  className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors"
                >
                  <td className="p-4 text-gray-500 font-mono">{c.rank}</td>
                  <td className="p-4">
                    <div className="flex items-center gap-2">
                      <Zap
                        className="w-4 h-4"
                        style={{ color: getRoiColor(c.roi_score) }}
                      />
                      <span className="font-medium">
                        {c.episode_cluster
                          .replace("task:", "")
                          .replace(/_/g, " ")}
                      </span>
                    </div>
                  </td>
                  <td className="p-4 text-right font-mono">
                    {c.frequency_week.toFixed(1)}
                  </td>
                  <td className="p-4 text-right font-mono">
                    {c.avg_duration_min.toFixed(1)} min
                  </td>
                  <td className="p-4 text-right font-mono">
                    {c.variance.toFixed(2)}
                  </td>
                  <td className="p-4 text-right font-mono">
                    {c.complexity.toFixed(0)}
                  </td>
                  <td className="p-4 text-right">
                    <span
                      className={`px-2 py-1 rounded text-xs font-bold ${getRoiBadge(
                        c.roi_score
                      )}`}
                    >
                      {c.roi_score.toFixed(1)}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="text-center py-16 text-gray-500">
          <Zap className="w-10 h-10 mx-auto mb-3 opacity-50" />
          <p>
            No automation candidates yet. Process events and refresh rankings.
          </p>
        </div>
      )}
    </div>
  );
}
