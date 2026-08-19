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
  const list = foldSeries(asRows(rows), nameKey, valueKey, maxCategories);
  const nodes = list.map((r, i) => ({
    name: String(rowName(r, nameKey, i)),
    value: rowValue(r, valueKey),
  }));
  const links = [];
  for (let i = 0; i < nodes.length - 1; i += 1) {
    const value = Math.min(nodes[i].value, nodes[i + 1].value);
    if (value > 0) links.push({ source: i, target: i + 1, value });
  }
  return { nodes, links };
}
