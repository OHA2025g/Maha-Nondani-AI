import React from "react";
import MaharashtraMap from "../MaharashtraMap";
import { DataTable } from "../kit";
import { MetricSection } from "./MetricStates";
import {
  MetricChart, MetricHeatmapGrid, MetricStackedChart,
  MetricTreemapChart, visualToChartType,
} from "./MetricVisual";
import RankedBar from "@/components/viz/RankedBar";
import Donut from "@/components/viz/Donut";
import Waterfall from "@/components/viz/Waterfall";
import Histogram from "@/components/viz/Histogram";
import Funnel from "@/components/viz/Funnel";

export function MetricTrend({ enabled, series, loading, error, onRetry, chartType = "area", stale }) {
  const rows = series?.series || [];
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
    >
      <MetricChart type={visualToChartType(chartType)} rows={rows} yKey="value" targetKey="target" label="Metric trend" />
    </MetricSection>
  );
}

export function MetricBreakdown({ enabled, data, onRow, loading, error, onRetry }) {
  const rows = data?.rows || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Breakdown"
      subtitle={`Next: ${data?.next_level || "—"}`}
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
        ]}
      />
    </MetricSection>
  );
}

export function MetricGeography({ enabled, data, onSelect, loading, error, onRetry }) {
  const points = data?.points || [];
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
      <MaharashtraMap
        variant="choropleth"
        points={points}
        valueKey="value"
        labelKey="name"
        onSelect={onSelect}
      />
    </MetricSection>
  );
}

export function MetricDistribution({ enabled, data, loading, error, onRetry }) {
  const buckets = data?.buckets || [];
  const confidence = data?.confidence || [];
  return (
    <MetricSection
      enabled={enabled}
      title="Distribution"
      testid="metric-distribution"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && buckets.length === 0}
    >
      <div className="label-xs mb-2">{data?.kind === "wait_histogram" ? "Wait distribution" : data?.kind === "age_buckets" ? "Age distribution" : "Score distribution"}</div>
      <Histogram
        framed={false}
        testid="metric-distribution-hist"
        ariaLabel="Score distribution"
        rows={buckets}
        nameKey="bucket"
        valueKey="count"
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
  return (
    <RankedBar
      enabled={enabled}
      title="Drivers"
      subtitle={[data?.attribution ? `${data.kind} · ${data.attribution}` : data?.kind, data?.note].filter(Boolean).join(" — ")}
      testid="metric-drivers"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && rows.length === 0}
      ariaLabel="Driver contribution tornado"
      rows={rows}
      nameKey="driver"
      valueKey="impact"
      onSelect={onDriver}
      table={{
        columns: [
          { key: "driver", label: "Driver" },
          { key: "impact", label: "Impact" },
          { key: "attribution", label: "Kind" },
        ],
        rows: rows.map((r, i) => ({ ...r, id: r.driver || i })),
        rowKey: "id",
        onRow: onDriver,
      }}
    />
  );
}

export function MetricComparison({ enabled, data, loading, error, onRetry }) {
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
  return (
    <MetricSection
      enabled={enabled}
      title="Comparison"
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
    </MetricSection>
  );
}

export function MetricWaterfall({ enabled, data, loading, error, onRetry, onStep }) {
  const rows = data?.waterfall || [];
  return (
    <Waterfall
      enabled={enabled}
      title={data?.waterfall_title || "Gross to net"}
      subtitle={data?.waterfall_title ? "Observed components — descriptive" : "Catalog splits — descriptive"}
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

export function MetricMix({ enabled, data, loading, error, onRetry, onSelect }) {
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
            <MetricTreemapChart rows={mix} />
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
                onSelect={onSelect}
                table={{
                  columns: [
                    { key: "driver", label: "Class" },
                    { key: "impact", label: "Count" },
                  ],
                  rows: property.map((r, i) => ({ ...r, id: r.driver || i })),
                  rowKey: "id",
                  onRow: onSelect,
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
      <MetricHeatmapGrid rows={rows} onSelect={onSelect} />
    </MetricSection>
  );
}

export function MetricFunnel({ enabled, data, loading, error, onRetry }) {
  const stages = data?.funnel || [];
  return (
    <Funnel
      enabled={enabled}
      title={data?.funnel_title || "Registration funnel"}
      subtitle={data?.funnel_title || "Online start → complete → mutation (descriptive)"}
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
