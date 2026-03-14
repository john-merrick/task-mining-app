import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";

export function useStats() {
  return useQuery({
    queryKey: ["stats"],
    queryFn: api.getStats,
    refetchInterval: 10000,
  });
}

export function useEpisodes(params?: Record<string, string>) {
  return useQuery({
    queryKey: ["episodes", params],
    queryFn: () => api.getEpisodes(params),
  });
}

export function useEpisode(id: number) {
  return useQuery({
    queryKey: ["episode", id],
    queryFn: () => api.getEpisode(id),
    enabled: id > 0,
  });
}

export function useCandidates(params?: Record<string, string>) {
  return useQuery({
    queryKey: ["candidates", params],
    queryFn: () => api.getCandidates(params),
  });
}

export function useRefreshCandidates() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.refreshCandidates,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["candidates"] }),
  });
}

export function useProcessModels() {
  return useQuery({
    queryKey: ["processModels"],
    queryFn: api.getProcessModels,
  });
}

export function useRecorderStatus() {
  return useQuery({
    queryKey: ["recorderStatus"],
    queryFn: api.getRecorderStatus,
    refetchInterval: 5000,
  });
}

export function useStartRecorder() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.startRecorder,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recorderStatus"] }),
  });
}

export function useStopRecorder() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.stopRecorder,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recorderStatus"] }),
  });
}

export function useTriggerProcessing() {
  return useMutation({
    mutationFn: api.triggerProcessing,
  });
}

export function useDiscoverProcess() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.discoverProcess,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["processModels"] }),
  });
}
