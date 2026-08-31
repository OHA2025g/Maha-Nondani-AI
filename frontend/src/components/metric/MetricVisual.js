import React from "react";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import Funnel from "@/components/viz/Funnel";
import Waterfall from "@/components/viz/Waterfall";
import Treemap from "@/components/viz/Treemap";
import SparkCell from "@/components/viz/SparkCell";
import TrendChart from "@/components/viz/TrendChart";
import CatBar from "@/components/viz/CatBar";
import StackedBar from "@/components/viz/StackedBar";
import { foldToOther } from "@/lib/vizColor";
import { CHART } from "../kit";

const SERIES_CAP = 6;

/** Typed chart wrappers — visual_type from the registry maps here, not a mega renderer. */
export function MetricChart({ type = "area", rows, xKey = "period", yKey = "value", targetKey = "target", height = 260, label }) {
  const raw = rows || [];
  const data = raw.map((r) => {
    const low = r.band_low != null ? Number(r.band_low) : null;
    const high = r.band_high != null ? Number(r.band_high) : null;
    if (low == null || high == null || !Number.isFinite(low) || !Number.isFinite(high)) return r;
    return { ...r, band_base: low, band_span: Math.max(0, high - low) };
  });
  const layered = data.some((r) => r.cumulative != null || r.forecast != null || r.prior != null || r.band_span != null || r.p50 != null || r.p90 != null || r.inflow != null);

  if (type === "bar" || type === "histogram") {
    return (
      <CatBar
        framed={false}
        rows={data}
        nameKey={xKey}
        valueKey={yKey}
        height={height}
        ariaLabel={label || `${type} chart`}
        testid="metric-chart-bar"
      />
    );
  }

  const series = [];
  if (data.some((r) => r.band_span != null)) {
    series.push({
      key: "band_base",
      type: "area",
      name: "Band base",
      fill: "transparent",
      stroke: "none",
      fillOpacity: 0,
      stackId: "forecast-band",
      hideLegend: true,
    });
    series.push({
      key: "band_span",
      type: "area",
      name: "Forecast band",
      fill: "var(--viz-cat-1)",
      fillOpacity: 0.14,
      stroke: "none",
      stackId: "forecast-band",
    });
  }
  series.push({ key: yKey, type: type === "area" && !layered ? "area" : "line", name: "Actual", stroke: "var(--viz-cat-1)" });
  if (data.some((r) => r[targetKey] != null)) {
    series.push({
      key: targetKey,
      type: type === "area" && !layered ? "area" : "line",
      name: "Target",
      stroke: CHART.gold || "var(--viz-cat-5)",
      dashed: true,
      fill: "none",
    });
  }
  if (data.some((r) => r.forecast != null)) series.push({ key: "forecast", type: "line", name: "Forecast", stroke: "var(--viz-cat-2)", dashed: true });
  if (data.some((r) => r.prior != null)) series.push({ key: "prior", type: "line", name: "Prior year", stroke: "var(--viz-cat-3)", dashed: true });
  if (data.some((r) => r.cumulative != null)) series.push({ key: "cumulative", type: "line", name: "Cumulative", stroke: "var(--viz-cat-6)" });
  if (data.some((r) => r.p50 != null)) series.push({ key: "p50", type: "line", name: "P50", stroke: "var(--viz-cat-3)" });
  if (data.some((r) => r.p90 != null)) series.push({ key: "p90", type: "line", name: "P90", stroke: "var(--viz-cat-2)", dashed: true });
  if (data.some((r) => r.inflow != null)) series.push({ key: "inflow", type: "line", name: "Inflow", stroke: "var(--viz-cat-3)" });
  if (data.some((r) => r.outflow != null)) series.push({ key: "outflow", type: "line", name: "Outflow", stroke: CHART.gold || "var(--viz-cat-5)" });

  return (
    <TrendChart
      framed={false}
      rows={data}
      xKey={xKey}
      kind={layered || type === "line" ? "composed" : "area"}
      series={series.slice(0, SERIES_CAP)}
      height={height}
      ariaLabel={label || `${type} chart`}
      testid="metric-chart-trend"
    />
  );
}

export function MetricSparkline({ rows, height = 48, label = "Sparkline" }) {
  const data = rows || [];
  if (!data.length) return null;
  return (
    <SparkCell
      rows={data}
      height={height}
      ariaLabel={label}
      testid="metric-sparkline"
      framed={false}
    />
  );
}

export function MetricWaterfallChart({ rows, height = 260 }) {
  return (
    <Waterfall
      rows={rows}
      height={height}
      ariaLabel="Gross to net waterfall"
      nameKey="step"
      framed={false}
      testid="metric-waterfall"
    />
  );
}

/** Reshape [{driver, impact}] into one StackedBar row (not CatBar). */
export function MetricStackedChart({ rows, height = 220, xKey = "driver", yKey = "impact" }) {
  const source = Array.isArray(rows) ? rows : [];
  const keyed = source.map((r) => ({
    ...r,
    name: r[xKey] || r.driver || r.name,
    value: Number(r[yKey] ?? r.impact ?? r.value) || 0,
  }));
  const folded = foldToOther(keyed, (r) => r.name, 6);
  const stackKeys = folded.map((r) => String(r.name)).filter(Boolean).slice(0, 6);
  const stackRow = { name: "Mix" };
  folded.forEach((r) => {
    const k = String(r.name);
    if (!k) return;
    stackRow[k] = Number(r.value) || 0;
  });
  return (
    <StackedBar
      framed={false}
      rows={stackKeys.length ? [stackRow] : []}
      categoryKey="name"
      stackKeys={stackKeys}
      height={height}
      ariaLabel="Mix stacked chart"
      testid="metric-stacked"
      maxCategories={1}
    />
  );
}

export function MetricTreemapChart({ rows, height = 240, onSelect }) {
  return (
    <Treemap
      rows={rows}
      height={height}
      ariaLabel="Instrument mix treemap"
      framed={false}
      testid="metric-treemap"
      onSelect={onSelect}
    />
  );
}

export function MetricHeatmapGrid({ rows, onSelect, colKey = "article" }) {
  const data = rows || [];
  const cells = data.map((r) => ({
    ...r,
    row: r.district || r.day || r.row,
    col: r[colKey] || r.ageBucket || r.riskReason || r.severity || r.slot || r.code || r.article,
    value: Number(r.value) || 0,
  }));
  return (
    <MatrixHeatmap
      cells={cells}
      rowKey="row"
      colKey="col"
      valueKey="value"
      onSelect={(cell) => onSelect && onSelect(cell)}
      testid="metric-heatmap-grid"
      ariaLabel="District heatmap"
      maxRows={12}
    />
  );
}

export function MetricFunnelBars({ stages }) {
  return (
    <Funnel
      stages={stages}
      testid="metric-funnel"
      ariaLabel="Registration funnel"
    />
  );
}

export function visualToChartType(visualType) {
  switch (visualType) {
    case "line":
      return "line";
    case "bar":
    case "histogram":
      return "bar";
    case "pareto":
      return "pareto";
    case "ranked_bar":
      return "ranked_bar";
    case "funnel":
      return "funnel";
    case "bullet":
      return "bullet";
    case "donut":
      return "donut";
    case "range_bar":
    case "boxplot":
      return "range_bar";
    case "matrix_heatmap":
    case "heatmap":
      return "matrix_heatmap";
    case "node_link":
    case "network":
      return "node_link";
    case "timeline":
      return "timeline";
    case "diverging_bar":
      return "diverging_bar";
    case "waterfall":
      return "waterfall";
    case "treemap":
      return "treemap";
    case "stacked":
      return "stacked";
    case "scatter":
      return "scatter";
    case "area":
    case "sparkline":
      return "area";
    default:
      return null;
  }
}

/** Only types registered in backend/semantic/visuals.py VISUAL_TYPES. */
export const REGISTERED_VISUAL_TYPES = new Set([
  "kpi", "area", "line", "bar", "choropleth", "table", "network", "funnel", "pareto",
  "scatter", "histogram", "waterfall", "stacked", "heatmap", "sparkline", "treemap",
  "boxplot", "ranked_bar", "bullet", "donut", "range_bar", "matrix_heatmap",
  "node_link", "timeline", "diverging_bar", "sankey",
]);

export function isRegisteredVisualType(visualType) {
  return Boolean(visualType) && REGISTERED_VISUAL_TYPES.has(visualType);
}
