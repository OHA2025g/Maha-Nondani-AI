import React, { useMemo } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, foldSeries, rowName } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { SEV_COLOR, CHART, tooltipStyle } from "@/components/kit";

/**
 * Stacked bars — status palette for known status keys, else viz categorical.
 * mode: "absolute" | "percent" (100% stacked)
 */
export default function StackedBar({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Stacked bar chart",
  categoryKey = "name",
  stackKeys,
  mode = "absolute",
  title,
  subtitle,
  testid = "stacked-bar",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  const keys = useMemo(() => {
    if (Array.isArray(stackKeys) && stackKeys.length) return stackKeys.slice(0, 6);
    const discovered = new Set();
    source.forEach((r) => {
      Object.keys(r || {}).forEach((k) => {
        if (k !== categoryKey && typeof r[k] === "number") discovered.add(k);
      });
    });
    return [...discovered].slice(0, 6);
  }, [source, stackKeys, categoryKey]);

  const folded = foldSeries(
    source.map((r) => ({
      ...r,
      name: rowName(r, categoryKey),
      value: keys.reduce((s, k) => s + (Number(r[k]) || 0), 0),
    })),
    "name",
    "value",
    maxCategories,
  );

  const data = folded.map((r) => {
    if (mode !== "percent") return r;
    const total = keys.reduce((s, k) => s + (Number(r[k]) || 0), 0) || 1;
    const out = { ...r };
    keys.forEach((k) => { out[k] = ((Number(r[k]) || 0) / total) * 100; });
    return out;
  });

  const fillFor = (key) => SEV_COLOR[key] || seriesColor(key);

  const tableCols = [
    { key: "name", label: "Category" },
    ...keys.map((k) => ({ key: k, label: k })),
  ];

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table || { columns: tableCols, rows: data.map((r, i) => ({ id: r.name || i, ...r })), rowKey: "id" }}
      {...frameProps}
    >
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={data} margin={{ left: 4, right: 10, top: 8 }} barCategoryGap="12%">
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis dataKey="name" stroke={CHART.axis} fontSize={11} tickLine={false} />
          <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={48} unit={mode === "percent" ? "%" : undefined} />
          <Tooltip {...tooltipStyle} />
          {keys.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} />}
          {keys.map((k) => (
            <Bar
              key={k}
              dataKey={k}
              stackId="a"
              fill={fillFor(k)}
              maxBarSize={42}
              isAnimationActive={false}
              onClick={(d) => onSelect && onSelect(d)}
            >
              {data.map((r, i) => (
                <Cell key={i} fill={fillFor(k)} style={{ stroke: "var(--surface)", strokeWidth: 2 }} />
              ))}
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
