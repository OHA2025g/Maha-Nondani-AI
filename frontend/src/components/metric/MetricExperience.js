import React, { useMemo, useState } from "react";
import api from "../../lib/api";
import { formatApiError, scatterZoneCode, journeyStageFromSankey } from "../../lib/metricQuery";
import { MetricEmptyState, MetricSection } from "./MetricStates";
import Sankey from "@/components/viz/Sankey";
import Donut from "@/components/viz/Donut";
import ScatterPlot from "@/components/viz/ScatterPlot";

export function MetricAsrScatter({ enabled, data, loading, error, onRetry, onSelect }) {
  const rows = data?.scatter || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Market vs ASR"
      subtitle="Observed asr_zones — same grain as /asr/overview scatter"
      testid="metric-asr-scatter"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <ScatterPlot
        framed={false}
        rows={rows}
        xKey="asr"
        yKey="market"
        zKey="transactions"
        nameKey="zone"
        xName="ASR"
        yName="Market"
        onSelect={(p) => {
          const z = scatterZoneCode(p);
          if (z && onSelect) onSelect(z);
        }}
        height={280}
        ariaLabel="Market versus ASR scatter"
        testid="metric-asr-scatter-plot"
      />
    </MetricSection>
  );
}

export function MetricAsrSimulation({ enabled, metricId, zones, scope }) {
  const [pct, setPct] = useState(10);
  const [zone, setZone] = useState(scope?.extras?.zone || "");
  const [result, setResult] = useState(null);
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  const options = useMemo(() => [...new Set((zones || []).map((z) => z.name || z.id).filter(Boolean))], [zones]);
  if (!enabled) return null;
  const run = async () => {
    setBusy(true);
    setErr(null);
    try {
      const { data } = await api.post(`/metrics/${encodeURIComponent(metricId)}/simulate`, {
        zone_code: zone || options[0],
        proposed_change_pct: Number(pct) || 0,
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
      title="ASR revision simulation"
      subtitle="Same formula as /asr/simulate. Advisory only — not an automatic revision."
      testid="metric-asr-sim"
    >
      <div className="grid md:grid-cols-3 gap-3 mb-3">
        <label className="text-sm">
          <span className="label-xs block mb-1">Zone</span>
          <select className="w-full" value={zone} onChange={(e) => setZone(e.target.value)} data-testid="metric-asr-zone">
            <option value="">Select</option>
            {options.map((z) => <option key={z} value={z}>{z}</option>)}
          </select>
        </label>
        <label className="text-sm">
          <span className="label-xs block mb-1">Proposed change %</span>
          <input className="w-full" type="number" value={pct} onChange={(e) => setPct(e.target.value)} />
        </label>
      </div>
      <button type="button" className="btn-primary text-xs px-3 py-1.5" onClick={run} disabled={busy || !(zone || options[0])} data-testid="metric-asr-sim-run">
        {busy ? "Simulating…" : "Simulate"}
      </button>
      {err && <div className="text-sm text-[var(--crit)] mt-2" role="alert">{err}</div>}
      {result && (
        <dl className="grid sm:grid-cols-2 gap-2 text-sm mt-3">
          <div>Current ASR {result.current_asr}</div>
          <div>Proposed ASR {result.proposed_asr}</div>
          <div>Old divergence {result.old_divergence}</div>
          <div>New divergence {result.new_divergence}</div>
          <div>Revenue impact ₹L {result.revenue_impact_lakh}</div>
          <div>{result.kind === "simulation" ? "Simulation vs observed" : ""}</div>
        </dl>
      )}
      {!result && !err && <MetricEmptyState label="Run a simulation for a selected zone." />}
    </MetricSection>
  );
}

export function MetricJourneyExtras({ enabled, data, loading, error, onRetry, onSelect }) {
  const conv = data?.conversion || [];
  const langs = data?.languages || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Journey conversion and language"
      subtitle="Sankey of consecutive citizen_journey funnel counts (flow = min of adjacent stages). Language mix is a statewide annotation only — not a filter drill."
      testid="metric-journey-extras"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !conv.length && !langs.length}
    >
      <div className="grid lg:grid-cols-2 gap-4">
        <Sankey
          framed={false}
          testid="metric-journey-sankey"
          ariaLabel="Journey conversion Sankey"
          rows={conv}
          nameKey="stage"
          valueKey="count"
          onSelect={(n) => {
            const stage = journeyStageFromSankey(n);
            if (stage && onSelect) onSelect(stage);
          }}
          table={{
            columns: [
              { key: "stage", label: "Stage" },
              { key: "count", label: "Count" },
              { key: "conversion_pct", label: "Conv %" },
              { key: "drop_pct", label: "Drop %" },
            ],
            rows: conv.map((r) => ({ ...r, id: r.stage })),
            rowKey: "id",
          }}
        />
        <Donut
          framed={false}
          testid="metric-journey-languages"
          ariaLabel="Journey language mix (statewide annotation)"
          rows={langs}
          nameKey="driver"
          valueKey="impact"
          table={{
            columns: [
              { key: "driver", label: "Language" },
              { key: "impact", label: "Share %" },
            ],
            rows: langs.map((r, i) => ({ ...r, id: r.driver || i })),
            rowKey: "id",
          }}
        />
      </div>
    </MetricSection>
  );
}
