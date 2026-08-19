import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seriesColor } from "@/lib/vizColor";

/** Timeline — dated event track. rows: [{ date|at, name|label, value? }] */
export default function Timeline({
  rows,
  onSelect,
  height = 72,
  ariaLabel = "Timeline",
  nameKey = "name",
  dateKey = "date",
  valueKey = "value",
  title,
  subtitle,
  testid = "timeline",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows).map((r, i) => ({
    ...r,
    name: rowName(r, nameKey, i) || r.label || r.event,
    date: r[dateKey] || r.at || r.when || "",
    value: rowValue(r, valueKey) || 1,
  }));

  const list = foldSeries(source, "name", "value", maxCategories);
  const times = list
    .map((r) => ({ ...r, t: Date.parse(r.date) }))
    .filter((r) => Number.isFinite(r.t));
  const ordered = (times.length ? times : list.map((r, i) => ({ ...r, t: i }))).sort((a, b) => a.t - b.t);
  const minT = ordered[0]?.t ?? 0;
  const maxT = ordered[ordered.length - 1]?.t ?? 1;
  const span = Math.max(1, maxT - minT);

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table || defaultTable(ordered, "name", "value")}
      {...frameProps}
    >
      <div className="relative px-2" style={{ height }} data-testid={`${testid}-body`}>
        <div className="absolute left-2 right-2 top-1/2 h-0.5 bg-[var(--border)]" />
        {ordered.map((r, i) => {
          const left = ((r.t - minT) / span) * 100;
          return (
            <button
              type="button"
              key={`${r.name}-${i}`}
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 flex flex-col items-center"
              style={{ left: `${ordered.length === 1 ? 50 : left}%` }}
              data-testid={`${testid}-event-${i}`}
              onClick={() => onSelect && onSelect(r)}
              title={`${r.date || ""} ${r.name}`}
            >
              <span
                className="h-3 w-3 rounded-full border-2 border-[var(--surface)]"
                style={{ background: seriesColor(r.name) }}
              />
              <span className="mt-2 text-[10px] text-[var(--text-2)] max-w-[5rem] truncate">{r.name}</span>
              {r.date && <span className="text-[9px] text-[var(--text-3)] font-mono">{r.date}</span>}
            </button>
          );
        })}
      </div>
    </ChartFrame>
  );
}
