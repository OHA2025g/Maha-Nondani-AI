import React from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, orderedStages, rowName, rowValue } from "./utils";
import { CHART, tooltipStyle } from "@/components/kit";

/**
 * Waterfall — generalises MetricWaterfallChart.
 * rows: [{ step|name, value, kind?: "add"|"sub"|"total" }]
 * Preserves API step order (orderedStages); does not re-sort by magnitude.
 */
export default function Waterfall({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Waterfall chart",
  nameKey = "step",
  valueKey = "value",
  title,
  subtitle,
  testid = "waterfall",
  table,
  framed = true,
  maxCategories = 12,
  ...frameProps
}) {
  const source = asRows(rows);
  const folded = orderedStages(source, nameKey, valueKey, maxCategories);

  const data = folded.map((r) => {
    const kind = r.kind || (r.value < 0 ? "sub" : "add");
    return {
      ...r,
      name: rowName(r, nameKey, 0) || r.name,
      kind,
      plot: kind === "sub" ? -Math.abs(Number(r.value) || 0) : Number(r.value) || 0,
    };
  });

  const fill = (r) => {
    if (r.kind === "sub") return "var(--viz-div-neg)";
    if (r.kind === "total") return "var(--viz-cat-4)";
    return "var(--viz-cat-1)";
  };

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table || defaultTable(data, "name", "value")}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={data} margin={{ left: 4, right: 10, top: 8 }}>
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis dataKey="name" stroke={CHART.axis} fontSize={10} tickLine={false} interval={0} angle={-20} textAnchor="end" height={60} />
          <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={56} />
          <Tooltip {...tooltipStyle} />
          <Bar dataKey="plot" name="Value" isAnimationActive={false} onClick={(d) => onSelect && onSelect(d)}>
            {data.map((r, i) => (
              <Cell key={i} fill={fill(r)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
