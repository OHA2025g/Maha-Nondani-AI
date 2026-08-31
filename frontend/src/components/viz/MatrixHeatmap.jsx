import React, { useMemo, useState } from "react";
import { seqColor } from "@/lib/vizColor";
import { CHART } from "@/components/kit";
import ChartFrame from "./ChartFrame";
import { asRows } from "./utils";

/**
 * Matrix heatmap — sequential magnitude ramp.
 * rows / cells: [{ row, col, value, ... }]
 * Folds column series beyond maxCategories into "Other".
 * Missing cells stay blank (no padded zeros). Show-more expands past maxRows.
 */
export default function MatrixHeatmap({
  rows,
  cells,
  onSelect,
  height,
  ariaLabel = "Heatmap",
  rowKey = "row",
  colKey = "col",
  valueKey = "value",
  rowOrder,
  colOrder,
  title,
  subtitle,
  testid = "matrix-heatmap",
  table,
  framed = true,
  maxRows = 12,
  maxCategories = 6,
  ...frameProps
}) {
  const [tip, setTip] = useState(null);
  const [expanded, setExpanded] = useState(false);
  const source = asRows(rows ?? cells);

  const { gridRows, cols, lookup, min, max, flat, totalRows } = useMemo(() => {
    let list = source;
    const rSet = rowOrder || [...new Set(list.map((c) => c[rowKey]).filter((v) => v != null && v !== ""))];
    let cSet = colOrder || [...new Set(list.map((c) => c[colKey]).filter((v) => v != null && v !== ""))];

    // Fold excess columns into Other
    if (cSet.length > maxCategories) {
      const keep = cSet.slice(0, maxCategories - 1);
      const drop = new Set(cSet.slice(maxCategories - 1));
      cSet = [...keep, "Other"];
      const folded = [];
      const otherAgg = {};
      list.forEach((c) => {
        const col = c[colKey];
        if (drop.has(col)) {
          const rk = c[rowKey];
          if (!otherAgg[rk]) otherAgg[rk] = { ...c, [colKey]: "Other", [valueKey]: 0 };
          otherAgg[rk][valueKey] = (Number(otherAgg[rk][valueKey]) || 0) + (Number(c[valueKey]) || 0);
        } else {
          folded.push(c);
        }
      });
      Object.values(otherAgg).forEach((c) => folded.push(c));
      list = folded;
    }

    const rowsLimited = expanded ? rSet : rSet.slice(0, maxRows);
    const map = {};
    let lo = Infinity;
    let hi = -Infinity;
    const flatRows = [];
    list.forEach((c) => {
      const k = `${c[rowKey]}|${c[colKey]}`;
      map[k] = c;
      const v = Number(c[valueKey]);
      if (!Number.isFinite(v)) return;
      if (v < lo) lo = v;
      if (v > hi) hi = v;
      flatRows.push({
        id: k,
        [rowKey]: c[rowKey],
        [colKey]: c[colKey],
        [valueKey]: v,
      });
    });
    if (!Number.isFinite(lo) || !Number.isFinite(hi) || hi <= lo) {
      lo = 0;
      hi = 1;
    }
    return {
      gridRows: rowsLimited,
      cols: cSet,
      lookup: map,
      min: lo,
      max: hi,
      flat: flatRows,
      totalRows: rSet.length,
    };
  }, [source, rowKey, colKey, valueKey, rowOrder, colOrder, maxRows, maxCategories, expanded]);

  const legendSteps = CHART.seq;
  const tableSpec = table || {
    columns: [
      { key: rowKey, label: "Row" },
      { key: colKey, label: "Column" },
      { key: valueKey, label: "Value" },
    ],
    rows: flat,
    rowKey: "id",
  };
  const canExpand = totalRows > maxRows;

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!source.length}
      table={tableSpec}
      {...frameProps}
    >
      <div className="min-w-0" style={height ? { minHeight: height } : undefined} data-testid={`${testid}-body`}>
        <div className="overflow-x-auto scroll-thin">
          <table className="text-[11px] w-full border-collapse">
            <thead>
              <tr>
                <th className="text-left p-1 font-medium text-[var(--text-3)]" />
                {cols.map((c) => (
                  <th key={c} className="p-1 font-medium text-center text-[var(--text-3)] whitespace-nowrap">{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {gridRows.map((r) => (
                <tr key={r}>
                  <td className="p-1 whitespace-nowrap text-[var(--text-2)]">{r}</td>
                  {cols.map((c) => {
                    const cell = lookup[`${r}|${c}`];
                    if (!cell) {
                      return (
                        <td key={c} className="p-0.5">
                          <span className="block min-w-[2.5rem] px-1 py-1.5 text-center text-[var(--text-3)]" aria-hidden="true">·</span>
                        </td>
                      );
                    }
                    const v = Number(cell[valueKey]);
                    const num = Number.isFinite(v) ? v : 0;
                    const bg = seqColor(num, min, max);
                    const mid = (min + max) / 2;
                    const lightText = num >= mid;
                    return (
                      <td key={c} className="p-0.5">
                        <button
                          type="button"
                          className="w-full min-w-[2.5rem] rounded px-1 py-1.5 text-center font-mono text-[11px]"
                          style={{ background: bg, color: lightText ? "#fff" : "var(--text)" }}
                          title={`${r} · ${c}: ${num}`}
                          aria-label={`${r} ${c} ${num}`}
                          onMouseEnter={(e) => setTip({ r, c, v: num, x: e.clientX, y: e.clientY })}
                          onMouseLeave={() => setTip(null)}
                          onFocus={() => setTip({ r, c, v: num })}
                          onBlur={() => setTip(null)}
                          onClick={() => onSelect && onSelect(cell || { [rowKey]: r, [colKey]: c, [valueKey]: num, district: r, article: c, stage: r, issue: c })}
                        >
                          {num}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {canExpand ? (
          <div className="mt-2">
            <button
              type="button"
              className="btn-ghost text-xs px-3 py-1.5"
              data-testid={`${testid}-show-more`}
              onClick={() => setExpanded((v) => !v)}
            >
              {expanded ? "Show fewer rows" : `Show more (${totalRows - maxRows} more)`}
            </button>
          </div>
        ) : null}

        <div className="flex items-center gap-2 mt-3 flex-wrap" data-testid={`${testid}-legend`} aria-label="Sequential scale legend">
          <span className="text-[10px] text-[var(--text-3)]">{min}</span>
          <div className="flex h-2.5 rounded overflow-hidden border border-[var(--border)]">
            {legendSteps.map((c, i) => (
              <span key={i} className="w-8 h-full" style={{ background: c }} title={`seq ${i + 1}`} />
            ))}
          </div>
          <span className="text-[10px] text-[var(--text-3)]">{max}</span>
        </div>

        {tip && (
          <div
            className="mt-2 text-xs text-[var(--text-2)] panel px-2 py-1.5 inline-block"
            role="status"
            data-testid={`${testid}-tooltip`}
          >
            <span className="font-medium text-[var(--text)]">{tip.r}</span>
            {" · "}
            {tip.c}
            {": "}
            <span className="font-mono">{tip.v}</span>
          </div>
        )}
      </div>
    </ChartFrame>
  );
}
