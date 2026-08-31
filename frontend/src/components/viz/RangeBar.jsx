import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName } from "./utils";

/**
 * Dumbbell / range bar: lo→hi mark per category (e.g. p50→p90).
 * Uses --viz-* tokens only.
 */
export default function RangeBar({
  rows,
  onSelect,
  height = 28,
  ariaLabel = "Range by category",
  nameKey = "name",
  loKey = "p50",
  hiKey = "p90",
  idKey = "code",
  title,
  subtitle,
  testid = "range-bar",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  const list = foldSeries(
    source.map((r, i) => ({
      ...r,
      name: rowName(r, nameKey, i),
      value: Math.max(Number(r[hiKey]) || 0, Number(r[loKey]) || 0),
    })),
    "name",
    "value",
    maxCategories,
  );

  const vals = list.flatMap((r) => [Number(r[loKey]) || 0, Number(r[hiKey]) || 0]);
  const min = vals.length ? Math.min(0, ...vals) : 0;
  const max = vals.length ? Math.max(1, ...vals) : 1;
  const span = max - min || 1;
  const pct = (v) => ((Number(v) - min) / span) * 100;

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
      <div className="space-y-2" data-testid={`${testid}-body`}>
        {list.map((r, i) => {
          const name = rowName(r, nameKey, i);
          const lo = Number(r[loKey]) || 0;
          const hi = Number(r[hiKey]) || 0;
          const left = Math.min(pct(lo), pct(hi));
          const width = Math.max(Math.abs(pct(hi) - pct(lo)), 1.5);
          return (
            <button
              type="button"
              key={r[idKey] || name}
              className="w-full text-left group"
              data-testid={`${testid}-row-${i}`}
              onClick={() => onSelect && onSelect(r[idKey] ?? r.code ?? name)}
            >
              <div className="flex justify-between text-[11px] mb-0.5">
                <span className="text-[var(--text-2)] group-hover:text-[var(--text)] truncate pr-2">{name}</span>
                <span className="font-mono text-[var(--text-3)] shrink-0">{lo}–{hi}</span>
              </div>
              <div className="relative rounded bg-[var(--elevated)]" style={{ height }}>
                <div
                  className="absolute top-1/2 -translate-y-1/2 h-1 rounded"
                  style={{ left: `${left}%`, width: `${width}%`, background: "var(--viz-cat-1)" }}
                />
                <span
                  className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 h-2.5 w-2.5 rounded-full border-2 border-[var(--surface)]"
                  style={{ left: `${pct(lo)}%`, background: "var(--viz-cat-3)" }}
                  title={`P50 ${lo}`}
                />
                <span
                  className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 h-2.5 w-2.5 rounded-full border-2 border-[var(--surface)]"
                  style={{ left: `${pct(hi)}%`, background: "var(--viz-cat-2)" }}
                  title={`P90 ${hi}`}
                />
              </div>
            </button>
          );
        })}
        <div className="flex gap-3 text-[10px] text-[var(--text-3)] mt-1" data-testid={`${testid}-legend`}>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full" style={{ background: "var(--viz-cat-3)" }} /> P50
          </span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full" style={{ background: "var(--viz-cat-2)" }} /> P90
          </span>
        </div>
      </div>
    </ChartFrame>
  );
}
