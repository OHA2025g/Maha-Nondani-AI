import React from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/**
 * Categorical bar — vertical or horizontal, one or more series.
 * Colour is by entity key (name), never by array index.
 */
export default function CatBar({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Bar chart",
  nameKey = "name",
  valueKey = "value",
  bars,
  layout = "horizontal",
  referenceY,
  referenceX,
  highlightKey,
  title,
  subtitle,
  testid = "cat-bar",
  table,
  framed = true,
  legend = false,
  yAxisWidth,
  ...frameProps
}) {
  const data = asRows(rows);
  const series = Array.isArray(bars) && bars.length
    ? bars.slice(0, 6)
    : [{ key: valueKey, name: valueKey }];
  const isVerticalLayout = layout === "vertical";

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!data.length}
      table={table || defaultTable(data, nameKey, series[0].key)}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <BarChart
          data={data}
          layout={isVerticalLayout ? "vertical" : "horizontal"}
          margin={{ left: isVerticalLayout ? 8 : 4, right: 10, top: 8 }}
          onClick={(s) => onSelect && s?.activeLabel && onSelect(s.activePayload?.[0]?.payload || { [nameKey]: s.activeLabel })}
        >
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          {isVerticalLayout ? (
            <>
              <XAxis type="number" stroke={CHART.axis} fontSize={11} tickLine={false} />
              <YAxis type="category" dataKey={nameKey} stroke={CHART.axis} fontSize={10} tickLine={false} width={yAxisWidth || 88} />
            </>
          ) : (
            <>
              <XAxis dataKey={nameKey} stroke={CHART.axis} fontSize={10} tickLine={false} interval={0} angle={-20} textAnchor="end" height={56} />
              <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={48} />
            </>
          )}
          <Tooltip {...tooltipStyle} />
          {(legend || series.length > 1) && <Legend wrapperStyle={{ fontSize: 12 }} />}
          {referenceY != null && (
            <ReferenceLine y={referenceY} stroke="var(--viz-cat-4)" strokeDasharray="4 4" label={`${referenceY}%`} />
          )}
          {referenceX != null && (
            <ReferenceLine x={referenceX} stroke="var(--viz-cat-4)" strokeDasharray="4 4" label={`${referenceX}%`} />
          )}
          {series.map((s) => (
            <Bar
              key={s.key}
              dataKey={s.key}
              name={s.name || s.key}
              fill={s.fill || seriesColor(s.key)}
              maxBarSize={42}
              isAnimationActive={false}
              onClick={(d) => onSelect && onSelect(d)}
            >
              {series.length === 1 && data.map((r, i) => (
                <Cell
                  key={String(r[nameKey] ?? i)}
                  fill={highlightKey && r[highlightKey] ? "var(--viz-cat-2)" : (s.fill || seriesColor(r[nameKey] ?? r.code ?? i))}
                />
              ))}
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
