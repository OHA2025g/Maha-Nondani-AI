import React, { useMemo } from "react";
import { seriesColor } from "@/lib/vizColor";
import ChartFrame from "./ChartFrame";
import { asRows, foldSeries, rowName } from "./utils";

const TYPE = {
  party: { color: "var(--viz-cat-1)", r: 13 },
  property: { color: "var(--viz-cat-4)", r: 11 },
  witness: { color: "var(--viz-cat-2)", r: 12 },
};

/**
 * Node-link diagram — generalises NetworkGraph SVG + lineage chains.
 * rows / nodes: [{ id, label, type?, risk? }]
 * edges: [{ source, target, type? }]
 * chain: [{ step, value }] — linear pipeline
 */
export default function NodeLink({
  rows,
  nodes,
  edges,
  chain,
  onSelect,
  height = 200,
  ariaLabel = "Network diagram",
  title,
  subtitle,
  testid = "node-link",
  table,
  framed = true,
  maxCategories = 6,
  layout = "auto",
  ...frameProps
}) {
  const { nodeList, edgeList, mode } = useMemo(() => {
    if (Array.isArray(chain) && chain.length) {
      const ns = foldSeries(
        chain.map((c, i) => ({
          id: String(c.step || `step-${i}`),
          label: `${c.step || i + 1}${c.value != null ? ` · ${c.value}` : ""}`,
          name: String(c.step || `step-${i}`),
          value: Number(c.value) || 0,
        })),
        "name",
        "value",
        maxCategories,
      ).map((n) => ({ id: n.id || n.name, label: n.label || n.name }));
      const es = ns.slice(0, -1).map((n, i) => ({ source: n.id, target: ns[i + 1].id }));
      return { nodeList: ns, edgeList: es, mode: "chain" };
    }

    const raw = asRows(rows ?? nodes).map((n, i) => ({
      ...n,
      id: String(n.id ?? n.name ?? `n-${i}`),
      label: n.label || rowName(n, "name", i),
      name: n.label || rowName(n, "name", i),
      value: Number(n.risk ?? n.value ?? 1) || 1,
    }));

    const ns = foldSeries(raw, "name", "value", maxCategories).map((n) => ({
      ...n,
      id: String(n.id ?? n.name),
      label: n.label || n.name,
    }));
    const idSet = new Set(ns.map((n) => n.id));
    const es = Array.isArray(edges) && edges.length
      ? edges.filter((e) => idSet.has(String(e.source)) && idSet.has(String(e.target)))
      : ns.slice(0, -1).map((n, i) => ({ source: n.id, target: ns[i + 1].id }));

    const hasTypes = ns.some((n) => n.type && TYPE[n.type]);
    return { nodeList: ns, edgeList: es, mode: layout === "ring" || hasTypes ? "ring" : "chain" };
  }, [rows, nodes, edges, chain, maxCategories, layout]);

  const { W, H, pos } = useMemo(() => {
    if (mode === "ring") {
      const W = 720;
      const H = Math.max(height, 360);
      const cx = W / 2;
      const cy = H / 2;
      const byType = { party: [], property: [], witness: [], other: [] };
      nodeList.forEach((n) => {
        (byType[n.type] || byType.other).push(n);
      });
      const p = {};
      const ring = (arr, radius) =>
        arr.forEach((n, i) => {
          const a = (i / Math.max(arr.length, 1)) * Math.PI * 2 - Math.PI / 2;
          p[n.id] = { x: cx + Math.cos(a) * radius, y: cy + Math.sin(a) * radius * 0.82 };
        });
      ring(byType.party, 210);
      ring(byType.property, 110);
      byType.witness.forEach((n, i) => {
        p[n.id] = { x: cx + (i - (byType.witness.length - 1) / 2) * 60, y: cy };
      });
      byType.other.forEach((n, i) => {
        if (!p[n.id]) {
          const a = (i / Math.max(byType.other.length, 1)) * Math.PI * 2;
          p[n.id] = { x: cx + Math.cos(a) * 160, y: cy + Math.sin(a) * 120 };
        }
      });
      return { W, H, pos: p };
    }

    const W = Math.max(480, nodeList.length * 120);
    const H = Math.max(120, height);
    const pad = 48;
    const step = nodeList.length > 1 ? (W - pad * 2) / (nodeList.length - 1) : 0;
    const p = {};
    nodeList.forEach((n, i) => {
      p[n.id] = { x: pad + i * step, y: H / 2 };
    });
    return { W, H, pos: p };
  }, [nodeList, mode, height]);

  const tableSpec = table || {
    columns: [
      { key: "id", label: "Id" },
      { key: "label", label: "Label" },
    ],
    rows: nodeList.map((n) => ({ id: n.id, label: n.label })),
    rowKey: "id",
  };

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={!nodeList.length}
      table={tableSpec}
      {...frameProps}
    >
      <div className="overflow-x-auto scroll-thin" data-testid={`${testid}-body`}>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="w-full min-w-[28rem] h-auto"
          style={mode === "ring" ? { background: "var(--graph-bg)" } : undefined}
        >
          {edgeList.map((e, i) => {
            const a = pos[e.source];
            const b = pos[e.target];
            if (!a || !b) return null;
            const col = e.type === "shared-identifier"
              ? "var(--viz-div-neg)"
              : e.type === "witnessed"
                ? "var(--viz-cat-2)"
                : "var(--border-hi)";
            return (
              <g key={i}>
                <line
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={col}
                  strokeWidth={e.type === "shared-identifier" ? 2 : 2}
                  strokeDasharray={e.type === "shared-identifier" ? "5 4" : undefined}
                  opacity="0.75"
                />
                {mode === "chain" && (
                  <polygon
                    points={`${b.x},${b.y} ${b.x - 8},${b.y - 4} ${b.x - 8},${b.y + 4}`}
                    fill={col}
                  />
                )}
              </g>
            );
          })}
          {nodeList.map((n) => {
            const p = pos[n.id];
            if (!p) return null;
            const t = TYPE[n.type];
            const fill = t?.color || seriesColor(n.id);
            const r = t?.r || 14;
            return (
              <g
                key={n.id}
                transform={`translate(${p.x},${p.y})`}
                style={{ cursor: onSelect ? "pointer" : "default" }}
                onClick={() => onSelect && onSelect(n)}
                data-testid={`${testid}-node-${n.id}`}
              >
                <circle r={r} fill={fill} stroke="var(--surface)" strokeWidth="2" />
                <text
                  y={r + 14}
                  textAnchor="middle"
                  fill="var(--text-2)"
                  fontSize="10"
                  data-testid={`${testid}-label-${n.id}`}
                >
                  {(n.label || n.id).length > 28 ? `${(n.label || n.id).slice(0, 27)}…` : (n.label || n.id)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </ChartFrame>
  );
}
