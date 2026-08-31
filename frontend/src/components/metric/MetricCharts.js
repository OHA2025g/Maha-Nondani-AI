import React, { useState } from "react";
import MaharashtraMap from "../MaharashtraMap";
import { DataTable } from "../kit";
import { MetricSection } from "./MetricStates";
import {
  MetricChart, MetricHeatmapGrid, MetricStackedChart,
  MetricTreemapChart, visualToChartType,
} from "./MetricVisual";
import Donut from "@/components/viz/Donut";
import Waterfall from "@/components/viz/Waterfall";
import Histogram from "@/components/viz/Histogram";
import Funnel from "@/components/viz/Funnel";
import DivergingBar from "@/components/viz/DivergingBar";
import Pareto from "@/components/viz/Pareto";
import ChartFrame from "@/components/viz/ChartFrame";
import SparkCell from "@/components/viz/SparkCell";
import TrendChart from "@/components/viz/TrendChart";
import ScatterPlot from "@/components/viz/ScatterPlot";
import { emptyStateLabel, observedSeries, omitEmptyBuckets } from "../../lib/metricGuardrails";
import { histogramBucketPatch } from "../../lib/metricQuery";
import { metricMapScale } from "../../lib/vizColor";
import useFetch from "../../lib/useFetch";
import { relatedMetricHref } from "../../lib/metricLinks";
import { Link } from "react-router-dom";

function grainCaption(scope) {
  if (scope?.sro) return `Office ${scope.sro}`;
  if (scope?.district) return scope.district;
  if (scope?.division) return `${scope.division} Division`;
  return "Maharashtra";
}

export function MetricTrend({ enabled, series, loading, error, onRetry, chartType = "area", stale, scope }) {
  const [showPrior, setShowPrior] = useState(true);
  const rows = observedSeries(series?.series || []);
  const hasPrior = rows.some((r) => r.prior != null);
  const chartRows = showPrior
    ? rows
    : rows.map((r) => {
      const { prior, ...rest } = r;
      return rest;
    });
  const resolvedType = visualToChartType(chartType) || visualToChartType("area");
  return (
    <MetricSection
      enabled={enabled}
      title="Trend"
      subtitle={series?.layers ? "Actual, target, prior, cumulative, forecast" : "Scoped series"}
      testid="metric-trend"
      loading={loading}
      error={error}
      onRetry={onRetry}
      stale={stale}
      empty={!loading && !error && rows.length === 0}
      emptyLabel={emptyStateLabel(scope)}
      actions={hasPrior ? (
        <button
          type="button"
          className="btn-ghost text-xs px-3 py-1.5"
          data-testid="metric-trend-prior-toggle"
          aria-pressed={showPrior}
          onClick={() => setShowPrior((v) => !v)}
        >
          {showPrior ? "Hide prior FY" : "Show prior FY"}
        </button>
      ) : null}
    >
      <MetricChart type={resolvedType} rows={chartRows} yKey="value" targetKey="target" label="Metric trend" />
    </MetricSection>
  );
}

export function MetricBreakdown({ enabled, data, onRow, loading, error, onRetry, sparkSeries }) {
  const rows = data?.rows || [];
  const sparkVals = (sparkSeries || []).slice(-12).map((p) => ({
    name: p.period || p.name,
    value: p.value,
  }));
  const next = data?.next_level;
  const lastMile = ["transaction", "case", "comparable", "evidence"].includes(next);
  return (
    <MetricSection
      enabled={enabled}
      title="Breakdown"
      subtitle={`Next: ${next || "—"}${lastMile ? " · click opens evidence ledger" : ""}`}
      testid="metric-breakdown"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <DataTable
        testid="metric-breakdown-table"
        rowKey="name"
        rows={rows}
        onRow={onRow}
        columns={[
          { key: "name", label: "Name" },
          { key: "division", label: "Division" },
          { key: "article", label: "Instrument" },
          { key: "value", label: "Value" },
          { key: "wait_p50", label: "Wait P50" },
          { key: "backlog", label: "Backlog" },
          { key: "utilisation", label: "Util %" },
          { key: "score", label: "Score" },
          { key: "severity", label: "Severity" },
          { key: "entityType", label: "Type" },
          { key: "revenue_cr", label: "₹ Cr" },
          { key: "achievement", label: "Ach %" },
          ...(sparkVals.length ? [{
            key: "spark",
            label: "Trend",
            render: () => (
              <SparkCell
                framed={false}
                height={28}
                rows={sparkVals}
                testid="metric-breakdown-spark"
                ariaLabel="Last-12 period spark"
              />
            ),
          }] : []),
        ]}
      />
    </MetricSection>
  );
}

export function MetricGeography({ enabled, data, onSelect, loading, error, onRetry, rec, scope, certifyNote, sparkSeries }) {
  const points = data?.points || [];
  const values = points.map((p) => p.value);
  const sparkVals = (sparkSeries || []).slice(-12).map((p) => ({
    name: p.period || p.name,
    value: p.value,
  }));
  return (
    <MetricSection
      enabled={enabled}
      title="Geography"
      subtitle="District values in current scope"
      testid="metric-geography"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && points.length === 0}
    >
      <ChartFrame
        framed={false}
        testid="metric-geography-frame"
        ariaLabel="District geography"
        empty={!points.length}
        table={{
          columns: [
            { key: "name", label: "District" },
            { key: "value", label: "Value" },
            { key: "division", label: "Division" },
            ...(sparkVals.length ? [{
              key: "spark",
              label: "Trend",
              render: () => (
                <SparkCell
                  framed={false}
                  height={28}
                  rows={sparkVals}
                  testid="metric-geo-spark"
                  ariaLabel="Last-12 period spark"
                />
              ),
            }] : []),
          ],
          rows: points.map((p, i) => ({ ...p, id: p.name || i })),
          rowKey: "id",
        }}
      >
        <MaharashtraMap
          variant="choropleth"
          points={points}
          valueKey="value"
          labelKey="name"
          onSelect={onSelect}
          clipToPoints={points.length > 0}
          unit={data?.unit || rec?.unit || ""}
          scale={metricMapScale(data?.scale, values)}
          metricId={rec?.id || data?.metric_id}
          grain={grainCaption(scope)}
          certifyNote={certifyNote}
        />
      </ChartFrame>
    </MetricSection>
  );
}

export function MetricDistribution({ enabled, data, loading, error, onRetry, scope, family, onBucket }) {
  const buckets = omitEmptyBuckets(data?.buckets || []);
  const confidence = data?.confidence || [];
  const histClickable = Boolean(onBucket && (
    data?.kind === "age_buckets"
    || ((data?.kind === "histogram" || data?.kind === "score") && (family === "RSK" || family === "NW"))
  ));
  const onHist = histClickable ? (d) => {
    const row = d?.payload || d;
    const patch = histogramBucketPatch(data?.kind, row.bucket || row.name, family);
    if (patch) onBucket(patch.key, patch.value);
  } : undefined;
  return (
    <MetricSection
      enabled={enabled}
      title="Distribution"
      testid="metric-distribution"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && buckets.length === 0}
      emptyLabel={emptyStateLabel(scope)}
    >
      <div className="label-xs mb-2">{data?.kind === "wait_histogram" ? "Wait distribution" : data?.kind === "age_buckets" ? "Age distribution" : "Score distribution"}</div>
      <Histogram
        framed={false}
        testid="metric-distribution-hist"
        ariaLabel="Score distribution"
        rows={buckets}
        nameKey="bucket"
        valueKey="count"
        maxCategories={Math.max(12, buckets.length || 0)}
        onSelect={onHist}
        table={{
          columns: [{ key: "bucket", label: "Bucket" }, { key: "count", label: "Count" }],
          rows: buckets.map((r) => ({ ...r, id: r.bucket })),
          rowKey: "id",
        }}
      />
      {confidence.length ? (
        <div className="mt-4">
          <div className="label-xs mb-2">Confidence distribution</div>
          <Histogram
            framed={false}
            testid="metric-confidence-hist"
            ariaLabel="Confidence distribution"
            rows={confidence}
            nameKey="bucket"
            valueKey="count"
            table={{
              columns: [{ key: "bucket", label: "Bucket" }, { key: "count", label: "Count" }],
              rows: confidence.map((r) => ({ ...r, id: r.bucket })),
              rowKey: "id",
            }}
          />
        </div>
      ) : null}
    </MetricSection>
  );
}

export function MetricDrivers({ enabled, data, loading, error, onRetry, onDriver }) {
  const rows = data?.drivers || [];
  const reasonPareto = data?.kind === "risk";
  const shared = {
    enabled,
    title: reasonPareto ? "Primary reason Pareto" : "Drivers",
    subtitle: [
      data?.attribution ? `${data.kind} · ${data.attribution}` : data?.kind,
      data?.note,
      reasonPareto ? "80% cumulative reference — case mart primary_reason" : "Tornado — diverging contribution",
    ].filter(Boolean).join(" — "),
    testid: "metric-drivers",
    loading,
    error,
    onRetry,
    empty: !loading && !error && rows.length === 0,
    rows,
    nameKey: "driver",
    valueKey: "impact",
    onSelect: onDriver,
    table: {
      columns: [
        { key: "driver", label: "Driver" },
        { key: "impact", label: "Impact" },
        { key: "attribution", label: "Kind" },
      ],
      rows: rows.map((r, i) => ({ ...r, id: r.driver || i })),
      rowKey: "id",
      onRow: onDriver,
    },
  };
  if (reasonPareto) {
    return (
      <Pareto
        {...shared}
        ariaLabel="Primary reason Pareto"
        referencePct={80}
      />
    );
  }
  return (
    <DivergingBar
      {...shared}
      ariaLabel="Driver contribution tornado"
    />
  );
}

export function MetricComparison({ enabled, data, loading, error, onRetry, onPeer, peerOptions }) {
  const empty = !data || (data.current?.value == null && data.compare?.value == null && data.delta == null);
  const cards = [
    { label: `Current (${data?.current?.fy || "—"})`, value: data?.current?.value },
    { label: `Prior (${data?.prior_period?.fy || data?.compare?.fy || "—"})`, value: data?.compare?.value ?? data?.prior_period?.value },
    { label: "Delta / YoY", value: `${data?.delta ?? "—"} · ${data?.yoy ?? "—"}%` },
    { label: "Vs target", value: data?.vs_target?.delta },
    { label: "Vs forecast", value: data?.vs_forecast?.delta },
    { label: "Vs Maharashtra", value: data?.vs_state?.delta },
    { label: data?.peer?.name ? `Peer ${data.peer.name}` : "Peer", value: data?.peer?.value },
  ];
  const peers = (peerOptions || []).slice(0, 8);
  const league = (data?.league || []).filter((r) => r?.name && (r.achievement != null || r.growth_yoy != null));
  return (
    <MetricSection
      enabled={enabled}
      title="Comparison"
      subtitle="Peer-district via compare_to — Achievement × YoY scatter uses movers fields (no new KPI IDs)"
      testid="metric-comparison"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && empty}
    >
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
        {cards.map((c) => (
          <div key={c.label} className="panel p-3">{c.label}: <strong>{c.value ?? "—"}</strong></div>
        ))}
      </div>
      {league.length > 0 && (
        <div className="mt-4" data-testid="metric-compare-league">
          <ScatterPlot
            framed={false}
            testid="metric-compare-scatter"
            ariaLabel="Achievement versus YoY growth by district"
            rows={league}
            xKey="achievement"
            yKey="growth_yoy"
            nameKey="name"
            xName="Achievement %"
            yName="YoY %"
            onSelect={(r) => { if (r?.name && onPeer) onPeer(r.name); }}
            table={{
              columns: [
                { key: "name", label: "District" },
                { key: "achievement", label: "Ach %" },
                { key: "growth_yoy", label: "YoY %" },
              ],
              rows: league.map((r) => ({ ...r, id: r.name })),
              rowKey: "id",
              onRow: (r) => { if (r?.name && onPeer) onPeer(r.name); },
            }}
          />
        </div>
      )}
      {onPeer && peers.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2" data-testid="metric-compare-peers">
          <span className="label-xs self-center">Peer district</span>
          {peers.map((p) => (
            <button
              key={p}
              type="button"
              className="btn-ghost text-[11px] px-2 py-1"
              data-testid={`metric-peer-${p}`}
              onClick={() => onPeer(p)}
            >
              {p}
            </button>
          ))}
        </div>
      )}
    </MetricSection>
  );
}

/** Linked dual chart: REV-06 trend beside REG-01 (or reverse) on the same filters. */
export function MetricLinkedPair({ enabled, metricId, scopeQs, scope }) {
  const pairId = metricId === "REV-06" ? "REG-01" : metricId === "REG-01" ? "REV-06" : null;
  const show = Boolean(enabled && pairId);
  const { data, loading, error, refetch } = useFetch(
    show ? `/metrics/${encodeURIComponent(pairId)}/series?${scopeQs}` : null,
  );
  const rows = observedSeries(data?.series || []);
  if (!show) return null;
  return (
    <MetricSection
      enabled
      title={`Linked ${pairId}`}
      subtitle={`correlates_with · same filters as ${metricId}`}
      testid="metric-linked-pair"
      loading={loading}
      error={error}
      onRetry={refetch}
      empty={!loading && !error && rows.length === 0}
      actions={(
        <Link
          className="btn-ghost text-xs px-3 py-1.5"
          to={relatedMetricHref(pairId, scope || {})}
          data-testid="metric-linked-open"
        >
          Open {pairId}
        </Link>
      )}
    >
      <TrendChart
        framed={false}
        testid="metric-linked-trend"
        ariaLabel={`${pairId} trend sharing filters`}
        rows={rows}
        series={[{ key: "value", name: pairId }]}
      />
    </MetricSection>
  );
}

export function MetricWaterfall({ enabled, data, loading, error, onRetry, onStep }) {
  const rows = data?.waterfall || [];
  return (
    <Waterfall
      enabled={enabled}
      title={data?.waterfall_title || "Gross to net"}
      subtitle={data?.waterfall_title || "Drivers API steps — Gross stamp duty → Refund-adjusted net"}
      testid="metric-waterfall"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Gross to net waterfall"
      rows={rows}
      nameKey="step"
      valueKey="value"
      onSelect={onStep}
      table={{
        columns: [
          { key: "step", label: "Step" },
          { key: "id", label: "KPI" },
          { key: "value", label: "₹ Cr" },
          { key: "kind", label: "Kind" },
        ],
        rows: rows.map((r, i) => ({ ...r, id: r.id || r.step || i })),
        rowKey: "id",
        onRow: onStep,
      }}
    />
  );
}

export function MetricMix({ enabled, data, loading, error, onRetry, onInstrument, onProperty }) {
  const mix = data?.drivers || [];
  const urban = data?.urban_rural || [];
  const property = data?.property_mix || [];
  const empty = !mix.length && !urban.length && !property.length;
  return (
    <MetricSection
      enabled={enabled}
      title="Mix"
      subtitle="Instrument · urban/rural · property-use (facts only)"
      testid="metric-mix"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && empty}
    >
      <div className="grid lg:grid-cols-2 gap-4">
        {mix.length > 0 && (
          <div>
            <div className="label-xs mb-2">Instrument (descriptive)</div>
            <MetricTreemapChart rows={mix} onSelect={onInstrument} />
            <MetricStackedChart rows={mix} />
          </div>
        )}
        <div>
          {urban.length > 0 && (
            <>
              <div className="label-xs mb-2">Urban / rural</div>
              <MetricStackedChart rows={urban} height={180} />
            </>
          )}
          {property.length > 0 ? (
            <>
              <div className="label-xs mb-2 mt-3">Property use (observed facts)</div>
              <Donut
                framed={false}
                testid="metric-property-mix"
                ariaLabel="Property use mix"
                rows={property}
                nameKey="driver"
                valueKey="impact"
                percentLabels
                onSelect={onProperty}
                table={{
                  columns: [
                    { key: "driver", label: "Class" },
                    { key: "impact", label: "Count" },
                  ],
                  rows: property.map((r, i) => ({ ...r, id: r.driver || i })),
                  rowKey: "id",
                  onRow: onProperty,
                }}
              />
            </>
          ) : (
            <p className="text-xs text-[var(--text-3)] mt-2">Property-use mix is shown only when registration_facts are present.</p>
          )}
        </div>
      </div>
    </MetricSection>
  );
}

export function MetricHeatmap({ enabled, data, loading, error, onRetry, onSelect }) {
  const rows = data?.heatmap || [];
  return (
    <MetricSection
      enabled={enabled}
      title={data?.heatmap_title || "District × instrument"}
      subtitle={data?.heatmap_title || "Descriptive ARTICLE_SHARE applied to district revenue"}
      testid="metric-heatmap"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
    >
      <MetricHeatmapGrid rows={rows} onSelect={onSelect} colKey={data?.heatmap_col || "article"} />
    </MetricSection>
  );
}

export function MetricFunnel({ enabled, data, loading, error, onRetry }) {
  const stages = (data?.funnel || []).filter(
    (r) => !/screened|1[\s,]*250[\s,]*000|1250000/i.test(String(r?.stage || r?.name || "")),
  );
  const refundStages = data?.funnel_stages;
  const subtitle = refundStages?.length
    ? `refund_cases.stage · ${refundStages.join(" → ")}`
    : (data?.funnel_title || "Consecutive stage counts only — no screened volume");
  return (
    <Funnel
      enabled={enabled}
      title={data?.funnel_title || "Registration funnel"}
      subtitle={subtitle}
      testid="metric-funnel-panel"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && stages.length === 0}
      ariaLabel="Registration funnel"
      stages={stages}
      table={{
        columns: [
          { key: "stage", label: "Stage" },
          { key: "count", label: "Count" },
        ],
        rows: stages.map((r, i) => ({ ...r, id: r.stage || i })),
        rowKey: "id",
      }}
    />
  );
}

export function MetricDecomposition({ enabled, data, loading, error, onRetry }) {
  const rows = data?.decomposition || [];
  return (
    <Waterfall
      enabled={enabled}
      title="Change decomposition"
      subtitle="Descriptive contribution — not causation"
      testid="metric-decomposition"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Change decomposition waterfall"
      rows={rows.map((r) => ({
        step: r.label || r.factor,
        value: r.impact,
        kind: Number(r.impact) < 0 ? "sub" : "add",
        ...r,
      }))}
      nameKey="step"
      valueKey="value"
      table={{
        columns: [
          { key: "label", label: "Factor" },
          { key: "impact", label: "Impact" },
          { key: "attribution", label: "Kind" },
          { key: "related", label: "KPI" },
        ],
        rows: rows.map((r, i) => ({ ...r, id: r.factor || r.label || i })),
        rowKey: "id",
      }}
    />
  );
}
