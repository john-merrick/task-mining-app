const BASE_URL = "/api";

async function fetchApi<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `API error: ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Stats
  getStats: () => fetchApi<import("../types").Stats>("/stats"),

  // Events
  getEvents: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchApi<import("../types").RawEvent[]>(`/events${qs}`);
  },

  // Episodes
  getEpisodes: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchApi<import("../types").Episode[]>(`/episodes${qs}`);
  },
  getEpisode: (id: number) =>
    fetchApi<import("../types").EpisodeDetail>(`/episodes/${id}`),

  // Candidates
  getCandidates: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchApi<import("../types").AutomationCandidate[]>(`/candidates${qs}`);
  },
  refreshCandidates: () =>
    fetchApi<import("../types").AutomationCandidate[]>("/candidates/refresh", {
      method: "POST",
    }),

  // Processes
  getProcessModels: () =>
    fetchApi<import("../types").ProcessModel[]>("/processes"),
  getProcessSvg: async (id: number): Promise<string> => {
    const res = await fetch(`${BASE_URL}/processes/${id}/svg`);
    return res.text();
  },
  discoverProcess: (body: {
    cluster_label?: string;
    miner_type?: string;
    name?: string;
    abstraction?: string;
  }) =>
    fetchApi<import("../types").ProcessModel>("/processes/discover", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getDfg: (params?: { cluster_label?: string; abstraction?: string }) =>
    fetchApi<import("../types").DfgData>(
      `/processes/dfg?${new URLSearchParams(params as Record<string, string>).toString()}`,
      { method: "POST" }
    ),
  getVariants: (modelId: number) =>
    fetchApi<{ variants: import("../types").Variant[] }>(
      `/processes/${modelId}/variants`
    ),
  getConformance: (modelId: number) =>
    fetchApi<{ average_trace_fitness: number; log_fitness: number }>(
      `/processes/${modelId}/conformance`
    ),

  // Recorder
  getRecorderStatus: () =>
    fetchApi<import("../types").RecorderStatus>("/recorder/status"),
  startRecorder: () =>
    fetchApi<import("../types").RecorderStatus>("/recorder/start", {
      method: "POST",
    }),
  stopRecorder: () =>
    fetchApi<import("../types").RecorderStatus>("/recorder/stop", {
      method: "POST",
    }),

  // Processing
  triggerProcessing: (body?: {
    days_back?: number;
    skip_embeddings?: boolean;
    skip_labelling?: boolean;
  }) =>
    fetchApi<import("../types").ProcessingJob>("/processing/run", {
      method: "POST",
      body: JSON.stringify(body || {}),
    }),
  getProcessingStatus: (jobId: string) =>
    fetchApi<import("../types").ProcessingJob>(`/processing/${jobId}/status`),
};
