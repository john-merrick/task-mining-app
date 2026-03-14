import { useState } from "react";
import { List, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import type { Variant } from "../types";

export default function VariantsPanel({ modelId }: { modelId: number }) {
  const [variants, setVariants] = useState<Variant[] | null>(null);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const result = await api.getVariants(modelId);
      setVariants(result.variants);
    } finally {
      setLoading(false);
    }
  };

  const total = variants?.reduce((sum, v) => sum + v.frequency, 0) ?? 0;

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold flex items-center gap-2">
          <List className="w-4 h-4 text-purple-400" />
          Process Variants
        </h3>
        <button
          onClick={load}
          disabled={loading}
          className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm flex items-center gap-2 transition-colors disabled:opacity-50"
        >
          {loading ? (
            <RefreshCw className="w-3 h-3 animate-spin" />
          ) : (
            "Load Variants"
          )}
        </button>
      </div>

      {variants && variants.length > 0 ? (
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {variants.map((v, i) => {
            const pct = total > 0 ? (v.frequency / total) * 100 : 0;
            return (
              <div key={i} className="flex items-center gap-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-gray-400 w-8">#{i + 1}</span>
                    <span className="truncate">
                      {v.activities.join(" → ")}
                    </span>
                  </div>
                  <div className="mt-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-purple-500 rounded-full"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
                <span className="text-xs text-gray-500 w-16 text-right">
                  {v.frequency}x ({pct.toFixed(0)}%)
                </span>
              </div>
            );
          })}
        </div>
      ) : variants !== null ? (
        <p className="text-sm text-gray-500">No variants found.</p>
      ) : (
        <p className="text-sm text-gray-500">
          Click "Load Variants" to see the different paths through this process.
        </p>
      )}
    </div>
  );
}
