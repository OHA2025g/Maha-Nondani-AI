import React from "react";
import { Loader2, ArrowUpRight, ArrowDownRight, Download } from "lucide-react";
import { downloadExport } from "../lib/api";

export const CHART = {
  grid: "var(--chart-grid)",
  axis: "var(--chart-axis)",
  primary: "var(--primary)",
  gold: "var(--gold)",
  saffron: "var(--saffron)",
  green: "#10B981",
  red: "#EF4444",
  amber: "#FBBF24",
  purple: "#8B5CF6",
  teal: "#14B8A6",
  series: ["#2E6BE6", "#D4AF37", "#10B981", "#EA580C", "#8B5CF6", "#14B8A6", "#EF4444"],
};

export const SEV_COLOR = {
  Critical: "#EF4444", High: "#F97316", Medium: "#FBBF24", Low: "#10B981",
  Breached: "#EF4444", "At Risk": "#F97316", "On Track": "#10B981",
  Open: "#3B82F6", "Under Review": "#FBBF24", Confirmed: "#EF4444", Cleared: "#10B981",
  Pending: "#FBBF24", Approved: "#10B981", Paid: "#10B981", Rejected: "#64748B",
  Lead: "#3B82F6", Investigating: "#FBBF24", Referred: "#8B5CF6",
  "Revise Up": "#EF4444", "Revise Down": "#3B82F6", Hold: "#10B981",
  Healthy: "#10B981", Degraded: "#FBBF24", Down: "#EF4444",
};

export function Loader({ label = "Loading intelligence…" }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-[var(--text-2)]" data-testid="loader">
      <Loader2 className="animate-spin mb-3" size={28} />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function LoadError({ error, onRetry }) {
  const message = typeof error === "string" ? error : "Unable to load module data.";
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center px-6" data-testid="load-error">
      <div className="panel panel-hi p-6 max-w-md w-full">
        <div className="font-head font-semibold text-[var(--text)] mb-2">Data could not be loaded</div>
        <p className="text-sm text-[var(--text-2)] mb-4">{message}</p>
        {onRetry && (
          <button type="button" data-testid="load-retry" onClick={onRetry} className="btn-primary px-4 py-2 text-sm">
            Retry
          </button>
        )}
      </div>
    </div>
  );
}

export function PageHeader({ title, subtitle, actions, testid }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4 mb-6 fade-up" data-testid={testid}>
      <div>
        <h1 className="font-head text-2xl sm:text-3xl font-bold tracking-tight text-[var(--text)]">{title}</h1>
        {subtitle && <p className="text-[var(--text-2)] text-sm mt-1 max-w-2xl">{subtitle}</p>}
      </div>
      {actions}
    </div>
  );
}

export function Panel({ title, subtitle, actions, children, className = "", testid }) {
  return (
    <div className={`panel p-5 md:p-6 ${className}`} data-testid={testid}>
      {(title || actions) && (
        <div className="flex items-start justify-between mb-4 gap-3">
          <div>
            {title && <h3 className="font-head text-base font-semibold text-[var(--text)]">{title}</h3>}
            {subtitle && <p className="text-xs text-[var(--text-3)] mt-0.5">{subtitle}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </div>
  );
}

export function KpiCard({ label, value, sub, trend, accent = "var(--primary)", testid, meta, onExplain, onTrace, selected }) {
  const up = trend != null && trend >= 0;
  const matched = meta?.certify_match === true;
  const activate = onExplain || onTrace;
  return (
    <div className={`kpi p-4 md:p-5 fade-up ${selected ? "kpi-selected" : ""}`} data-testid={testid}
      onClick={activate} style={activate ? { cursor: "pointer" } : undefined}
      role={activate ? "button" : undefined} tabIndex={activate ? 0 : undefined}
      aria-pressed={activate ? Boolean(selected) : undefined}
      onKeyDown={activate ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(); } } : undefined}>
      <div className="flex items-center justify-between">
        <span className="label-xs">{label}</span>
        <span className="h-2 w-2 rounded-full" style={{ background: matched ? "var(--low)" : accent }} />
      </div>
      <div className="font-mono text-2xl md:text-[26px] font-bold mt-2 text-[var(--text)] leading-none">{value}</div>
      <div className="flex items-center justify-between mt-2">
        {sub && <span className="text-xs text-[var(--text-3)]">{sub}</span>}
        {trend != null && (
          <span className="text-xs font-semibold flex items-center gap-0.5" style={{ color: up ? "#10B981" : "#EF4444" }}>
            {up ? <ArrowUpRight size={13} /> : <ArrowDownRight size={13} />}{Math.abs(trend)}%
          </span>
        )}
      </div>
    </div>
  );
}

export function Badge({ status, children }) {
  const c = SEV_COLOR[status] || "#64748B";
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold"
      style={{ background: `${c}22`, color: c, border: `1px solid ${c}44` }}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: c }} />
      {children || status}
    </span>
  );
}

export function TabNav({ tabs, active, onChange, testid }) {
  return (
    <div className="flex gap-1 border-b border-[var(--border)] mb-6 overflow-x-auto scroll-thin" data-testid={testid}>
      {tabs.map((t) => (
        <button key={t.id} data-testid={`tab-${t.id}`} onClick={() => onChange(t.id)}
          className={`tab-item px-4 py-2.5 text-sm font-medium whitespace-nowrap ${active === t.id ? "tab-active text-[var(--text)]" : "text-[var(--text-3)] hover:text-[var(--text-2)]"}`}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function ExportBtn({ onClick, module = "executive" }) {
  const handle = onClick || (() => {
    const path = module === "executive" ? "/export/executive.csv" : `/export/table.csv?module=${module}`;
    const name = `${module}_export.csv`;
    downloadExport(path, name).catch(() => {});
  });
  return (
    <button data-testid="export-btn" onClick={handle}
      className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5">
      <Download size={13} /> Export
    </button>
  );
}

export function DataTable({ columns, rows, testid, rowKey = "id", onRow }) {
  return (
    <div className="overflow-x-auto scroll-thin -mx-1" data-testid={testid}>
      <table className="w-full text-sm" role="table" aria-label={testid || "data table"}>
        <thead>
          <tr className="text-left" role="row">
            {columns.map((c) => (
              <th key={c.key} scope="col" className="label-xs py-2.5 px-3 border-b border-[var(--border)] whitespace-nowrap">{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={r[rowKey] || i} data-testid={`row-${i}`}
              onClick={() => onRow && onRow(r)}
              className={`border-b border-[var(--border)]/60 row-hover ${onRow ? "cursor-pointer" : ""}`}>
              {columns.map((c) => (
                <td key={c.key} className="py-2.5 px-3 text-[var(--text-2)] whitespace-nowrap font-mono text-[13px]">
                  {c.render ? c.render(r) : r[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && <div className="text-center text-[var(--text-3)] py-8 text-sm">No records</div>}
    </div>
  );
}

export const tooltipStyle = {
  contentStyle: {
    background: "var(--surface)",
    border: "1px solid var(--border-hi)",
    borderRadius: 10,
    color: "var(--text)",
    fontSize: 12,
    boxShadow: "0 8px 24px -12px rgba(15,23,42,0.25)",
  },
  labelStyle: { color: "var(--text-2)" },
  itemStyle: { color: "var(--text)" },
};
