export const emptyRows = [];

export const singleRow = [{ name: "Alpha", value: 42, stage: "Alpha", count: 42, bucket: "0-10" }];

export function manySeries(n = 8) {
  return Array.from({ length: n }, (_, i) => ({
    name: `Series ${i + 1}`,
    value: 100 - i * 7,
    stage: `Series ${i + 1}`,
    count: 100 - i * 7,
    bucket: `B${i + 1}`,
    step: `Step ${i + 1}`,
    driver: `Driver ${i + 1}`,
    impact: 100 - i * 7,
    p50: 10 + i,
    p90: 20 + i * 2,
    date: `2025-0${(i % 9) + 1}-15`,
    row: `R${(i % 3) + 1}`,
    col: `C${i + 1}`,
  }));
}

export function matrixRows(nCols = 8) {
  const rows = [];
  for (let r = 1; r <= 2; r += 1) {
    for (let c = 1; c <= nCols; c += 1) {
      rows.push({ row: `R${r}`, col: `C${c}`, value: r * c * 3 });
    }
  }
  return rows;
}

export function stackRows(nCats = 8) {
  return Array.from({ length: nCats }, (_, i) => ({
    name: `Cat ${i + 1}`,
    open: 10 + i,
    closed: 5 + i,
    pending: 2 + i,
  }));
}

export function nodeRows(n = 8) {
  return Array.from({ length: n }, (_, i) => ({
    id: `n${i + 1}`,
    name: `Node ${i + 1}`,
    label: `Node ${i + 1}`,
    value: 10 + i,
  }));
}
