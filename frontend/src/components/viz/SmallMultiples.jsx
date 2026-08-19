import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows } from "./utils";

/**
 * Small-multiples grid wrapper — renders one child chart per row series group.
 * rows: array of series { id|name, rows: [...] } OR flat rows + groupKey
 * renderSeries({ rows, name, index }) → chart element
 */
export default function SmallMultiples({
  rows,
  onSelect,
  height,
  ariaLabel = "Small multiples",
  groupKey = "group",
  renderSeries,
  children,
  cols = 2,
  title,
  subtitle,
  testid = "small-multiples",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows);

  let series = [];
  if (source.length && Array.isArray(source[0]?.rows)) {
    series = source.map((s, i) => ({
      id: s.id || s.name || `s-${i}`,
      name: s.name || s.id || `Series ${i + 1}`,
      rows: asRows(s.rows),
    }));
  } else if (source.length && groupKey) {
    const map = new Map();
    source.forEach((r) => {
      const g = r[groupKey] ?? "All";
      if (!map.has(g)) map.set(g, []);
      map.get(g).push(r);
    });
    series = [...map.entries()].map(([name, rs]) => ({ id: name, name, rows: rs }));
  }

  // Cap at 6 multiples; fold remainder into "Other"
  if (series.length > maxCategories) {
    const head = series.slice(0, maxCategories - 1);
    const rest = series.slice(maxCategories - 1);
    series = [
      ...head,
      {
        id: "Other",
        name: "Other",
        rows: rest.flatMap((s) => s.rows),
      },
    ];
  }

  const tableSpec = table || {
    columns: [
      { key: "name", label: "Series" },
      { key: "n", label: "Points" },
    ],
    rows: series.map((s) => ({ id: s.id, name: s.name, n: s.rows.length })),
    rowKey: "id",
  };

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length && !React.Children.count(children)}
      table={tableSpec}
      {...frameProps}
    >
      <div
        className="grid gap-4"
        style={{
          gridTemplateColumns: `repeat(${Math.max(1, cols)}, minmax(0, 1fr))`,
          minHeight: height,
        }}
        data-testid={`${testid}-body`}
      >
        {typeof renderSeries === "function"
          ? series.map((s, i) => (
            <div
              key={s.id}
              className="min-w-0"
              data-testid={`${testid}-cell-${i}`}
              onClick={() => onSelect && onSelect(s)}
              onKeyDown={() => {}}
              role="presentation"
            >
              <div className="text-xs font-medium text-[var(--text-2)] mb-1 truncate">{s.name}</div>
              {renderSeries({ rows: s.rows, name: s.name, index: i, series: s })}
            </div>
          ))
          : children}
      </div>
    </ChartFrame>
  );
}
