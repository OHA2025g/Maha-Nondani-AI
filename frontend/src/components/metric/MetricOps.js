import React, { useMemo, useState } from "react";
import api from "../../lib/api";
import { DataTable } from "../kit";
import { MetricEmptyState, MetricSection, ExceptionsPager } from "./MetricStates";
import { MetricChart, MetricHeatmapGrid } from "./MetricVisual";
import { heatmapColKey } from "../../lib/metricQuery";
import RangeBar from "@/components/viz/RangeBar";
import Histogram from "@/components/viz/Histogram";
import ChartFrame from "@/components/viz/ChartFrame";
import CatBar from "@/components/viz/CatBar";
import { seriesColor } from "@/lib/vizColor";
import { formatApiError } from "../../lib/metricQuery";

export function MetricAgeing({ enabled, data, loading, error, onRetry, onSelect }) {
  const rows = data?.ageing || [];
  return (
    <Histogram
      enabled={enabled}
      title="Ageing"
      subtitle="Catalog PEN-01 split (0–7 / 8–30 / 31+) · facts overlay when present"
      testid="metric-ageing"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Pendency age bucket histogram"
      rows={rows}
      nameKey="bucket"
      valueKey="count"
      onSelect={(r) => onSelect && onSelect(r.bucket)}
      table={{
        columns: [
          { key: "bucket", label: "Bucket" },
          { key: "count", label: "Cases" },
          { key: "attribution", label: "Kind" },
        ],
        rows: rows.map((r) => ({ ...r, id: r.bucket })),
        rowKey: "id",
        onRow: (r) => onSelect && onSelect(r.bucket),
      }}
    />
  );
}

export function MetricBoxRange({ enabled, data, loading, error, onRetry, onSelect }) {
  const rows = data?.boxplot || [];
  return (
    <MetricSection
      enabled={enabled}
      title="P50–P90 range by office"
      subtitle="SRO mart wait_p50–wait_p90 — not fabricated quartiles"
      testid="metric-boxplot"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <RangeBar
        rows={rows}
        nameKey="name"
        loKey="p50"
        hiKey="p90"
        idKey="code"
        onSelect={(code) => onSelect && onSelect(code)}
        testid="metric-boxplot-range"
        ariaLabel="Office wait P50 to P90 range"
      />
      <DataTable
        rowKey="code"
        rows={rows}
        onRow={(r) => onSelect && onSelect(r.code)}
        columns={[
          { key: "name", label: "Office" },
          { key: "district", label: "District" },
          { key: "p50", label: "P50" },
          { key: "p90", label: "P90" },
          { key: "utilisation", label: "Util %" },
        ]}
      />
    </MetricSection>
  );
}

export function MetricDemandCapacity({ enabled, data, loading, error, onRetry }) {
  const rows = data?.demand_capacity || [];
  const chartRows = rows.slice(0, 16).map((r) => ({
    name: r.code || r.name,
    demand: Number(r.demand) || 0,
    capacity: Number(r.capacity) || 0,
    gap: r.gap,
    ...r,
  }));
  return (
    <ChartFrame
      enabled={enabled}
      title="Demand vs capacity"
      subtitle="Office mart — observed, not simulated"
      testid="metric-demand-capacity"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Demand versus capacity paired bars"
      table={{
        columns: [
          { key: "name", label: "Office" },
          { key: "demand", label: "Demand" },
          { key: "capacity", label: "Capacity" },
          { key: "gap", label: "Gap" },
          { key: "utilisation", label: "Util %" },
          { key: "staff", label: "Staff" },
          { key: "backlog", label: "Backlog" },
        ],
        rows: rows.map((r, i) => ({ ...r, id: r.code || r.name || i })),
        rowKey: "id",
      }}
    >
      <CatBar
        framed={false}
        rows={chartRows}
        nameKey="name"
        bars={[
          { key: "demand", name: "Demand", fill: seriesColor("demand") },
          { key: "capacity", name: "Capacity", fill: seriesColor("capacity") },
        ]}
        height={260}
        ariaLabel="Demand versus capacity paired bars"
        testid="metric-demand-capacity-bars"
      />
    </ChartFrame>
  );
}

export function MetricInflowOutflow({ enabled, data, loading, error, onRetry }) {
  const rows = data?.inflow_outflow || [];
  const chart = rows.map((r) => ({ period: r.period, value: r.inflow, outflow: r.outflow, p50: r.inflow, p90: r.outflow }));
  return (
    <MetricSection
      enabled={enabled}
      title="Inflow vs disposal"
      subtitle="Pending vs completed facts by month · clearance ratio is descriptive"
      testid="metric-inflow"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <MetricChart type="line" rows={chart} height={220} label="Inflow vs outflow" />
      <DataTable
        rowKey="period"
        rows={rows}
        columns={[
          { key: "period", label: "Month" },
          { key: "inflow", label: "Inflow" },
          { key: "outflow", label: "Outflow" },
          { key: "clearance_ratio", label: "Clearance %" },
        ]}
      />
    </MetricSection>
  );
}

export function MetricBurnDown({ enabled, data, loading, error, onRetry }) {
  const rows = data?.burn_down || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Backlog burn-down"
      subtitle="Linear clear of PEN-01 over CAP-05 days — descriptive, not a forecast model"
      testid="metric-burndown"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <MetricChart type="area" rows={rows} xKey="period" yKey="value" height={200} label="Burn-down" />
    </MetricSection>
  );
}

export function MetricOpsHeatmaps({ enabled, data, loading, error, onRetry, onSelect }) {
  const maps = (data?.heatmaps || []).filter((m) => (m.rows || []).length);
  const fallback = data?.heatmap ? [{ title: data.heatmap_title || "Heatmap", rows: data.heatmap }] : [];
  const blocks = maps.length ? maps : fallback;
  return (
    <MetricSection
      enabled={enabled}
      title="Operational heatmaps"
      subtitle={data?.heatmap_title || "Slot × weekday uses appointment_slots.date — not clock hours"}
      testid="metric-ops-heatmaps"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && blocks.length === 0}
    >
      <div className="grid lg:grid-cols-2 gap-4">
        {blocks.map((b) => (
          <div key={b.title || b.kind}>
            <div className="label-xs mb-2">{b.title}</div>
            <MetricHeatmapGrid rows={b.rows} onSelect={onSelect} colKey={heatmapColKey(null, b.kind)} />
          </div>
        ))}
      </div>
    </MetricSection>
  );
}

export function MetricBreachQueue({ enabled, data, loading, error, onRetry, offset, limit, onOffset }) {
  const rows = data?.breach_queue || data?.exceptions || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Preventive SLA queue"
      subtitle="Age-based breach band — not a model score. Human review required; no automatic action."
      testid="metric-breach-queue"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0 && !(offset > 0)}
      emptyLabel="No at-risk or breached cases in scope"
    >
      <DataTable
        windowed
        rowKey="id"
        rows={rows}
        columns={[
          { key: "id", label: "Case" },
          { key: "stage", label: "Stage" },
          { key: "age_days", label: "Age" },
          { key: "remaining_sla", label: "SLA left" },
          { key: "predicted_breach_band", label: "Band" },
          { key: "bottleneck", label: "Bottleneck" },
          { key: "owner", label: "Owner" },
          { key: "recommended_action", label: "Next action" },
          { key: "status", label: "Status" },
        ]}
      />
      <ExceptionsPager data={data} offset={offset} limit={limit} onOffset={onOffset} />
    </MetricSection>
  );
}

export function MetricSimulation({ enabled, metricId, scope, offices }) {
  const [addedStaff, setAddedStaff] = useState(1);
  const [addedCounters, setAddedCounters] = useState(0);
  const [extendedHours, setExtendedHours] = useState(0);
  const [redistribute, setRedistribute] = useState(false);
  const [sro, setSro] = useState(scope?.sro || "");
  const [result, setResult] = useState(null);
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  const options = useMemo(() => {
    const fromRows = (offices || []).map((o) => o.code || o.name).filter(Boolean);
    if (scope?.sro && !fromRows.includes(scope.sro)) fromRows.unshift(scope.sro);
    return [...new Set(fromRows)];
  }, [offices, scope?.sro]);

  if (!enabled) return null;

  const run = async () => {
    setBusy(true);
    setErr(null);
    try {
      const { data } = await api.post(`/metrics/${encodeURIComponent(metricId)}/simulate`, {
        sro_code: sro || scope?.sro,
        added_staff: Number(addedStaff) || 0,
        added_counters: Number(addedCounters) || 0,
        extended_hours: Number(extendedHours) || 0,
        redistribute,
      });
      setResult(data);
    } catch (e) {
      setErr(formatApiError(e.response?.data?.detail || e.message));
    } finally {
      setBusy(false);
    }
  };

  return (
    <MetricSection
      title="Scenario simulation"
      subtitle="Uses the existing office_simulate formula. Extended hours map to the 0.05 counter factor. Labelled simulation — not observed."
      testid="metric-simulation"
    >
      <div className="flex flex-wrap gap-3 items-end mb-3">
        <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5">
          SRO
          <select className="btn-ghost text-xs px-2 py-1.5" value={sro} onChange={(e) => setSro(e.target.value)} aria-label="Simulation SRO">
            <option value="">Select office</option>
            {options.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5">
          + staff
          <input className="btn-ghost text-xs px-2 py-1.5 w-20" type="number" min="0" max="50" value={addedStaff} onChange={(e) => setAddedStaff(e.target.value)} />
        </label>
        <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5">
          + counters
          <input className="btn-ghost text-xs px-2 py-1.5 w-20" type="number" min="0" max="20" value={addedCounters} onChange={(e) => setAddedCounters(e.target.value)} />
        </label>
        <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5">
          Extended hours
          <input className="btn-ghost text-xs px-2 py-1.5 w-20" type="number" min="0" max="12" value={extendedHours} onChange={(e) => setExtendedHours(e.target.value)} />
        </label>
        <label className="text-[11px] text-[var(--text-3)] flex items-center gap-1.5">
          <input type="checkbox" checked={redistribute} onChange={(e) => setRedistribute(e.target.checked)} />
          Equal-share redistribution (descriptive)
        </label>
        <button type="button" className="btn-primary text-xs px-3 py-1.5" onClick={run} disabled={busy || !(sro || scope?.sro)} data-testid="metric-simulate-run">
          {busy ? "Running…" : "Run simulation"}
        </button>
      </div>
      {err && <div className="text-sm text-[var(--crit)]" role="alert">{err}</div>}
      {!result && !err && <MetricEmptyState label="Simulation vs observed. Human review required before staffing changes." />}
      {result && (
        <div className="grid sm:grid-cols-2 gap-3 text-sm">
          <div className="panel p-3" data-testid="metric-sim-observed">
            <div className="label-xs mb-1">Observed</div>
            <div>Staff {result.observed?.staff ?? result.before?.staff}</div>
            <div>Wait P50 {result.observed?.wait_p50 ?? result.before?.wait_p50}</div>
            <div>Wait P90 {result.observed?.wait_p90 ?? result.before?.wait_p90}</div>
            <div>Utilisation {result.observed?.utilisation ?? result.before?.utilisation}</div>
          </div>
          <div className="panel p-3" data-testid="metric-sim-after">
            <div className="label-xs mb-1">Simulation</div>
            <div>Staff {result.simulation?.staff ?? result.after?.staff}</div>
            <div>Wait P50 {result.simulation?.wait_p50 ?? result.after?.wait_p50}</div>
            <div>Wait P90 {result.simulation?.wait_p90 ?? result.after?.wait_p90}</div>
            <div>Utilisation {result.simulation?.utilisation ?? result.after?.utilisation}</div>
            <div>Wait drop {result.wait_reduction_pct ?? "—"}%</div>
          </div>
          <p className="sm:col-span-2 text-xs text-[var(--text-3)]">{result.disclaimer || result.note}</p>
        </div>
      )}
    </MetricSection>
  );
}
