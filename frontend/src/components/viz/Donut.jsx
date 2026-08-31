import React from "react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { tooltipStyle } from "@/components/kit";

/** Part-to-whole donut · ≤6 slices · folds to Other. */
export default function Donut({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Donut chart",
  nameKey = "name",
  valueKey = "value",
  title,
  subtitle,
  testid = "donut",
  table,
  framed = true,
  maxCategories = 6,
  innerRadius = 55,
  outerRadius = 100,
  percentLabels = false,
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
        <PieChart>
          <Pie
            data={list}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            innerRadius={innerRadius}
            outerRadius={outerRadius}
            paddingAngle={2}
            label={percentLabels ? ({ percent }) => `${Math.round((Number(percent) || 0) * 100)}%` : false}
            labelLine={Boolean(percentLabels)}
            isAnimationActive={false}
            onClick={(d) => onSelect && onSelect(d?.payload || d)}
          >
            {list.map((r) => (
              <Cell key={r.name} fill={seriesColor(r.name)} stroke="var(--surface)" strokeWidth={2} />
            ))}
          </Pie>
          <Tooltip {...tooltipStyle} />
          {list.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} />}
        </PieChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
