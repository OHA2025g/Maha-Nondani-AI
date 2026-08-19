import React from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, foldSeries, rowName, rowValue } from "./utils";
import { seqColor } from "@/lib/vizColor";

/**
 * Bullet — value vs target vs performance band (not a gauge).
 * Also accepts legacy single-value props used by NetworkGraph:
 *   value, max, thresholds, label
 */
export default function Bullet({
  rows,
  value,
  max,
  thresholds,
  label,
  onSelect,
  height = 36,
  ariaLabel = "Bullet chart",
  nameKey = "name",
  valueKey = "value",
  targetKey = "target",
  bandLowKey = "bandLow",
  bandHighKey = "bandHigh",
  title,
  subtitle,
  testid = "bullet",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  let source = asRows(rows);
  if (!source.length && value != null) {
    const thr = Array.isArray(thresholds) ? thresholds : [];
    source = [{
      [nameKey]: label || "Value",
      [valueKey]: Number(value) || 0,
      [targetKey]: Number.isFinite(Number(max)) ? Number(max) : undefined,
      [bandLowKey]: thr[0],
      [bandHighKey]: thr[1] ?? thr[0],
    }];
  }

  const list = foldSeries(source, nameKey, valueKey, maxCategories);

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
      <div className="space-y-3" data-testid={`${testid}-body`}>
        {list.map((r, i) => {
          const name = rowName(r, nameKey, i);
          const val = rowValue(r, valueKey);
          const target = Number(r[targetKey]);
          const bandLo = Number(r[bandLowKey]);
          const bandHi = Number(r[bandHighKey]);
          const scaleMax = Math.max(
            val,
            Number.isFinite(target) ? target : 0,
            Number.isFinite(bandHi) ? bandHi : 0,
            Number.isFinite(Number(max)) ? Number(max) : 0,
            1,
          );
          const pct = (v) => `${Math.min(100, (v / scaleMax) * 100)}%`;
          return (
            <button
              type="button"
              key={String(name)}
              className="w-full text-left"
              data-testid={`${testid}-row-${i}`}
              onClick={() => onSelect && onSelect(r)}
            >
              <div className="flex justify-between text-xs mb-1">
                <span className="text-[var(--text-2)]">{name}</span>
                <span className="font-mono text-[var(--text)]">
                  {val}
                  {Number.isFinite(target) ? ` / ${target}` : ""}
                </span>
              </div>
              <div className="relative rounded bg-[var(--elevated)] overflow-hidden" style={{ height }}>
                {Number.isFinite(bandLo) && Number.isFinite(bandHi) && (
                  <div
                    className="absolute inset-y-0 opacity-35"
                    style={{
                      left: pct(Math.min(bandLo, bandHi)),
                      width: pct(Math.abs(bandHi - bandLo)),
                      background: "var(--viz-seq-2)",
                    }}
                  />
                )}
                <div
                  className="absolute inset-y-1 left-0 rounded-sm"
                  style={{ width: pct(val), background: seqColor(val, 0, scaleMax) }}
                />
                {Number.isFinite(target) && (
                  <span
                    className="absolute top-0 bottom-0 w-0.5 bg-[var(--text)]"
                    style={{ left: pct(target) }}
                    title={`Target ${target}`}
                  />
                )}
              </div>
            </button>
          );
        })}
      </div>
    </ChartFrame>
  );
}
