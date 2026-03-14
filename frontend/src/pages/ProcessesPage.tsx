import { useState } from "react";
import {
  GitBranch,
  RefreshCw,
} from "lucide-react";
import { useProcessModels, useDiscoverProcess } from "../hooks/useApi";
import { api } from "../api/client";
import type { ProcessModel } from "../types";
import ConformancePanel from "../components/ConformancePanel";
import VariantsPanel from "../components/VariantsPanel";

function ProcessMapViewer({ model }: { model: ProcessModel }) {
  const [svg, setSvg] = useState<string | null>(model.svg_data);
  const [loading, setLoading] = useState(false);

  const loadSvg = async () => {
    if (svg) return;
    setLoading(true);
    try {
      const data = await api.getProcessSvg(model.id);
      setSvg(data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
      <div className="p-4 border-b border-gray-800 flex items-center justify-between">
        <div>
          <h3 className="font-semibold">{model.name}</h3>
          <p className="text-sm text-gray-500">
            {model.miner_type} miner &middot;{" "}
            {new Date(model.created_datetime).toLocaleDateString()}
          </p>
        </div>
        {!svg && (
          <button
            onClick={loadSvg}
            disabled={loading}
            className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm"
          >
            {loading ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              "Load SVG"
            )}
          </button>
        )}
      </div>
      {svg && (
        <div
          className="p-4 overflow-auto max-h-[600px] bg-white rounded-b-xl"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      )}
      {svg && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 p-4 border-t border-gray-800">
          <ConformancePanel modelId={model.id} />
          <VariantsPanel modelId={model.id} />
        </div>
      )}
    </div>
  );
}

export default function ProcessesPage() {
  const { data: models, isLoading } = useProcessModels();
  const discoverProcess = useDiscoverProcess();
  const [minerType, setMinerType] = useState("inductive");
  const [name, setName] = useState("Process Model");

  const handleDiscover = () => {
    discoverProcess.mutate({ miner_type: minerType, name, abstraction: "application" });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Process Discovery</h2>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
        <h3 className="font-semibold mb-4">Discover New Process Model</h3>
        <div className="flex items-end gap-4">
          <div className="flex-1">
            <label className="block text-sm text-gray-400 mb-1">Model Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Miner</label>
            <select
              value={minerType}
              onChange={(e) => setMinerType(e.target.value)}
              className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500"
            >
              <option value="inductive">Inductive</option>
              <option value="alpha">Alpha</option>
              <option value="heuristics">Heuristics</option>
            </select>
          </div>
          <button
            onClick={handleDiscover}
            disabled={discoverProcess.isPending}
            className="px-4 py-2 bg-indigo-500 hover:bg-indigo-600 rounded-lg text-sm font-medium flex items-center gap-2 transition-colors disabled:opacity-50"
          >
            {discoverProcess.isPending ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <GitBranch className="w-4 h-4" />
            )}
            Discover
          </button>
        </div>
        {discoverProcess.isError && (
          <p className="mt-3 text-sm text-red-400">
            {(discoverProcess.error as Error).message}
          </p>
        )}
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-32 text-gray-500">
          <RefreshCw className="w-6 h-6 animate-spin" />
        </div>
      ) : models && models.length > 0 ? (
        <div className="space-y-4">
          {models.map((model) => (
            <ProcessMapViewer key={model.id} model={model} />
          ))}
        </div>
      ) : (
        <div className="text-center py-16 text-gray-500">
          <GitBranch className="w-10 h-10 mx-auto mb-3 opacity-50" />
          <p>No process models yet. Run discovery on your episode data.</p>
        </div>
      )}
    </div>
  );
}
