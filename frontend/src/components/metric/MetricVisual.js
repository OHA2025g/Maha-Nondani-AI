import React from "react";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import Funnel from "@/components/viz/Funnel";
import Waterfall from "@/components/viz/Waterfall";
import Treemap from "@/components/viz/Treemap";
import SparkCell from "@/components/viz/SparkCell";
import TrendChart from "@/components/viz/TrendChart";
import CatBar from "@/components/viz/CatBar";
import { CHART } from "../kit";

/** Typed chart wrappers — visual_type from the registry maps here, not a mega renderer. */
export function MetricChart({ type = "area", rows, xKey = "period", yKey = "value", targetKey = "target", height = 260, label }) {
  const data = rows || [];
  const layered = data.some((r) => r.cumulative != null || r.forecast != null || r.prior != null || r.band_low != null || r.p50 != null || r.p90 != null || r.inflow != null);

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
  if (data.some((r) => r.band_low != null)) {
    series.push({ key: "band_high", type: "area", name: "Band", fill: CHART.primary, fillOpacity: 0.08, stroke: "none" });
  }
  series.push({ key: yKey, type: type === "area" && !layered ? "area" : "line", name: "Actual", stroke: CHART.primary });
  if (data.some((r) => r[targetKey] != null)) {
    series.push({
      key: targetKey,
      type: type === "area" && !layered ? "area" : "line",
      name: "Target",
      stroke: CHART.gold,
      dashed: true,
      fill: "none",
    });
  }
  if (data.some((r) => r.prior != null)) series.push({ key: "prior", type: "line", name: "Prior year", stroke: "var(--viz-cat-3)", dashed: true });
  if (data.some((r) => r.cumulative != null)) series.push({ key: "cumulative", type: "line", name: "Cumulative", stroke: "var(--viz-cat-6)" });
  if (data.some((r) => r.forecast != null)) series.push({ key: "forecast", type: "line", name: "Forecast", stroke: "var(--viz-cat-2)", dashed: true });
  if (data.some((r) => r.p50 != null)) series.push({ key: "p50", type: "line", name: "P50", stroke: "var(--viz-cat-3)" });
  if (data.some((r) => r.p90 != null)) series.push({ key: "p90", type: "line", name: "P90", stroke: "var(--viz-cat-2)", dashed: true });
  if (data.some((r) => r.inflow != null)) series.push({ key: "inflow", type: "line", name: "Inflow", stroke: "var(--viz-cat-3)" });
  if (data.some((r) => r.outflow != null)) series.push({ key: "outflow", type: "line", name: "Outflow", stroke: CHART.gold });

  return (
    <TrendChart
      framed={false}
      rows={data}
      xKey={xKey}
      kind={layered || type === "line" ? "composed" : "area"}
      series={series}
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

export function MetricStackedChart({ rows, height = 220, xKey = "driver", yKey = "impact" }) {
  return (
    <CatBar
      framed={false}
      rows={rows}
      nameKey={xKey}
      valueKey={yKey}
      height={height}
      ariaLabel="Mix stacked chart"
      testid="metric-stacked"
    />
  );
}

export function MetricTreemapChart({ rows, height = 240 }) {
  return (
    <Treemap
      rows={rows}
      height={height}
      ariaLabel="Instrument mix treemap"
      framed={false}
      testid="metric-treemap"
    />
  );
}

export function MetricHeatmapGrid({ rows, onSelect }) {
  const data = rows || [];
  const cells = data.map((r) => ({
    ...r,
    row: r.district,
    col: r.article,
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
      ariaLabel="District by instrument heatmap"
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
      return "area";
  }
}
