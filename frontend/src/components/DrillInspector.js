import React, { useMemo } from "react";
import { Link, useLocation } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { useDrill } from "../lib/drillContext";
import { relatedTab, workspaceDeepLink } from "../lib/drillLinks";
import { isDrillPath } from "../lib/modules";
import { metricHref } from "../lib/metricLinks";
import { fmtCr, fmtNum, fmtPct } from "../lib/api";
import { DataTable } from "./kit";
import { X } from "lucide-react";
import SparkCell from "@/components/viz/SparkCell";

function drillUrl({ geoLevel, geoKey, metricId, fy, slices }) {
  const qs = new URLSearchParams();
  if (metricId) qs.set("metric", metricId);
  if (fy) qs.set("fy", fy);
  Object.entries(slices || {}).forEach(([k, v]) => {
    if (v != null && v !== "") qs.set(k, String(v));
  });
  const q = qs.toString();
  return `/executive/drill/${geoLevel}/${encodeURIComponent(geoKey || "Maharashtra")}${q ? `?${q}` : ""}`;
}

export function useDrillPayload() {
  const drill = useDrill();
  const { geoLevel, geoKey, metricId, fy, slices } = drill;
  const url = useMemo(
    () => drillUrl({ geoLevel, geoKey, metricId, fy, slices }),
    [geoLevel, geoKey, metricId, fy, slices],
  );
  return { ...useFetch(url), url };
}

export default function DrillInspector() {
  const loc = useLocation();
  const drill = useDrill();
  const { data, loading } = useDrillPayload();

  if (!isDrillPath(loc.pathname) || !drill.active) return null;

  const nextLevel = data?.next_level;
  const rows = data?.breakdown || [];
  const sliceBits = Object.entries(drill.slices || {}).map(([k, v]) => `${k}: ${v}`);

  const rowClick = (r) => {
    if (nextLevel === "division") {
      drill.setDrill({ geoLevel: "division", geoKey: r.division || r.name });
    } else if (nextLevel === "district") {
      drill.setDrill({ geoLevel: "district", geoKey: r.name, division: r.division || drill.division });
    } else if (nextLevel === "sro") {
      drill.setDrill({
        geoLevel: "sro",
        geoKey: r.code || r.name,
        district: r.district || drill.district,
        division: r.division || drill.division,
      });
    }
  };

  const columns = nextLevel === "sro"
    ? [
      { key: "name", label: "SRO" },
      { key: "code", label: "Code" },
      { key: "utilisation", label: "Util %", render: (r) => r.utilisation != null ? `${r.utilisation}` : "—" },
      { key: "backlog", label: "Backlog" },
    ]
    : nextLevel === "transaction"
      ? [
        { key: "id", label: "Txn" },
        { key: "article", label: "Article" },
        { key: "duty", label: "Duty" },
        { key: "status", label: "Status" },
      ]
      : [
        { key: "name", label: nextLevel === "district" ? "District" : "Name" },
        { key: "revenue_cr", label: "₹ Cr", render: (r) => fmtNum(r.revenue_cr) },
        { key: "achievement", label: "Ach", render: (r) => r.achievement != null ? `${r.achievement}%` : "—" },
      ];

  const tableRows = nextLevel === "transaction" ? (data?.transactions_sample || []) : rows;
  const tab = relatedTab(drill.metricId);

  return (
    <aside
      className="fixed top-0 right-0 h-screen w-full max-w-md z-40 panel border-l border-[var(--border-hi)] overflow-y-auto scroll-thin p-4 shadow-xl"
      data-testid="drill-inspector"
      aria-label="Drill inspector"
      tabIndex={-1}
    >
      <div className="flex items-start justify-between gap-2 mb-3">
        <div>
          <div className="label-xs">Linked drill</div>
          <h3 className="font-head font-semibold text-[var(--text)] mt-1">
            {drill.metricId || "All metrics"} · {drill.geoLevel}/{drill.geoKey}
          </h3>
        </div>
        <button type="button" className="btn-ghost p-1.5" data-testid="drill-clear" onClick={drill.clear} aria-label="Clear drill">
          <X size={16} />
        </button>
      </div>

      <nav className="flex flex-wrap items-center gap-1 text-xs mb-3" data-testid="drill-breadcrumb">
        {drill.breadcrumb.map((b, i) => (
          <span key={`${b.level}-${b.key}`} className="flex items-center gap-1">
            {i > 0 && <span className="text-[var(--text-3)]">›</span>}
            <button
              type="button"
              className="text-[var(--primary)] hover:underline"
              onClick={() => drill.setDrill({ geoLevel: b.level, geoKey: b.key })}
            >
              {b.key}
            </button>
          </span>
        ))}
      </nav>

      {sliceBits.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-3">
          {sliceBits.map((s) => (
            <span key={s} className="text-[11px] px-2 py-0.5 rounded bg-[var(--surface)] text-[var(--text-2)]">{s}</span>
          ))}
        </div>
      )}

      {data?.kpis && (
        <div className="grid grid-cols-2 gap-2 mb-3 text-xs">
          <div>Revenue <strong>{fmtCr(kpiNum(data.kpis.net_revenue_cr))}</strong></div>
          <div>Ach <strong>{fmtPct(kpiNum(data.kpis.achievement))}</strong></div>
          <div>Regs <strong>{fmtNum(kpiNum(data.kpis.registrations))}</strong></div>
          <div>Pendency <strong>{fmtNum(kpiNum(data.kpis.pendency))}</strong></div>
        </div>
      )}

      {(data?.trend || []).length > 0 && (
        <div className="h-24 mb-3" data-testid="drill-mini-trend">
          <SparkCell
            framed={false}
            testid="drill-spark"
            ariaLabel="Drill trend sparkline"
            height={88}
            rows={(data.trend || []).map((t) => ({
              name: t.period, value: t.revenue, period: t.period,
            }))}
            onSelect={() => {}}
          />
        </div>
      )}

      {loading && <div className="text-xs text-[var(--text-3)] mb-2">Loading breakdown…</div>}

      <div className="text-xs text-[var(--text-3)] mb-1">
        {nextLevel === "transaction" ? "Transactions" : `Breakdown · next: ${nextLevel || "—"}`}
      </div>
      <DataTable
        testid="drill-breakdown"
        rowKey={nextLevel === "sro" ? "code" : nextLevel === "transaction" ? "id" : "name"}
        rows={tableRows}
        onRow={nextLevel === "transaction" ? undefined : rowClick}
        columns={columns}
      />

      <div className="flex flex-wrap gap-2 mt-4">
        {drill.metricId && (
          <Link className="btn-primary text-xs px-3 py-1.5" to={metricHref(drill.metricId, drill)} data-testid="drill-open-metric">
            Open metric page
          </Link>
        )}
        <button type="button" className="btn-ghost text-xs px-3 py-1.5" data-testid="drill-open-tab"
          onClick={() => drill.requestTab(tab)}>
          Open {tab} tab
        </button>
        <Link className="btn-ghost text-xs px-3 py-1.5" to={workspaceDeepLink(drill.metricId, drill.district)} data-testid="drill-overview-link">
          State overview
        </Link>
      </div>
    </aside>
  );
}

function kpiNum(v) {
  if (v && typeof v === "object" && "value" in v) return v.value;
  return v;
}
