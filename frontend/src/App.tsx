import { Routes, Route, NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Clock,
  GitBranch,
  Zap,
  Circle,
} from "lucide-react";
import DashboardPage from "./pages/DashboardPage";
import TimelinePage from "./pages/TimelinePage";
import ProcessesPage from "./pages/ProcessesPage";
import CandidatesPage from "./pages/CandidatesPage";
import { useRecorderStatus } from "./hooks/useApi";

function Sidebar() {
  const { data: recorderStatus } = useRecorderStatus();
  const isRecording = recorderStatus?.running ?? false;

  const links = [
    { to: "/", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/timeline", icon: Clock, label: "Timeline" },
    { to: "/processes", icon: GitBranch, label: "Processes" },
    { to: "/candidates", icon: Zap, label: "Candidates" },
  ];

  return (
    <aside className="w-56 bg-gray-900 border-r border-gray-800 flex flex-col min-h-screen">
      <div className="p-4 border-b border-gray-800">
        <h1 className="text-lg font-bold text-white flex items-center gap-2">
          <GitBranch className="w-5 h-5 text-indigo-400" />
          Task Mining
        </h1>
      </div>

      <nav className="flex-1 p-2 space-y-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive
                  ? "bg-indigo-500/20 text-indigo-300"
                  : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
              }`
            }
          >
            <Icon className="w-4 h-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-gray-800">
        <div className="flex items-center gap-2 text-sm">
          <Circle
            className={`w-3 h-3 ${
              isRecording
                ? "text-green-400 fill-green-400"
                : "text-gray-600 fill-gray-600"
            }`}
          />
          <span className={isRecording ? "text-green-400" : "text-gray-500"}>
            {isRecording ? "Recording" : "Stopped"}
          </span>
        </div>
      </div>
    </aside>
  );
}

export default function App() {
  return (
    <div className="flex min-h-screen bg-gray-950 text-gray-100">
      <Sidebar />
      <main className="flex-1 p-6 overflow-auto">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/timeline" element={<TimelinePage />} />
          <Route path="/processes" element={<ProcessesPage />} />
          <Route path="/candidates" element={<CandidatesPage />} />
        </Routes>
      </main>
    </div>
  );
}
