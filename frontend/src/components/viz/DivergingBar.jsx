import React from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { divergingColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/** Diverging bar — zero baseline, diverging scale. */
export default function DivergingBar({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Diverging bar chart",
  nameKey = "name",
  valueKey = "value",
  mid = 0,
  title,
  subtitle,
  testid = "diverging-bar",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  const list = foldSeries(source, nameKey, valueKey, maxCategories).map((r, i) => ({
    ...r,
    name: rowName(r, nameKey, i),
    value: rowValue(r, valueKey),
  }));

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
        <BarChart data={list} layout="vertical" margin={{ left: 8, right: 16, top: 8 }}>
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis type="number" stroke={CHART.axis} fontSize={11} tickLine={false} />
          <YAxis type="category" dataKey="name" stroke={CHART.axis} fontSize={10} tickLine={false} width={88} />
          <Tooltip {...tooltipStyle} />
          <ReferenceLine x={mid} stroke="var(--text-3)" />
          <Bar dataKey="value" isAnimationActive={false} onClick={(d) => onSelect && onSelect(d)}>
            {list.map((r) => (
              <Cell key={r.name} fill={divergingColor(r.value, mid)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
