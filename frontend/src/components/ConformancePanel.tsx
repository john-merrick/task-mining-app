import { useState } from "react";
import { ShieldCheck, RefreshCw } from "lucide-react";
import { api } from "../api/client";

export default function ConformancePanel({ modelId }: { modelId: number }) {
  const [data, setData] = useState<{
    average_trace_fitness: number;
    log_fitness: number;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.getConformance(modelId);
      setData(result);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const fitnessColor = (v: number) => {
    if (v >= 0.8) return "text-green-400";
    if (v >= 0.5) return "text-yellow-400";
    return "text-red-400";
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-indigo-400" />
          Conformance Check
        </h3>
        <button
          onClick={load}
          disabled={loading}
          className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm flex items-center gap-2 transition-colors disabled:opacity-50"
        >
          {loading ? (
            <RefreshCw className="w-3 h-3 animate-spin" />
          ) : (
            "Run Check"
          )}
        </button>
      </div>

      {error && <p className="text-sm text-red-400">{error}</p>}

      {data && (
        <div className="grid grid-cols-2 gap-4 mt-3">
          <div>
            <p className="text-sm text-gray-400">Trace Fitness</p>
            <p className={`text-2xl font-bold ${fitnessColor(data.average_trace_fitness)}`}>
              {(data.average_trace_fitness * 100).toFixed(1)}%
            </p>
          </div>
          <div>
            <p className="text-sm text-gray-400">Log Fitness</p>
            <p className={`text-2xl font-bold ${fitnessColor(data.log_fitness)}`}>
              {(data.log_fitness * 100).toFixed(1)}%
            </p>
          </div>
        </div>
      )}

      {!data && !error && (
        <p className="text-sm text-gray-500">
          Click "Run Check" to measure how well actual behaviour conforms to the discovered model.
        </p>
      )}
    </div>
  );
}
