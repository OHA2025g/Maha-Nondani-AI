import React, { useMemo } from "react";
import {
  ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell, ReferenceLine,
} from "recharts";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seriesColor } from "@/lib/vizColor";
import { CHART, tooltipStyle } from "@/components/kit";

/** Pareto — sorted bars + cumulative % on one shared y-axis (index both to %). */
export default function Pareto({
  rows,
  onSelect,
  height = 260,
  ariaLabel = "Pareto chart",
  nameKey = "name",
  valueKey = "value",
  title,
  subtitle,
  testid = "pareto",
  table,
  framed = true,
  maxCategories = 6,
  referencePct = 80,
  ...frameProps
}) {
  const source = asRows(rows);
  const folded = foldSeries(source, nameKey, valueKey, maxCategories);

  const data = useMemo(() => {
    const sorted = [...folded].sort((a, b) => rowValue(b, valueKey) - rowValue(a, valueKey));
    const total = sorted.reduce((s, r) => s + rowValue(r, valueKey), 0) || 1;
    let run = 0;
    return sorted.map((r, i) => {
      const v = rowValue(r, valueKey);
      run += v;
      return {
        ...r,
        name: rowName(r, nameKey, i),
        value: v,
        share: (v / total) * 100,
        cumulative: (run / total) * 100,
      };
    });
  }, [folded, nameKey, valueKey]);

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
        <ComposedChart data={data} margin={{ left: 4, right: 10, top: 8 }}>
          <CartesianGrid stroke={CHART.grid} strokeDasharray="3 3" />
          <XAxis dataKey="name" stroke={CHART.axis} fontSize={10} tickLine={false} interval={0} angle={-20} textAnchor="end" height={56} />
          <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} width={44} domain={[0, 100]} unit="%" />
          <Tooltip {...tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {referencePct != null ? (
            <ReferenceLine y={referencePct} stroke="var(--viz-cat-4)" strokeDasharray="4 4" label={`${referencePct}%`} />
          ) : null}
          <Bar dataKey="share" name="Share %" isAnimationActive={false} onClick={(d) => onSelect && onSelect(d)}>
            {data.map((r) => (
              <Cell key={r.name} fill={seriesColor(r.name)} />
            ))}
          </Bar>
          <Line type="monotone" dataKey="cumulative" name="Cumulative %" stroke="var(--viz-cat-4)" strokeWidth={2} dot={false} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
