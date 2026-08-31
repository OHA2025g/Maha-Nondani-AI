import React from "react";
import { ResponsiveContainer, Treemap as ReTreemap } from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seriesColor } from "@/lib/vizColor";

function Tile({ x, y, width, height, name, size, root }) {
  if (width <= 0 || height <= 0) return null;
  // Skip root container node
  if (root && root.name === name && root.children) return null;
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        style={{ fill: seriesColor(name), stroke: "var(--surface)", strokeWidth: 2 }}
      />
      {width > 48 && height > 22 && (
        <text x={x + 6} y={y + 16} fill="#fff" fontSize={11}>
          {String(name).length > 14 ? `${String(name).slice(0, 13)}…` : name}
        </text>
      )}
      {width > 48 && height > 36 && (
        <text x={x + 6} y={y + 30} fill="#fff" fontSize={10} opacity={0.85}>
          {size}
        </text>
      )}
    </g>
  );
}

/** Treemap — wraps / generalises MetricTreemapChart. */
export default function Treemap({
  rows,
  onSelect,
  height = 240,
  ariaLabel = "Treemap",
  nameKey = "name",
  valueKey = "value",
  title,
  subtitle,
  testid = "treemap",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  const list = foldSeries(
    source.map((r, i) => ({
      ...r,
      name: rowName(r, nameKey, i) || r.driver || r.article,
      value: rowValue(r, valueKey) || Number(r.impact) || Number(r.size) || 0,
    })),
    "name",
    "value",
    maxCategories,
  )
    .map((r) => ({ ...r, name: r.name, size: r.value, value: r.value }))
    .filter((r) => r.size > 0);

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length || !list.length}
      table={table || defaultTable(list, "name", "size")}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <ReTreemap
          data={list}
          dataKey="size"
          nameKey="name"
          stroke="var(--surface)"
          content={<Tile />}
          onClick={(d) => onSelect && onSelect(d?.payload || d)}
        />
      </ResponsiveContainer>
    </ChartFrame>
  );
}
