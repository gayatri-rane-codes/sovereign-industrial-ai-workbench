import { useEffect, useState } from "react";
import { NavLink, Route, Routes, Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Activity, ShieldCheck, Cpu, Database, RefreshCw } from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { authApi, fleetApi, type MachineHealthResponse } from "./api/client";

const FLEET_NODES = ["CNC-001", "CNC-002", "PRESS-001", "MILL-001", "TURB-001"] as const;

interface TelemetryPoint {
  tick: string;
  health: number;
}

function FleetOverview({ token }: { token: string }) {
  const [selectedNode, setSelectedNode] = useState<string>(FLEET_NODES[0]);
  const [history, setHistory] = useState<TelemetryPoint[]>([
    { tick: "T-04", health: 96 },
    { tick: "T-03", health: 94 },
    { tick: "T-02", health: 93 },
    { tick: "T-01", health: 92 },
  ]);

  const healthQuery = useQuery<MachineHealthResponse>({
    queryKey: ["machine-health", selectedNode, token],
    enabled: Boolean(token),
    staleTime: 0,
    queryFn: () => fleetApi.getMachineHealth(selectedNode, token),
  });

  useEffect(() => {
    if (!healthQuery.data || !healthQuery.dataUpdatedAt) return;
    const score = Number(healthQuery.data.health_score ?? 0);
    setHistory((prev) => [
      ...prev.slice(-9),
      { tick: `T+${prev.length - 3}`, health: score },
    ]);
  }, [healthQuery.data, healthQuery.dataUpdatedAt]);
  const currentScore = healthQuery.data?.health_score ?? history[history.length - 1]?.health ?? 92;

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between border-b border-edge pb-3">
        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-100">
            Fleet Telemetry & Health Foundation
          </h1>
          <p className="text-xs text-slate-400">
            Phase 1, Day 6 – Offline-first industrial console shell
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Select machine node"
            value={selectedNode}
            onChange={(e) => setSelectedNode(e.target.value)}
            className="tabular-metric rounded border border-edge bg-surface px-2.5 py-1.5 text-xs text-slate-100 focus:border-sky-500 focus:outline-none"
          >
            {FLEET_NODES.map((node) => (
              <option key={node} value={node}>
                {node}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => healthQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded border border-edge bg-surface px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-panel"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${healthQuery.isFetching ? "animate-spin" : ""}`} />
            Poll Health
          </button>

          <div className="tabular-metric rounded border border-edge bg-surface px-3 py-1.5 text-xs text-slate-300">
            VIEWPORT TARGET: 1280px+
          </div>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-3">
        <div className="rounded border border-edge bg-surface p-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
            Active Nodes
          </div>
          <div className="tabular-metric mt-1 text-xl font-semibold text-slate-100">
            05
          </div>
        </div>
        <div className="rounded border border-edge bg-surface p-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
            {selectedNode} Health Score
          </div>
          <div className="tabular-metric mt-1 text-xl font-semibold text-emerald-400">
            {currentScore}
          </div>
        </div>
        <div className="rounded border border-edge bg-surface p-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
            Audit Ledger
          </div>
          <div className="tabular-metric mt-1 text-xl font-semibold text-slate-100">
            RBAC-LOCKED
          </div>
        </div>
        <div className="rounded border border-edge bg-surface p-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
            Vector Store
          </div>
          <div className="tabular-metric mt-1 text-xl font-semibold text-sky-400">
            PGVECTOR
          </div>
        </div>
      </div>

      <div className="rounded border border-edge bg-surface p-4">
        <div className="mb-3 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Health Monotonicity Trend ({selectedNode})
          </span>
          <span className="tabular-metric text-xs text-slate-400">
            {healthQuery.isError ? "OFFLINE / AWAITING BACKEND" : "RECHARTS · TABULAR"}
          </span>
        </div>
        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={history}>
              <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
              <XAxis dataKey="tick" stroke="#94A3B8" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} stroke="#94A3B8" tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#111827",
                  borderColor: "#1E293B",
                  color: "#F1F5F9",
                  fontSize: "12px",
                }}
              />
              <Line
                type="monotone"
                dataKey="health"
                stroke="#38BDF8"
                strokeWidth={2}
                dot={{ r: 3, fill: "#38BDF8" }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}

function AuditShell() {
  return (
    <section className="rounded border border-edge bg-surface p-4 text-xs text-slate-300">
      RBAC-governed audit log view initialized for Phase 1, Day 6.
    </section>
  );
}

export default function App() {
  const [token, setToken] = useState<string>("");
  const [username, setUsername] = useState<string>("engineer");
  const [password, setPassword] = useState<string>("");
  const [authError, setAuthError] = useState<string>("");
  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await authApi.login({ username, password });
      setToken(res.access_token);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Login failed");
    }
  };
  const navClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 rounded px-2.5 py-1.5 text-xs font-medium transition-colors ${
      isActive
        ? "bg-panel text-slate-100 border border-edge"
        : "text-slate-400 hover:bg-surface hover:text-slate-200"
    }`;

  return (
    <div className="min-h-screen min-w-[1280px] bg-canvas text-slate-100 flex flex-col">
      <header className="flex h-12 shrink-0 items-center justify-between border-b border-edge bg-surface px-4">
        <div className="flex items-center gap-3">
          <Cpu className="h-4 w-4 text-sky-400" />
          <span className="font-mono text-xs font-semibold tracking-wide text-slate-100">
            SOVEREIGN AI WORKBENCH
          </span>
          <span className="text-slate-600">/</span>
          <span className="text-xs text-slate-400">Fleet Management Console</span>
        </div>

        <div className="flex items-center gap-2">
          {token ? (
            <button type="button" onClick={() => setToken("")} className="rounded border border-edge px-2 py-0.5 text-xs text-slate-200 hover:bg-surface">Sign Out</button>
          ) : (
            <form onSubmit={handleLogin} className="flex items-center gap-1.5">
              <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="username" className="w-24 rounded border border-edge bg-canvas px-1.5 py-0.5 text-xs text-slate-100" />
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="password" className="w-24 rounded border border-edge bg-canvas px-1.5 py-0.5 text-xs text-slate-100" />
              <button type="submit" className="rounded border border-edge bg-panel px-2 py-0.5 text-xs text-slate-100 hover:bg-surface">Sign In</button>
            </form>
          )}
          {authError ? <span className="text-xs text-rose-400">{authError}</span> : null}
          <span
            aria-label="ON-PREMISE"
            className="tabular-metric inline-flex items-center gap-1.5 rounded border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-semibold tracking-wider text-emerald-300"
          >
            <Database className="h-3 w-3" />
            ON-PREMISE
          </span>
          <span
            aria-label="READ-ONLY"
            className="tabular-metric inline-flex items-center gap-1.5 rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold tracking-wider text-amber-300"
          >
            <ShieldCheck className="h-3 w-3" />
            READ-ONLY
          </span>
        </div>
      </header>

      <div className="flex flex-1 min-h-0">
        <aside className="w-56 shrink-0 border-r border-edge bg-canvas p-3 space-y-1">
          <NavLink to="/fleet" className={navClass}>
            <Activity className="h-3.5 w-3.5" />
            Fleet Overview
          </NavLink>
          <NavLink to="/audit" className={navClass}>
            <ShieldCheck className="h-3.5 w-3.5" />
            Audit & RBAC
          </NavLink>
        </aside>

        <main className="flex-1 min-w-0 p-6">
          <Routes>
            <Route path="/" element={<Navigate to="/fleet" replace />} />
            <Route path="/fleet" element={<FleetOverview token={token} />} />
            <Route path="/audit" element={<AuditShell />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}




