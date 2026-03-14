export interface RawEvent {
  id: number;
  timestamp: number;
  event_type: string;
  application: string | null;
  window_title: string | null;
  url: string | null;
  element_description: string | null;
  x: number | null;
  y: number | null;
  datetime: string;
}

export interface Episode {
  id: number;
  start_time: number;
  end_time: number;
  duration_minutes: number;
  primary_application: string | null;
  task_description: string | null;
  step_count: number;
  cluster_label: string | null;
  start_datetime: string;
  end_datetime: string;
}

export interface EpisodeDetail extends Episode {
  events: RawEvent[];
}

export interface AutomationCandidate {
  id: number;
  episode_cluster: string;
  frequency_week: number;
  avg_duration_min: number;
  variance: number;
  complexity: number;
  roi_score: number;
  rank: number;
}

export interface ProcessModel {
  id: number;
  name: string;
  miner_type: string;
  svg_data: string | null;
  created_at: number;
  created_datetime: string;
}

export interface RecorderStatus {
  running: boolean;
  pid: number | null;
}

export interface Stats {
  total_events: number;
  total_episodes: number;
  total_candidates: number;
  recorder_running: boolean;
  events_today: number;
  episodes_today: number;
  top_candidate: AutomationCandidate | null;
}

export interface ProcessingJob {
  job_id: string;
  status: "running" | "complete" | "failed" | "not_found";
  result?: { episodes?: number; error?: string };
}

export interface DfgData {
  dfg: {
    dfg: Record<string, number>;
    start_activities: Record<string, number>;
    end_activities: Record<string, number>;
  };
  svg: string | null;
}

export interface Variant {
  activities: string[];
  frequency: number;
  case_ids: string[];
}
