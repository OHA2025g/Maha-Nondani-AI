import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, orderedStages, rowName, rowValue } from "./utils";
import { seriesColor } from "@/lib/vizColor";

/** Funnel with stage-to-stage conversion % and drop-off from consecutive counts only. */
export default function Funnel({
  rows,
  stages,
  onSelect,
  height,
  ariaLabel = "Funnel",
  nameKey = "stage",
  valueKey = "count",
  title,
  subtitle,
  testid = "funnel",
  table,
  framed = true,
  maxCategories = 8,
  ...frameProps
}) {
  const source = asRows(rows ?? stages).filter(
    (r) => !/screened|1[\s,]*250[\s,]*000|1250000/i.test(String(rowName(r, nameKey))),
  );
  const list = orderedStages(source, nameKey, valueKey, maxCategories);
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
      <div className="space-y-3" data-testid={`${testid}-body`} style={height ? { minHeight: height } : undefined}>
        {list.map((r, i) => {
          const name = rowName(r, nameKey, i);
          const count = rowValue(r, valueKey);
          const prev = i > 0 ? rowValue(list[i - 1], valueKey) : count;
          const conv = i === 0 || prev <= 0 ? 100 : (count / prev) * 100;
          const drop = i === 0 ? 0 : Math.max(0, 100 - conv);
          return (
            <button
              type="button"
              key={String(name)}
              className="w-full text-left"
              data-testid={`${testid}-stage-${i}`}
              onClick={() => onSelect && onSelect(r)}
            >
              <div className="flex justify-between text-xs mb-0.5 gap-2">
                <span className="text-[var(--text-2)] font-medium">{name}</span>
                <span className="font-mono text-[var(--text)] shrink-0">
                  {count}
                  {i > 0 && (
                    <span className="ml-2 text-[10px] text-[var(--text-3)]">
                      {conv.toFixed(1)}% conv
                      {drop > 0 && <span className="text-[var(--crit)] ml-1">−{drop.toFixed(1)}% drop</span>}
                    </span>
                  )}
                </span>
              </div>
              <div className="h-7 rounded-md bg-[var(--elevated)] overflow-hidden">
                <div
                  className="h-full rounded-md flex items-center px-2"
                  style={{ width: `${Math.max((count / max) * 100, 4)}%`, background: seriesColor(name) }}
                >
                  <span className="text-[10px] font-semibold text-white">{((count / max) * 100).toFixed(0)}%</span>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </ChartFrame>
  );
}
