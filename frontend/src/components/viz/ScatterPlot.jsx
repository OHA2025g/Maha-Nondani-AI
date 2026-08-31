import React from "react";
import {
  ResponsiveContainer, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ZAxis, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/** Two-measure scatter. Colour by identity (nameKey), optional highlightKey. */
export default function ScatterPlot({
  rows,
  onSelect,
  height = 280,
  ariaLabel = "Scatter plot",
  xKey,
  yKey,
  zKey,
  nameKey = "name",
  highlightKey,
  xName,
  yName,
  title,
  subtitle,
  testid = "scatter-plot",
  table,
  framed = true,
  ...frameProps
}) {
  const data = asRows(rows);

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!data.length}
      table={table || defaultTable(data, nameKey, yKey)}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <ScatterChart margin={{ left: 8, right: 12, top: 8 }}>
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis type="number" dataKey={xKey} name={xName || xKey} stroke={CHART.axis} fontSize={11} />
          <YAxis type="number" dataKey={yKey} name={yName || yKey} stroke={CHART.axis} fontSize={11} width={56} />
          {zKey && <ZAxis dataKey={zKey} range={[20, 120]} />}
          <Tooltip
            {...tooltipStyle}
            cursor={{ strokeDasharray: "3 3" }}
            formatter={(value, name) => [value, name]}
            labelFormatter={(_, payload) => {
              const p = payload?.[0]?.payload;
              return p?.[nameKey] || p?.id || "";
            }}
          />
          <Scatter
            data={data}
            name={nameKey}
            isAnimationActive={false}
            onClick={(p) => onSelect && p && onSelect(p.payload || p)}
          >
            {data.map((r, i) => (
              <Cell
                key={String(r[nameKey] ?? r.id ?? i)}
                fill={highlightKey && r[highlightKey] ? "var(--viz-cat-2)" : seriesColor(r[nameKey] ?? r.id ?? i)}
                stroke={highlightKey && r[highlightKey] ? "var(--text)" : undefined}
                strokeWidth={highlightKey && r[highlightKey] ? 2 : 0}
              />
            ))}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
