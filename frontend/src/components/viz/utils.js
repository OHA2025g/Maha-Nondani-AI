import { foldToOther } from "@/lib/vizColor";

export function asRows(rows) {
  return Array.isArray(rows) ? rows : [];
}

export function rowName(r, nameKey = "name", i = 0) {
  return r?.[nameKey] ?? r?.label ?? r?.stage ?? r?.article ?? r?.driver ?? r?.bucket ?? r?.step ?? `Item ${i + 1}`;
}

export function rowValue(r, valueKey = "value") {
  return Number(r?.[valueKey] ?? r?.count ?? r?.share ?? r?.impact ?? r?.size ?? 0) || 0;
}

/** Fold categorical series to max 6 (top 5 + Other). */
export function foldSeries(rows, nameKey = "name", valueKey = "value", max = 6) {
  return foldToOther(asRows(rows), (r) => rowName(r, nameKey), max).map((r, i) => ({
    ...r,
    [nameKey]: rowName(r, nameKey, i),
    [valueKey]: rowValue(r, valueKey),
  }));
}

/** Keep stage / waterfall order — never re-rank by magnitude. */
export function orderedStages(rows, nameKey = "name", valueKey = "value", max = 12) {
  return asRows(rows)
    .slice(0, Math.max(1, Number(max) || 12))
    .map((r, i) => ({
      ...r,
      [nameKey]: rowName(r, nameKey, i),
      [valueKey]: rowValue(r, valueKey),
    }));
}

export function defaultTable(rows, nameKey = "name", valueKey = "value") {
  return {
    columns: [
      { key: nameKey, label: "Category" },
      { key: valueKey, label: "Value" },
    ],
    rows: asRows(rows).map((r, i) => ({
      id: String(rowName(r, nameKey, i)),
      [nameKey]: rowName(r, nameKey, i),
      [valueKey]: rowValue(r, valueKey),
    })),
    rowKey: "id",
  };
}

/** Consecutive funnel stages → Sankey nodes/links. Flow is min(stage, next); drop-off is not a fabricated series. */
export function funnelToSankey(rows, nameKey = "stage", valueKey = "count", maxCategories = 6) {
  const list = orderedStages(asRows(rows), nameKey, valueKey, maxCategories)
    .filter((r) => !/screened|1[\s,]*250[\s,]*000|1250000/i.test(String(rowName(r, nameKey))));
  const nodes = list.map((r, i) => ({
    name: String(rowName(r, nameKey, i)),
    value: rowValue(r, valueKey),
  }));
  const links = [];
  for (let i = 0; i < nodes.length - 1; i += 1) {
    const from = nodes[i].value;
    const to = nodes[i + 1].value;
    const value = Math.min(from, to);
    const conversion = from > 0 ? (to / from) * 100 : 0;
    if (value > 0) links.push({ source: i, target: i + 1, value, conversion });
  }
  return { nodes, links };
}
