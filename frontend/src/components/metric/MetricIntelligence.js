import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api, { downloadExport } from "../../lib/api";
import { DataTable, Badge } from "../kit";
import { MetricEmptyState, MetricSection, ExceptionsPager } from "./MetricStates";
import { relatedMetricHref } from "../../lib/metricLinks";
import { formatApiError, metricQueryString } from "../../lib/metricQuery";
import NodeLink from "@/components/viz/NodeLink";
import Histogram from "@/components/viz/Histogram";

const ACTION_HINT = {
  RSK: "Review high-risk indicators in the officer queue. Do not treat a score as an allegation.",
  NW: "Open the network graph and inspect linked entities. Investigation lead only.",
  PEN: "Review ageing cases approaching SLA. No automatic refusal.",
  SRV: "Investigate SRO wait and slot mix. Simulation is advisory.",
  CAP: "Rebalance appointment slots or staffing via simulation — not auto-applied.",
  PAY: "Check reconciliation exceptions (paid-not-defaced / unmatched).",
  CIT: "Review journey drop-off and grievance themes for service improvement.",
  ASR: "Review high-divergence zones; ASR simulation is not an automatic revision.",
  SYS: "Review open incidents and connector health with IT.",
  DQA: "Review missing-field heat and certification gaps with the data steward.",
  REV: "Investigate district contribution to variance versus target.",
  REG: "Review instrument mix and office throughput for the selected scope.",
  default: "Open a governed work-queue case for this metric and scope. Human review required.",
};

export function MetricExceptions({ enabled, data, loading, error, onRetry, offset, limit, onOffset }) {
  const rows = data?.exceptions || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Exceptions / queue"
      testid="metric-exceptions"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0 && !(offset > 0)}
      emptyLabel="No exceptions in scope"
    >
      <Histogram
        framed={false}
        testid="exceptions-age-hist"
        ariaLabel="Exception age histogram for this page"
        rows={(() => {
          const buckets = { "0-7": 0, "8-14": 0, "15-30": 0, "31-60": 0, "60+": 0 };
          rows.forEach((r) => {
            const d = Number(r.age_days) || 0;
            if (d > 60) buckets["60+"] += 1;
            else if (d > 30) buckets["31-60"] += 1;
            else if (d > 14) buckets["15-30"] += 1;
            else if (d > 7) buckets["8-14"] += 1;
            else buckets["0-7"] += 1;
          });
          return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
        })()}
      />
      <div className="mt-4">
      <DataTable windowed rowKey="id" rows={rows} columns={[
        { key: "id", label: "ID" },
        { key: "title", label: "Title" },
        { key: "district", label: "District" },
        { key: "stage", label: "Stage" },
        { key: "age_days", label: "Age" },
        { key: "remaining_sla", label: "SLA left" },
        { key: "owner", label: "Owner" },
        { key: "recommended_action", label: "Next action" },
        { key: "severity", label: "Severity" },
        { key: "score", label: "Score" },
        { key: "reason", label: "Reason" },
        { key: "status", label: "Status" },
      ]} />
      </div>
      <ExceptionsPager data={data} offset={offset} limit={limit} onOffset={onOffset} />
    </MetricSection>
  );
}

export function MetricEvidence({ enabled, data, loading, error, onRetry }) {
  const items = data?.evidence || [];
  const txns = items.filter((x) => x.type === "transaction" || x.id);
  const tableRows = txns.length > 0 && txns.every((x) => x.id)
    ? txns
    : items.map((x, i) => ({
      id: x.id || x.key || `ev-${i}`,
      type: x.type || "fact",
      title: x.title || x.label || x.note || x.id || "—",
      detail: x.detail || x.value || x.district || x.sro || "—",
    }));
  return (
    <MetricSection
      enabled={enabled}
      title="Evidence"
      subtitle={data?.note}
      testid="metric-evidence"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && items.length === 0}
    >
      <DataTable
        rowKey="id"
        rows={tableRows}
        columns={txns.length > 0 && txns.every((x) => x.id) ? [
          { key: "id", label: "ID" },
          { key: "date", label: "Date" },
          { key: "article", label: "Instrument" },
          { key: "stage", label: "Stage" },
          { key: "age_days", label: "Age" },
          { key: "sla_status", label: "SLA" },
          { key: "officer", label: "Officer" },
          { key: "consideration", label: "Consideration" },
          { key: "duty", label: "Duty" },
          { key: "fee", label: "Fee" },
          { key: "district", label: "Location" },
          { key: "sro", label: "SRO" },
          { key: "status", label: "Status" },
        ] : [
          { key: "type", label: "Type" },
          { key: "title", label: "Title" },
          { key: "detail", label: "Detail" },
        ]}
      />
    </MetricSection>
  );
}

export function MetricLineage({ enabled, data, loading, error, onRetry }) {
  return (
    <MetricSection
      enabled={enabled}
      title="Data lineage"
      testid="metric-lineage"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !data}
    >
      <div className="flex flex-wrap gap-2 mb-3" data-testid="metric-lineage-flags">
        {data?.overlay_hold ? (
          <span data-testid="metric-lineage-overlay-hold"><Badge status="Watch">Overlay hold</Badge></span>
        ) : null}
        {data?.certify_match === true ? (
          <span data-testid="metric-lineage-certify-match"><Badge status="Healthy">Certify match</Badge></span>
        ) : null}
        {data?.certify_match === false && !data?.overlay_hold ? (
          <span data-testid="metric-lineage-certify-gap"><Badge status="Degraded">Certify gap</Badge></span>
        ) : null}
        {data?.collision_status ? (
          <span data-testid="metric-lineage-collision"><Badge status="Medium">{data.collision_status}</Badge></span>
        ) : null}
      </div>
      <dl className="grid md:grid-cols-2 gap-2 text-sm mb-4">
        <div><span className="label-xs">Formula</span><div>{data?.formula}</div></div>
        <div><span className="label-xs">Transform</span><div>{data?.transform}</div></div>
        <div><span className="label-xs">Sources</span><div>{(data?.source_datasets || []).join(", ")}</div></div>
        <div><span className="label-xs">Version</span><div>{data?.metric_version} · {data?.as_of}</div></div>
        <div><span className="label-xs">Sample record</span><div>{data?.sample_record || "—"}</div></div>
      </dl>
      {(data?.chain || []).length ? (
        <NodeLink
          chain={data.chain}
          testid="metric-lineage-chain"
          ariaLabel="Metric lineage chain"
        />
      ) : null}
    </MetricSection>
  );
}

function RelatedList({ title, rows, scope }) {
  if (!rows.length) return null;
  return (
    <div className="mb-3 last:mb-0">
      <div className="label-xs mb-2">{title}</div>
      <ul className="flex flex-wrap gap-2" data-testid={`metric-related-${title.toLowerCase().replace(/\s+/g, "-")}`}>
        {rows.map((r) => (
          <li key={`${title}-${r.id}`}>
            <Link
              className="btn-ghost text-xs px-3 py-1.5"
              data-testid={`metric-related-chip-${r.id}`}
              to={relatedMetricHref(r.id, scope)}
              title={r.edgeType ? `${r.edgeType} · preserves current filters` : "Preserves current filters"}
            >
              {r.id}{r.label && r.label !== r.id ? ` · ${r.label}` : ""}
              {r.edgeType ? <span className="text-[var(--text-3)] ml-1">({r.edgeType})</span> : null}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function edgeRows(metric, relatedCatalog) {
  const byId = Object.fromEntries((relatedCatalog || []).map((r) => [r.id, r]));
  const mid = metric?.id || metric?.canonical_id;
  const edges = metric?.relation_edges || [];
  const seen = new Set();
  const rows = [];
  edges.forEach((e) => {
    const other = e.from === mid ? e.to : e.from;
    if (!other || other === mid || seen.has(other)) return;
    seen.add(other);
    const hit = byId[other];
    rows.push({
      id: other,
      label: hit?.label || other,
      edgeType: e.type,
    });
  });
  (metric?.related_metrics || []).forEach((id) => {
    if (!id || seen.has(id)) return;
    seen.add(id);
    const hit = byId[id];
    rows.push({ id, label: hit?.label || id });
  });
  return rows;
}

export function MetricRelated({ enabled, data, metric, scope, loading, error, onRetry }) {
  const catalog = data?.related || [];
  const fromEdges = edgeRows(metric, catalog);
  const related = fromEdges.length
    ? fromEdges
    : (catalog.length
      ? catalog
      : (metric?.related_metrics || []).map((id) => ({ id, label: id })));
  const drivers = (metric?.driver_metrics || []).map((id) => ({ id, label: id }));
  const dependents = (metric?.dependent_metrics || []).map((id) => ({ id, label: id }));
  const empty = !related.length && !drivers.length && !dependents.length;
  return (
    <MetricSection
      enabled={enabled}
      title="Related metrics"
      subtitle="Registry edges only — clicks keep the current filter grain"
      testid="metric-related"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && empty}
    >
      <RelatedList title="Related" rows={related} scope={scope} />
      <RelatedList title="Drivers" rows={drivers} scope={scope} />
      <RelatedList title="Dependent metrics" rows={dependents} scope={scope} />
    </MetricSection>
  );
}

export function MetricAINarrative({ enabled, metricId, scope }) {
  const [text, setText] = useState("");
  const [disclaimer, setDisclaimer] = useState("");
  const [official, setOfficial] = useState("");
  const [unit, setUnit] = useState("");
  const [formula, setFormula] = useState("");
  const [source, setSource] = useState("");
  const [generated, setGenerated] = useState(false);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(null);
  const qs = metricQueryString(scope, scope?.extras);
  const prevQs = useRef(qs);
  const run = useCallback(async () => {
    if (!metricId) return;
    setLoading(true);
    setErr(null);
    try {
      const { data } = await api.post(`/metrics/${encodeURIComponent(metricId)}/narrative`, {
        fy: scope.fy,
        geoLevel: scope.geoLevel,
        geoKey: scope.geoKey,
        district: scope.district,
        division: scope.division,
        sro: scope.sro,
        compare_to: scope.compare_to,
        article: scope.article,
        urbanRural: scope.urbanRural,
        ...(scope.extras || {}),
      });
      setText(data.reply);
      setDisclaimer(data.disclaimer || "");
      setOfficial(data.official_value == null ? "" : String(data.official_value));
      setUnit(data.unit || "");
      setFormula(data.formula || "");
      setSource(data.source || (data.live ? "mistral" : "template"));
      setGenerated(Boolean(data.generated));
    } catch (e) {
      setErr(formatApiError(e.response?.data?.detail || e.message));
    } finally {
      setLoading(false);
    }
  }, [metricId, qs, scope]);

  useEffect(() => {
    if (!enabled || !generated) return undefined;
    if (prevQs.current === qs) return undefined;
    prevQs.current = qs;
    run();
    return undefined;
  }, [enabled, generated, qs, run]);

  if (!enabled) return null;
  return (
    <MetricSection title="AI narrative" subtitle="Scope-aware; decision-support only" testid="metric-narrative">
      <button type="button" className="btn-primary text-xs px-3 py-1.5 mb-3" onClick={run} disabled={loading} data-testid="metric-narrative-run">
        {loading ? "Generating…" : "Explain this metric"}
      </button>
      {err && <div className="text-sm text-[var(--crit)]" role="alert">{err}</div>}
      {generated && text && (
        <p className="text-xs text-[var(--text-3)] mb-2" data-testid={source === "mistral" ? "metric-narrative-live" : "metric-narrative-fallback"}>
          {source === "mistral" ? "Generated · live model" : "Generated · template fallback"}
        </p>
      )}
      {(official || formula || unit) && (
        <p className="text-xs text-[var(--text-3)] mb-2" data-testid="metric-narrative-official">
          Official value: {official || "—"}{unit ? ` ${unit}` : ""} · Formula: {formula || "—"}
        </p>
      )}
      {text && <p className="text-sm text-[var(--text-2)]">{text}</p>}
      {disclaimer && <p className="text-xs text-[var(--text-3)] mt-2">{disclaimer}</p>}
      {!text && !err && !loading && <MetricEmptyState label="Generate a narrative for the current filters." />}
    </MetricSection>
  );
}

export function MetricActions({ enabled, metricId, scope, family }) {
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  if (!enabled) return null;
  const hint = ACTION_HINT[family] || ACTION_HINT.default;
  const assign = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/metrics/${encodeURIComponent(metricId)}/actions`, {
        district: scope.district || (scope.geoLevel === "district" ? scope.geoKey : null),
        division: scope.division || (scope.geoLevel === "division" ? scope.geoKey : null),
        note: hint,
      });
      setMsg(`Created ${data.id || "case"} — human review required; not automatic enforcement.`);
    } catch (e) {
      setMsg(formatApiError(e.response?.data?.detail || e.message));
    } finally {
      setBusy(false);
    }
  };
  return (
    <MetricSection title="Recommended action" testid="metric-actions">
      <p className="text-sm text-[var(--text-2)] mb-3">{hint}</p>
      <button type="button" className="btn-primary text-xs px-3 py-1.5" onClick={assign} disabled={busy} data-testid="metric-assign">
        {busy ? "Assigning…" : "Assign review"}
      </button>
      {msg && <div className="text-xs mt-2 text-[var(--text-3)]">{msg}</div>}
    </MetricSection>
  );
}

export function MetricExport({ enabled, metricId, scope }) {
  if (!enabled) return null;
  const qs = metricQueryString(scope, scope.extras);
  const base = `/metrics/${encodeURIComponent(metricId)}`;
  return (
    <MetricSection title="Export" testid="metric-export">
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className="btn-ghost text-xs px-3 py-1.5"
          data-testid="metric-export-btn"
          onClick={() => downloadExport(`${base}/export.csv?${qs}`, `${metricId}_export.csv`)}
        >
          Download CSV
        </button>
        <button
          type="button"
          className="btn-ghost text-xs px-3 py-1.5"
          data-testid="metric-export-xlsx"
          onClick={() => downloadExport(`${base}/export.xlsx?${qs}`, `${metricId}_export.xlsx`)}
        >
          Download Excel
        </button>
        <button
          type="button"
          className="btn-ghost text-xs px-3 py-1.5"
          data-testid="metric-export-pdf"
          onClick={() => downloadExport(`${base}/export.pdf?${qs}`, `${metricId}_export.pdf`)}
        >
          Download PDF pack
        </button>
      </div>
      <p className="text-xs text-[var(--text-3)] mt-2">
        CSV, Excel, and PDF packs include metric identity, FY, scope, timestamp, filters, and certification notes. Export is permissioned and audited. PDF is a native report-service binary (not PAdES-signed). Letterhead HTML remains available for print via the office scorecard. No separate report page.
      </p>
    </MetricSection>
  );
}
