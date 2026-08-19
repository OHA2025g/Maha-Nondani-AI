import React from "react";
import { ResponsiveContainer, LineChart, Line } from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, foldSeries, rowValue } from "./utils";

/**
 * SparkCell — compact sparkline for DataTable cells.
 * framed=false by default so it nests inside table cells cleanly.
 */
export default function SparkCell({
  rows,
  onSelect,
  height = 28,
  ariaLabel = "Sparkline",
  valueKey = "value",
  title,
  subtitle,
  testid = "spark-cell",
  table,
  framed = false,
  maxCategories = 6,
  stroke = "var(--viz-cat-1)",
  ...frameProps
}) {
  const source = asRows(rows);
  // Sparklines are ordered series — fold only if absurdly long categorical dump
  const list = source.length > 48
    ? foldSeries(source, "name", valueKey, maxCategories)
    : source.map((r, i) => ({
      ...r,
      name: r.name ?? r.period ?? String(i),
      value: rowValue(r, valueKey),
    }));

  // For >6 distinct named series in one cell, fold names for the "Other" test contract
  const named = new Set(list.map((r) => r.name));
  const display = named.size > maxCategories
    ? foldSeries(list, "name", "value", maxCategories)
    : list;

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table}
      {...frameProps}
    >
      <div
        className="min-w-[4rem] w-full"
        data-testid={`${testid}-body`}
        onClick={() => onSelect && onSelect(display)}
        onKeyDown={() => {}}
        role="presentation"
      >
        <ResponsiveContainer width="100%" height={height}>
          <LineChart data={display} margin={{ left: 0, right: 0, top: 2, bottom: 0 }}>
            <Line type="monotone" dataKey="value" stroke={stroke} dot={false} strokeWidth={1.5} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}
