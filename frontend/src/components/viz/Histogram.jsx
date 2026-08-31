import React from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seqColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/** Histogram — ordered buckets (not categorical identity shuffle). */
export default function Histogram({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Histogram",
  nameKey = "bucket",
  valueKey = "count",
  title,
  subtitle,
  testid = "histogram",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  // Preserve order when ≤ max; fold excess into Other
  const list = (source.length > maxCategories
    ? foldSeries(source, nameKey, valueKey, maxCategories)
    : source
  ).map((r, i) => ({
    ...r,
    name: rowName(r, nameKey, i),
    value: rowValue(r, valueKey),
  }));

  const vals = list.map((r) => rowValue(r, valueKey));
  const min = Math.min(0, ...vals);
  const max = Math.max(1, ...vals);

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table || defaultTable(list, "name", "value")}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={list} margin={{ left: 4, right: 10, top: 8 }}>
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis dataKey="name" stroke={CHART.axis} fontSize={10} tickLine={false} interval={0} angle={-25} textAnchor="end" height={56} />
          <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={48} />
          <Tooltip {...tooltipStyle} />
          <Bar
            dataKey="value"
            name="Count"
            cursor={onSelect ? "pointer" : "default"}
            isAnimationActive={false}
            onClick={(d) => onSelect && onSelect(d?.payload || d)}
          >
            {list.map((r, i) => (
              <Cell key={i} fill={seqColor(rowValue(r, valueKey), min, max)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
