import React from "react";
import {
  ResponsiveContainer, LineChart, Line, AreaChart, Area, ComposedChart,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/**
 * Line / area / composed trend on a continuous or period axis.
 * series: [{ key, type: "line"|"area", name, dashed, fill, stroke }]
 */
export default function TrendChart({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Trend chart",
  xKey = "period",
  kind = "line",
  series,
  valueKey = "value",
  referenceY,
  title,
  subtitle,
  testid = "trend-chart",
  table,
  framed = true,
  legend,
  ...frameProps
}) {
  const data = asRows(rows);
  const marks = Array.isArray(series) && series.length
    ? series.slice(0, 6)
    : [{ key: valueKey, type: kind === "area" ? "area" : "line", name: valueKey }];
  const showLegend = legend != null ? legend : marks.filter((m) => !m.hideLegend).length >= 2;
  const Chart = kind === "composed" || marks.some((m) => m.type && m.type !== marks[0].type)
    ? ComposedChart
    : (kind === "area" || marks.every((m) => m.type === "area") ? AreaChart : LineChart);

  const body = marks.map((m) => {
    const stroke = m.stroke || seriesColor(m.key);
    if (m.type === "area") {
      return (
        <Area
          key={m.key}
          type="monotone"
          dataKey={m.key}
          name={m.name || m.key}
          stroke={m.stroke === "none" ? "none" : stroke}
          fill={m.fill || stroke}
          fillOpacity={m.fillOpacity != null ? m.fillOpacity : 0.25}
          strokeWidth={m.strokeWidth || 2}
          strokeDasharray={m.dashed ? "5 4" : undefined}
          stackId={m.stackId}
          legendType={m.hideLegend ? "none" : undefined}
          dot={false}
          isAnimationActive={false}
        />
      );
    }
    return (
      <Line
        key={m.key}
        type="monotone"
        dataKey={m.key}
        name={m.name || m.key}
        stroke={stroke}
        strokeWidth={m.strokeWidth || 2}
        strokeDasharray={m.dashed ? "6 3" : undefined}
        legendType={m.hideLegend ? "none" : undefined}
        dot={false}
        isAnimationActive={false}
      />
    );
  });

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!data.length}
      table={table || defaultTable(data, xKey, marks[0].key)}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <Chart
          data={data}
          margin={{ left: 4, right: 10, top: 8 }}
          onClick={(s) => onSelect && s?.activeLabel && onSelect(s.activeLabel, s.activePayload?.[0]?.payload)}
        >
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis dataKey={xKey} stroke={CHART.axis} fontSize={11} tickLine={false} />
          <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={48} />
          <Tooltip {...tooltipStyle} />
          {showLegend && <Legend wrapperStyle={{ fontSize: 12 }} />}
          {referenceY != null && <ReferenceLine y={referenceY} stroke="var(--text-3)" />}
          {body}
        </Chart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
