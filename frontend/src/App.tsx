import { NavLink, Route, Routes, Navigate } from "react-router-dom";
import { Activity, ShieldCheck, Cpu, Database } from "lucide-react";

function FleetOverview() {
  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between border-b border-edge pb-3">
        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-100">
            Fleet Telemetry &amp; Health Foundation
          </h1>
          <p className="text-xs text-slate-400">
            Phase 1, Day 6 — Offline-first industrial console shell
          </p>
        </div>
        <div className="tabular-metric rounded border border-edge bg-surface px-3 py-1.5 text-xs text-slate-300">
          VIEWPORT TARGET: 1280px+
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
            Telemetry Stream
          </div>
          <div className="tabular-metric mt-1 text-xl font-semibold text-emerald-400">
            READY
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
            Audit &amp; RBAC
          </NavLink>
        </aside>

        <main className="flex-1 min-w-0 p-6">
          <Routes>
            <Route path="/" element={<Navigate to="/fleet" replace />} />
            <Route path="/fleet" element={<FleetOverview />} />
            <Route path="/audit" element={<AuditShell />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
