import React, { useMemo } from "react";
import ChartFrame from "./ChartFrame";
import { asRows, defaultTable, funnelToSankey } from "./utils";
import { seriesColor } from "@/lib/vizColor";

function ribbonPath(x0, y0, x1, y1, t0, t1) {
  const mid = (x0 + x1) / 2;
  const y0b = y0 + t0;
  const y1b = y1 + t1;
  return `M ${x0} ${y0} C ${mid} ${y0} ${mid} ${y1} ${x1} ${y1} L ${x1} ${y1b} C ${mid} ${y1b} ${mid} ${y0b} ${x0} ${y0b} Z`;
}

/**
 * Linear Sankey from consecutive funnel stages (Recharts 3 has no Sankey export).
 * rows: [{ stage|name, count|value }] or explicit { nodes, links }.
 */
export default function Sankey({
  rows,
  stages,
  nodes,
  links,
  onSelect,
  height = 240,
  ariaLabel = "Sankey diagram",
  nameKey = "stage",
  valueKey = "count",
  title,
  subtitle,
  testid = "sankey",
  table,
  framed = true,
  maxCategories = 6,
  ...frameProps
}) {
  const source = asRows(rows ?? stages);
  const graph = useMemo(() => {
    if (Array.isArray(nodes) && Array.isArray(links) && nodes.length) {
      return { nodes, links };
    }
    return funnelToSankey(source, nameKey, valueKey, maxCategories);
  }, [nodes, links, source, nameKey, valueKey, maxCategories]);

  const { layout, W, H } = useMemo(() => {
    const ns = graph.nodes || [];
    const ls = graph.links || [];
    const W = Math.max(480, ns.length * 110);
    const H = Math.max(160, height);
    const padX = 36;
    const padY = 28;
    const nodeW = 16;
    const maxV = Math.max(1, ...ns.map((n) => Number(n.value) || 0));
    const innerH = H - padY * 2;
    const step = ns.length > 1 ? (W - padX * 2 - nodeW) / (ns.length - 1) : 0;
    const pos = ns.map((n, i) => {
      const h = Math.max(8, ((Number(n.value) || 0) / maxV) * innerH);
      return {
        ...n,
        i,
        x: padX + i * step,
        y: padY + (innerH - h) / 2,
        h,
        w: nodeW,
      };
    });
    const ribbons = ls.map((lnk, i) => {
      const a = pos[lnk.source];
      const b = pos[lnk.target];
      if (!a || !b) return null;
      const t0 = Math.max(4, (lnk.value / Math.max(a.value, 1)) * a.h);
      const t1 = Math.max(4, (lnk.value / Math.max(b.value, 1)) * b.h);
      const y0 = a.y + (a.h - t0) / 2;
      const y1 = b.y + (b.h - t1) / 2;
      const conversion = lnk.conversion != null
        ? lnk.conversion
        : (a.value > 0 ? (b.value / a.value) * 100 : 0);
      return {
        i,
        d: ribbonPath(a.x + a.w, y0, b.x, y1, t0, t1),
        value: lnk.value,
        from: a.name,
        to: b.name,
        conversion,
      };
    }).filter(Boolean);
    return { layout: { pos, ribbons, maxV }, W, H };
  }, [graph, height]);

  const empty = !(graph.nodes || []).length || !(graph.links || []).length;

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      testid={testid}
      ariaLabel={ariaLabel}
      framed={framed}
      empty={empty}
      table={table || defaultTable(source.length ? source : graph.nodes, nameKey, valueKey)}
      {...frameProps}
    >
      <div className="overflow-x-auto scroll-thin" data-testid={`${testid}-body`}>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[28rem] h-auto">
          {layout.ribbons.map((r) => (
            <path
              key={`link-${r.i}`}
              d={r.d}
              fill="var(--viz-cat-3)"
              fillOpacity="0.28"
              style={{ cursor: onSelect ? "pointer" : "default" }}
              onClick={() => onSelect && onSelect({ from: r.from, to: r.to, stage: r.from, name: r.from })}
              data-testid={`${testid}-link-${r.i}`}
            >
              <title>{`${r.from} → ${r.to}: ${r.value} · ${Number(r.conversion || 0).toFixed(1)}% conversion`}</title>
            </path>
          ))}
          {layout.pos.map((n, i) => (
            <g
              key={n.name || i}
              style={{ cursor: onSelect ? "pointer" : "default" }}
              onClick={() => onSelect && onSelect(source[i] || n)}
              data-testid={`${testid}-node-${i}`}
            >
              <rect
                x={n.x}
                y={n.y}
                width={n.w}
                height={n.h}
                rx="3"
                fill={seriesColor(n.name)}
              />
              <text
                x={n.x + n.w / 2}
                y={n.y - 6}
                textAnchor="middle"
                fill="var(--text-2)"
                fontSize="10"
              >
                {(n.name || "").length > 16 ? `${n.name.slice(0, 15)}…` : n.name}
              </text>
              <text
                x={n.x + n.w / 2}
                y={n.y + n.h + 12}
                textAnchor="middle"
                fill="var(--text-3)"
                fontSize="9"
                className="font-mono"
              >
                {n.value}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </ChartFrame>
  );
}

export { funnelToSankey };
