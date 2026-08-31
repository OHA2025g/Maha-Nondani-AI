import React, { useMemo, useState } from "react";
import NetworkGraph from "../NetworkGraph";
import { CHART, DataTable } from "../kit";
import api from "../../lib/api";
import { formatApiError } from "../../lib/metricQuery";
import { MetricChart } from "./MetricVisual";
import { MetricEmptyState, MetricSection, ExceptionsPager } from "./MetricStates";
import RankedBar from "@/components/viz/RankedBar";
import Funnel from "@/components/viz/Funnel";
import Pareto from "@/components/viz/Pareto";
import Histogram from "@/components/viz/Histogram";
import ChartFrame from "@/components/viz/ChartFrame";
import ScatterPlot from "@/components/viz/ScatterPlot";
import NodeLink from "@/components/viz/NodeLink";
import Timeline from "@/components/viz/Timeline";

/** Score-band histogram from queue rows — uses band labels when present (masked/banded). */
function scoreBandBuckets(rows) {
  const bands = { High: 0, Medium: 0, Low: 0 };
  (rows || []).forEach((r) => {
    const band = r.band || r.severity;
    if (band && bands[band] != null) {
      bands[band] += 1;
      return;
    }
    const score = Number(r.score);
    if (Number.isNaN(score)) return;
    bands[score >= 80 ? "High" : score >= 50 ? "Medium" : "Low"] += 1;
  });
  return Object.entries(bands).map(([bucket, count]) => ({ bucket, count }));
}

export function MetricReviewQueue({ enabled, data, loading, error, onRetry, onSelect, offset, limit, onOffset }) {
  const rows = data?.exceptions || [];
  const buckets = useMemo(() => scoreBandBuckets(data?.exceptions || []), [data?.exceptions]);
  const queueCols = [
    { key: "id", label: "Lead" },
    { key: "district", label: "District" },
    { key: "sro", label: "SRO" },
    { key: "score", label: "Score" },
    { key: "reason", label: "Reason" },
    { key: "exposure_lakh", label: "Potential exposure ₹L" },
    { key: "remaining_sla", label: "SLA left" },
    { key: "owner", label: "Owner" },
    { key: "recommended_action", label: "Next action" },
    { key: "language", label: "Language" },
    { key: "status", label: "Status" },
  ];
  return (
    <MetricSection
      enabled={enabled}
      title="Officer review queue"
      subtitle="Analytical leads — human review required; no automatic allegation, penalty, or refusal."
      testid="metric-review-queue"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0 && !(offset > 0)}
      emptyLabel="No leads in scope"
    >
      {buckets.some((b) => b.count > 0) ? (
        <div className="mb-4">
          <Histogram
            framed={false}
            title={undefined}
            testid="metric-review-score-hist"
            ariaLabel="Review queue score bands"
            rows={buckets}
            nameKey="bucket"
            valueKey="count"
          />
        </div>
      ) : null}
      <DataTable
        windowed
        rowKey="id"
        rows={rows}
        onRow={(r) => onSelect && onSelect(r)}
        columns={queueCols}
      />
      <ExceptionsPager data={data} offset={offset} limit={limit} onOffset={onOffset} />
    </MetricSection>
  );
}

export function MetricExplainability({ enabled, data, loading, error, onRetry }) {
  const exp = data?.explainability || (data?.evidence || []).find((x) => x.explainability)?.explainability;
  const weights = exp?.feature_weights || exp?.model_contributions || [];
  const hits = exp?.rule_hits || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Explainability"
      subtitle={exp?.disclaimer || "risk-rules-v1.2 — administrative explainability, not an official finding."}
      testid="metric-explainability"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !exp}
    >
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2 text-xs text-[var(--text-2)] mb-3">
        <div>Score {exp?.risk_score ?? "—"} · band {exp?.risk_band ?? "—"}</div>
        <div>Model {exp?.model_version || "—"}</div>
        <div>Confidence {exp?.confidence ?? exp?.confidence_calibrated ?? "—"}</div>
        <div>Calculated {exp?.calculated_at || "—"}</div>
        <div>Human outcome {exp?.human_outcome || exp?.human_status || "—"}</div>
        <div>Reasons {(exp?.reason_codes || []).join(" · ") || "—"}</div>
      </div>
      <RankedBar
        framed={false}
        testid="metric-feature-weights"
        ariaLabel="Feature weight tornado"
        rows={weights}
        nameKey="feature"
        valueKey="weight"
        table={{
          columns: [
            { key: "feature", label: "Feature" },
            { key: "weight", label: "Weight" },
          ],
          rows: weights.map((r, i) => ({ ...r, id: r.feature || i })),
          rowKey: "id",
        }}
      />
      {hits.length ? (
        <p className="text-xs text-[var(--text-3)] mt-2">Rule hits (indicators): {hits.map((h) => h.code).join(" · ")}</p>
      ) : null}
      {exp?.top_reasons?.length ? (
        <p className="text-xs text-[var(--text-3)] mt-1">Top reasons: {exp.top_reasons.join(" · ")}</p>
      ) : null}
    </MetricSection>
  );
}

export function MetricComparables({ enabled, data, loading, error, onRetry }) {
  const rows = useMemo(() => {
    const list = (data?.comparables || data?.explainability?.comparables || []).map((r) => ({
      ...r,
      subject: Boolean(r.subject || r.kind === "subject"),
    }));
    if (!list.some((r) => r.subject) && list.length) {
      let best = 0;
      list.forEach((r, i) => {
        const d = Number(r.distance_m);
        const cur = Number(list[best].distance_m);
        if (!Number.isNaN(d) && (Number.isNaN(cur) || d < cur)) best = i;
      });
      list[best] = { ...list[best], subject: true };
    }
    return list;
  }, [data?.comparables, data?.explainability?.comparables]);

  return (
    <ChartFrame
      enabled={enabled}
      title="Comparable properties"
      subtitle="Same comps as risk case detail — decision-support only. Subject highlighted."
      testid="metric-comparables"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Comparable properties scatter with subject highlighted"
      table={{
        columns: [
          { key: "id", label: "Comparable" },
          { key: "rate", label: "Rate" },
          { key: "distance_m", label: "Distance m" },
        ],
        rows: rows.map((r, i) => ({ ...r, id: r.id || i })),
        rowKey: "id",
      }}
    >
      <ScatterPlot
        framed={false}
        rows={rows}
        xKey="distance_m"
        yKey="rate"
        nameKey="id"
        highlightKey="subject"
        xName="Distance m"
        yName="Rate"
        onSelect={(p) => {}}
        height={260}
        ariaLabel="Comparable properties scatter with subject highlighted"
        testid="metric-comps-scatter"
      />
    </ChartFrame>
  );
}

export function MetricRecovery({ enabled, data, loading, error, onRetry }) {
  const rec = data?.recovery;
  const rows = rec?.pipeline || [];
  const fp = data?.fp_trend || [];
  const recTrend = data?.recovery_trend || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Recovery pipeline"
      subtitle={rec?.note || "Same fractions as /wave/risk/recovery. Flag ≠ finding."}
      testid="metric-recovery"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !rec}
    >
      <div className="grid sm:grid-cols-3 gap-3 text-sm mb-3">
        <div>Confirmed cases {rec?.confirmed_cases ?? "—"}</div>
        <div>Potential exposure ₹L {rec?.exposure_lakh ?? "—"}</div>
        <div>Recovered ₹L {rec?.recovered_lakh ?? "—"}</div>
      </div>
      <Funnel
        framed={false}
        testid="metric-recovery-funnel"
        ariaLabel="Recovery pipeline funnel"
        rows={rows}
        nameKey="stage"
        valueKey="count"
        table={{
          columns: [
            { key: "stage", label: "Stage" },
            { key: "count", label: "Count" },
          ],
          rows: rows.map((r) => ({ ...r, id: r.stage })),
          rowKey: "id",
        }}
      />
      {fp.length ? (
        <div className="mt-4">
          <div className="label-xs mb-2">False-positive indicator trend</div>
          <MetricChart type="line" rows={fp} yKey="value" height={180} label="False-positive trend" />
        </div>
      ) : null}
      {recTrend.length ? (
        <div className="mt-4">
          <div className="label-xs mb-2">Recovery trend (₹ Lakh)</div>
          <MetricChart type="area" rows={recTrend} yKey="value" height={180} label="Recovery trend" />
        </div>
      ) : null}
    </MetricSection>
  );
}

export function MetricNetworkPanel({ enabled, data, loading, error, onRetry, onSelect, onNetwork }) {
  const graph = data?.network_graph;
  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];
  const linkNodes = nodes.map((n, i) => ({
    id: String(n.id || n.name || `n-${i}`),
    label: n.label || n.name || n.id,
    name: n.label || n.name || n.id,
    type: (n.type || "").toLowerCase(),
    risk: n.risk || n.score || 1,
    value: n.risk || n.score || 1,
    network: graph?.network_id,
  }));
  const handleNode = (n) => {
    if (!n) return;
    if (onNetwork && (n.network || graph?.network_id)) onNetwork(n.network || graph.network_id);
    if (onSelect && n.id) onSelect({ ...n, id: n.id });
  };
  return (
    <MetricSection
      enabled={enabled}
      title="Entity relationship graph"
      subtitle={graph?.network_id ? `${graph.network_id} · cycles ${graph.cycle_count ?? "—"} · party labels masked for non-HQ` : "Select a network from the breakdown"}
      testid="metric-network-graph"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && nodes.length === 0}
      emptyLabel="No network graph in scope"
    >
      {nodes.length ? (
        <div className="grid lg:grid-cols-2 gap-4">
          <NetworkGraph nodes={nodes} edges={edges} onSelect={onSelect} />
          <NodeLink
            framed={false}
            testid="metric-network-nodelink"
            ariaLabel="Network node link"
            layout="ring"
            rows={linkNodes}
            edges={edges.map((e) => ({ source: String(e.source), target: String(e.target) }))}
            onSelect={handleNode}
            table={{
              columns: [
                { key: "id", label: "ID" },
                { key: "label", label: "Entity" },
                { key: "type", label: "Type" },
              ],
              rows: linkNodes,
              rowKey: "id",
              onRow: handleNode,
            }}
          />
        </div>
      ) : (
        <MetricEmptyState label="Open a network lead to view the graph." />
      )}
    </MetricSection>
  );
}

export function MetricNwTimeline({ enabled, data, loading, error, onRetry, onStatus }) {
  const rows = data?.investigation_timeline || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Investigation timeline"
      subtitle="investigationStatus from network leads — filter via status click"
      testid="metric-nw-timeline"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <Timeline
        framed={false}
        testid="metric-nw-timeline-chart"
        ariaLabel="Network investigation status timeline"
        rows={rows}
        dateKey="date"
        nameKey="name"
        onSelect={(r) => {
          const st = r?.status || r?.event;
          if (st && onStatus) onStatus(st);
        }}
        table={{
          columns: [
            { key: "date", label: "When" },
            { key: "name", label: "Network" },
            { key: "status", label: "Status" },
            { key: "value", label: "Score" },
          ],
          rows: rows.map((r, i) => ({ ...r, id: r.name || i })),
          rowKey: "id",
          onRow: (r) => {
            if (r?.status && onStatus) onStatus(r.status);
          },
        }}
      />
    </MetricSection>
  );
}

export function MetricNetworkIntel({ enabled, data, loading, error, onRetry, onSelect }) {
  const centrality = data?.centrality || [];
  const shared = data?.shared_identifiers || [];
  const clusters = data?.clusters || [];
  const cycles = data?.cycle_flags || [];
  const geo = data?.geo_concentration || [];
  const exposure = data?.exposure_pareto || [];
  const empty = !centrality.length && !shared.length && !clusters.length && !cycles.length && !geo.length && !exposure.length;
  const sharedKinds = useMemo(() => {
    const counts = {};
    (data?.shared_identifiers || []).forEach((r) => {
      const k = r.kind || "link";
      counts[k] = (counts[k] || 0) + 1;
    });
    return Object.entries(counts).map(([name, value]) => ({ name, value }));
  }, [data?.shared_identifiers]);

  return (
    <MetricSection
      enabled={enabled}
      title="Network intelligence"
      subtitle="Degree, shared identifiers, type clusters, and round-trip flags from the observed graph. Analytical lead only."
      testid="metric-network-intel"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && empty}
    >
      <div className="grid lg:grid-cols-2 gap-4">
        <div>
          <div className="label-xs mb-2">Centrality (degree)</div>
          <RankedBar
            framed={false}
            title={undefined}
            testid="metric-centrality"
            ariaLabel="Entity centrality by degree"
            rows={centrality}
            nameKey="name"
            valueKey="degree"
            onSelect={(r) => onSelect && r.id && onSelect(r)}
            table={{
              columns: [
                { key: "name", label: "Entity" },
                { key: "entityType", label: "Type" },
                { key: "degree", label: "Degree" },
                { key: "risk", label: "Risk" },
              ],
              rows: centrality.map((r, i) => ({ ...r, id: r.id || r.name || i })),
              rowKey: "id",
              onRow: (r) => onSelect && r.id && onSelect(r),
            }}
          />
        </div>
        <div data-testid="metric-shared-pair">
          <div className="label-xs mb-2">Shared identifiers</div>
          {sharedKinds.length ? (
            <RankedBar
              framed={false}
              testid="metric-shared-kinds"
              ariaLabel="Shared identifier kinds"
              rows={sharedKinds}
              nameKey="name"
              valueKey="value"
            />
          ) : null}
          <div className="mt-3">
            <DataTable
              rowKey="id"
              rows={shared.map((r, i) => ({ ...r, id: r.id || `${r.source}-${r.target}-${i}` }))}
              columns={[
                { key: "source", label: "From" },
                { key: "target", label: "To" },
                { key: "kind", label: "Kind" },
              ]}
            />
          </div>
        </div>
        <div>
          <div className="label-xs mb-2">Community clusters (node type)</div>
          <RankedBar
            framed={false}
            testid="metric-clusters"
            ariaLabel="Community clusters by node type"
            rows={clusters}
            nameKey="cluster"
            valueKey="count"
            table={{
              columns: [
                { key: "cluster", label: "Cluster" },
                { key: "count", label: "Count" },
              ],
              rows: clusters.map((r) => ({ ...r, id: r.cluster })),
              rowKey: "id",
            }}
          />
        </div>
        <div>
          <div className="label-xs mb-2">Round-trip / cycle indicators</div>
          <DataTable
            rowKey="id"
            rows={cycles}
            columns={[
              { key: "id", label: "Network" },
              { key: "district", label: "District" },
              { key: "cycle_count", label: "Cycles" },
              { key: "language", label: "Language" },
            ]}
          />
        </div>
        <div>
          <div className="label-xs mb-2">Geographic concentration</div>
          <RankedBar
            framed={false}
            testid="metric-geo-concentration"
            ariaLabel="Network geographic concentration"
            rows={geo}
            nameKey="district"
            valueKey="count"
            table={{
              columns: [
                { key: "district", label: "District" },
                { key: "count", label: "Networks" },
                { key: "exposure_lakh", label: "Potential exposure ₹L" },
              ],
              rows: geo.map((r) => ({ ...r, id: r.district })),
              rowKey: "id",
            }}
          />
        </div>
        <div>
          <div className="label-xs mb-2">Network exposure Pareto</div>
          <Pareto
            framed={false}
            testid="metric-exposure-pareto"
            ariaLabel="Network exposure Pareto"
            rows={exposure}
            nameKey="driver"
            valueKey="impact"
            referencePct={80}
            table={{
              columns: [
                { key: "driver", label: "Network" },
                { key: "impact", label: "Exposure ₹L" },
                { key: "district", label: "District" },
              ],
              rows: exposure.map((r, i) => ({ ...r, id: r.driver || i })),
              rowKey: "id",
            }}
          />
        </div>
      </div>
    </MetricSection>
  );
}

export function MetricInvestigativeEvidence({ enabled, data, loading, error, onRetry }) {
  const pack = data?.investigative_pack;
  if (!enabled) return null;
  return (
    <MetricSection
      enabled={enabled}
      title="Investigative evidence"
      subtitle={pack?.note || "Purpose-based access. Party labels masked for non-HQ."}
      testid="metric-investigative"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !pack}
    >
      {pack ? (
        <div className="grid lg:grid-cols-2 gap-4 text-sm">
          <EvidenceTable title="Parties" rows={pack.parties} keys={["id", "label", "risk"]} />
          <EvidenceTable title="Properties" rows={pack.properties} keys={["id", "label"]} />
          <EvidenceTable title="Witnesses" rows={pack.witnesses} keys={["id", "label"]} />
          <EvidenceTable title="Intermediaries" rows={pack.intermediaries} keys={["id", "label"]} />
          <EvidenceTable title="Documents / transacted" rows={pack.documents} keys={["source", "target", "type"]} />
          <EvidenceTable title="Shared identifiers" rows={pack.shared_identifiers} keys={["source", "target", "type"]} />
          <EvidenceTable title="Witness links" rows={pack.witness_links} keys={["source", "target", "type"]} />
          <EvidenceTable title="Ownership / relationship history" rows={pack.ownership_history} keys={["event", "from", "to"]} />
          <p className="text-xs text-[var(--text-3)] lg:col-span-2">
            Payments, refund-beneficiary links, and common addresses are not in the network mart
            {pack.masked ? " · identifiers masked for this role" : ""}.
          </p>
        </div>
      ) : (
        <MetricEmptyState label="Open a network to load the evidence pack." />
      )}
    </MetricSection>
  );
}

function EvidenceTable({ title, rows, keys }) {
  const list = (rows || []).map((r, i) => ({ ...r, _k: r.id || r.source || `${title}-${i}` }));
  const valueKey = keys.includes("risk") ? "risk" : null;
  const chartRows = valueKey
    ? list
      .filter((r) => r[valueKey] != null && r[valueKey] !== "")
      .map((r) => ({
        name: r.label || r.id || r._k,
        value: typeof r[valueKey] === "number" ? r[valueKey] : Number(r[valueKey]) || 0,
        // Preserve string band labels for tooltip/legend (non-HQ banding).
        display: r[valueKey],
      }))
      .filter((r) => typeof r.display === "number" || !Number.isNaN(Number(r.display)))
    : [];

  return (
    <div data-testid={`metric-evidence-${title.replace(/\W+/g, "-").toLowerCase()}`}>
      <div className="label-xs mb-2">{title}</div>
      {chartRows.length > 0 ? (
        <div className="mb-3">
          <RankedBar
            framed={false}
            testid={`metric-evidence-chart-${title.replace(/\W+/g, "-").toLowerCase()}`}
            ariaLabel={`${title} ranked`}
            rows={chartRows.map((r) => ({
              name: r.name,
              // Use display when numeric; otherwise 0 so we never invent a raw value.
              value: typeof r.display === "number" ? r.display : (Number(r.display) || 0),
            }))}
            nameKey="name"
            valueKey="value"
          />
        </div>
      ) : null}
      {list.length ? (
        <DataTable
          rowKey="_k"
          rows={list}
          columns={keys.map((k) => ({ key: k, label: k }))}
        />
      ) : (
        <p className="text-xs text-[var(--text-3)]">None in this graph.</p>
      )}
    </div>
  );
}

export function MetricReviewDecision({ enabled, metricId, lead, family }) {
  const [decision, setDecision] = useState("requires_review");
  const [reason, setReason] = useState("");
  const [overrideReason, setOverrideReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  if (!enabled) return null;
  const submit = async () => {
    setBusy(true);
    setMsg("");
    try {
      const payload = {
        decision,
        reason,
        override_reason: decision === "override" ? overrideReason : null,
        case_id: family === "NW" ? null : (lead?.id || null),
        network_id: family === "NW" ? (lead?.id || null) : null,
        district: lead?.district || null,
      };
      const { data } = await api.post(`/metrics/${encodeURIComponent(metricId)}/review`, payload);
      setMsg(`Recorded ${data.decision} by ${data.reviewer} at ${data.ts}. Work case ${data.work_case_id || "—"}. Not an automatic allegation.`);
    } catch (e) {
      setMsg(formatApiError(e.response?.data?.detail || e.message));
    } finally {
      setBusy(false);
    }
  };
  return (
    <MetricSection
      title="Human review decision"
      subtitle="Officers capture decision, reason, timestamp, and override. No automatic allegation, penalty, or refusal."
      testid="metric-review-decision"
    >
      <p className="text-sm text-[var(--text-2)] mb-3" data-testid="metric-review-selected-lead">
        Selected lead: {lead?.id || "choose a queue row"} · language: {lead?.language || "analytical lead"}
      </p>
      <div className="grid md:grid-cols-2 gap-3 mb-3">
        <label className="text-sm">
          <span className="label-xs block mb-1">Decision</span>
          <select className="w-full" value={decision} onChange={(e) => setDecision(e.target.value)} data-testid="metric-review-decision-select">
            <option value="requires_review">Requires review</option>
            <option value="cleared">Cleared (false-positive indicator)</option>
            <option value="confirmed">Confirmed (official case state)</option>
            <option value="override">Override (reason required)</option>
          </select>
        </label>
        <label className="text-sm">
          <span className="label-xs block mb-1">Reason</span>
          <input className="w-full" value={reason} onChange={(e) => setReason(e.target.value)} data-testid="metric-review-reason" />
        </label>
        {decision === "override" ? (
          <label className="text-sm md:col-span-2">
            <span className="label-xs block mb-1">Override reason</span>
            <input className="w-full" value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} />
          </label>
        ) : null}
      </div>
      <button type="button" className="btn-primary text-xs px-3 py-1.5" onClick={submit} disabled={busy || !lead?.id || !reason} data-testid="metric-review-submit">
        {busy ? "Recording…" : "Record human decision"}
      </button>
      {msg && <div className="text-xs mt-2 text-[var(--text-3)]">{msg}</div>}
    </MetricSection>
  );
}
