import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { divergingColor, seriesColor } from "@/lib/vizColor";

/** Horizontal ranked bars, sorted desc, direct-labelled. Max 6 (+ Other). */
export default function RankedBar({
  rows,
  onSelect,
  height = 28,
  ariaLabel = "Ranked bars",
  nameKey = "name",
  valueKey = "value",
  /** Secondary encoding: color by this field (numeric → diverging, else categorical). */
  colorKey,
  /** When row[highlightKey] is truthy, use accent fill (e.g. peer self). */
  highlightKey,
  title,
  subtitle,
  testid = "ranked-bar",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);
  const list = foldSeries(source, nameKey, valueKey, maxCategories);
  const max = Math.max(1, ...list.map((r) => rowValue(r, valueKey)));

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={table || defaultTable(list, nameKey, valueKey)}
      {...frameProps}
    >
      <div className="space-y-2" style={{ minHeight: height }} data-testid={`${testid}-body`}>
        {list.map((r, i) => {
          const name = rowName(r, nameKey, i);
          const value = rowValue(r, valueKey);
          const highlighted = Boolean(highlightKey && r[highlightKey]);
          let fill = seriesColor(name);
          if (highlighted) fill = "var(--viz-cat-2)";
          else if (colorKey != null && r[colorKey] != null) {
            const c = r[colorKey];
            fill = typeof c === "number" ? divergingColor(c, 0) : seriesColor(String(c));
          }
          return (
            <button
              type="button"
              key={String(name)}
              className="w-full text-left"
              data-testid={`${testid}-row-${i}`}
              onClick={() => onSelect && onSelect(r)}
            >
              <div className="flex justify-between text-xs mb-0.5 gap-2">
                <span className={`truncate ${highlighted ? "font-semibold text-[var(--text)]" : "text-[var(--text-2)]"}`}>
                  {name}{highlighted ? " (self)" : ""}
                </span>
                <span className="font-mono text-[var(--text)] shrink-0">{value}</span>
              </div>
              <div className="rounded bg-[var(--elevated)] overflow-hidden" style={{ height: Math.max(8, height / 3) }}>
                <div
                  className="h-full rounded"
                  style={{
                    width: `${Math.max((value / max) * 100, 3)}%`,
                    background: fill,
                  }}
                />
              </div>
            </button>
          );
        })}
      </div>
    </ChartFrame>
  );
}
