import { useState } from "react";
import { Clock, ChevronDown, ChevronUp, Activity } from "lucide-react";
import { useEpisodes, useEpisode } from "../hooks/useApi";
import { format, subDays } from "date-fns";
import type { Episode } from "../types";

function EpisodeCard({
  episode,
  isExpanded,
  onToggle,
}: {
  episode: Episode;
  isExpanded: boolean;
  onToggle: () => void;
}) {
  const { data: detail } = useEpisode(isExpanded ? episode.id : 0);

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
      <button
        onClick={onToggle}
        className="w-full p-4 flex items-center justify-between hover:bg-gray-800/50 transition-colors text-left"
      >
        <div className="flex items-center gap-4">
          <div className="flex flex-col items-center text-xs text-gray-500 w-16">
            <span>{format(new Date(episode.start_datetime), "HH:mm")}</span>
            <div className="w-px h-4 bg-gray-700 my-1" />
            <span>{format(new Date(episode.end_datetime), "HH:mm")}</span>
          </div>

          <div
            className="w-1 h-12 rounded-full"
            style={{
              backgroundColor: getAppColor(episode.primary_application),
            }}
          />

          <div>
            <p className="font-medium">{episode.task_description}</p>
            <div className="flex items-center gap-3 text-sm text-gray-500 mt-0.5">
              <span>{episode.primary_application}</span>
              <span>&middot;</span>
              <span>{episode.step_count} steps</span>
              <span>&middot;</span>
              <span>{episode.duration_minutes.toFixed(1)} min</span>
              {episode.cluster_label && (
                <>
                  <span>&middot;</span>
                  <span className="px-2 py-0.5 bg-indigo-500/20 text-indigo-300 rounded text-xs">
                    {episode.cluster_label}
                  </span>
                </>
              )}
            </div>
          </div>
        </div>

        {isExpanded ? (
          <ChevronUp className="w-4 h-4 text-gray-500" />
        ) : (
          <ChevronDown className="w-4 h-4 text-gray-500" />
        )}
      </button>

      {isExpanded && detail && (
        <div className="border-t border-gray-800 p-4 bg-gray-950">
          <p className="text-xs text-gray-500 mb-2 uppercase tracking-wide">
            Raw Events ({detail.events.length})
          </p>
          <div className="max-h-64 overflow-y-auto space-y-1">
            {detail.events.map((evt) => (
              <div
                key={evt.id}
                className="flex items-center gap-3 text-xs py-1 px-2 rounded hover:bg-gray-900"
              >
                <span className="text-gray-600 font-mono w-14">
                  {format(new Date(evt.datetime), "HH:mm:ss")}
                </span>
                <span
                  className={`px-1.5 py-0.5 rounded text-xs ${
                    evt.event_type === "click"
                      ? "bg-blue-500/20 text-blue-300"
                      : evt.event_type === "keystroke"
                      ? "bg-green-500/20 text-green-300"
                      : evt.event_type === "scroll"
                      ? "bg-purple-500/20 text-purple-300"
                      : "bg-gray-500/20 text-gray-300"
                  }`}
                >
                  {evt.event_type}
                </span>
                <span className="text-gray-400 truncate">
                  {evt.application}
                  {evt.element_description && ` > ${evt.element_description}`}
                  {evt.window_title && !evt.element_description && ` — ${evt.window_title}`}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

const APP_COLORS: Record<string, string> = {
  "Google Chrome": "#4285f4",
  "Visual Studio Code": "#007acc",
  Terminal: "#4ade80",
  "Microsoft Excel": "#217346",
  Slack: "#e01e5a",
  Finder: "#1e88e5",
  Preview: "#ff9800",
};

function getAppColor(app: string | null): string {
  return APP_COLORS[app ?? ""] ?? "#6366f1";
}

export default function TimelinePage() {
  const [daysBack, setDaysBack] = useState(1);
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const startTs = String(Math.floor(subDays(new Date(), daysBack).getTime() / 1000));
  const endTs = String(Math.floor(Date.now() / 1000));

  const { data: episodes, isLoading } = useEpisodes({
    start_ts: startTs,
    end_ts: endTs,
    limit: "200",
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Timeline</h2>
        <div className="flex items-center gap-2">
          {[1, 3, 7].map((d) => (
            <button
              key={d}
              onClick={() => setDaysBack(d)}
              className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${
                daysBack === d
                  ? "bg-indigo-500/20 text-indigo-300"
                  : "bg-gray-800 text-gray-400 hover:text-gray-200"
              }`}
            >
              {d === 1 ? "Today" : `${d} days`}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-64 text-gray-500">
          <Activity className="w-6 h-6 animate-pulse" />
        </div>
      ) : episodes && episodes.length > 0 ? (
        <div className="space-y-2">
          {episodes.map((ep) => (
            <EpisodeCard
              key={ep.id}
              episode={ep}
              isExpanded={expandedId === ep.id}
              onToggle={() =>
                setExpandedId(expandedId === ep.id ? null : ep.id)
              }
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-16 text-gray-500">
          <Clock className="w-10 h-10 mx-auto mb-3 opacity-50" />
          <p>No episodes found for this period.</p>
        </div>
      )}
    </div>
  );
}
