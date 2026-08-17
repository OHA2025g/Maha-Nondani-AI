import React, { useMemo, useState } from "react";

const TYPE = {
  party: { color: "#2E6BE6", r: 13, label: "Party" },
  property: { color: "#D4AF37", r: 11, label: "Property" },
  witness: { color: "#EA580C", r: 12, label: "Witness/Intermediary" },
};

export default function NetworkGraph({ nodes, edges, onSelect }) {
  const [selected, setSelected] = useState(null);
  const W = 720, H = 480, cx = W / 2, cy = H / 2;

  const layout = useMemo(() => {
    const byType = { party: [], property: [], witness: [] };
    nodes.forEach((n) => (byType[n.type] || byType.party).push(n));
    const pos = {};
    const ring = (arr, radius) =>
      arr.forEach((n, i) => {
        const a = (i / Math.max(arr.length, 1)) * Math.PI * 2 - Math.PI / 2;
        pos[n.id] = { x: cx + Math.cos(a) * radius, y: cy + Math.sin(a) * radius * 0.82 };
      });
    ring(byType.party, 210);
    ring(byType.property, 110);
    byType.witness.forEach((n, i) => {
      pos[n.id] = { x: cx + (i - (byType.witness.length - 1) / 2) * 60, y: cy };
    });
    return pos;
  }, [nodes]);

  return (
    <div className="grid lg:grid-cols-[1fr_260px] gap-4" data-testid="network-graph">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto panel" style={{ background: "var(--graph-bg)" }}>
        {edges.map((e, i) => {
          const a = layout[e.source], b = layout[e.target];
          if (!a || !b) return null;
          const col = e.type === "shared-identifier" ? "#EF4444" : e.type === "witnessed" ? "#EA580C" : "var(--graph-edge)";
          return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={col}
            strokeWidth={e.type === "shared-identifier" ? 2 : 1} strokeDasharray={e.type === "shared-identifier" ? "5 4" : ""} opacity="0.7" />;
        })}
        {nodes.map((n) => {
          const p = layout[n.id]; if (!p) return null;
          const t = TYPE[n.type] || TYPE.party;
          const sel = selected?.id === n.id;
          return (
            <g key={n.id} transform={`translate(${p.x},${p.y})`} style={{ cursor: "pointer" }}
              onClick={() => { setSelected(n); onSelect && onSelect(n); }} data-testid={`node-${n.id}`}>
              <circle r={t.r + (sel ? 5 : 0)} fill={t.color} opacity={sel ? 1 : 0.9}
                stroke={sel ? "#fff" : (n.risk > 70 ? "#EF4444" : "transparent")} strokeWidth={sel ? 2 : 2} />
              <text y={t.r + 12} textAnchor="middle" fill="var(--graph-label)" fontSize="9" fontFamily="Inter">
                {n.label.length > 16 ? n.label.slice(0, 15) + "…" : n.label}
              </text>
            </g>
          );
        })}
      </svg>

      <div className="space-y-3">
        <div className="panel p-3">
          <div className="label-xs mb-2">Legend</div>
          {Object.values(TYPE).map((t) => (
            <div key={t.label} className="flex items-center gap-2 text-xs text-[var(--text-2)] mb-1.5">
              <span className="h-3 w-3 rounded-full" style={{ background: t.color }} /> {t.label}
            </div>
          ))}
          <div className="flex items-center gap-2 text-xs text-[var(--text-2)] mt-1">
            <span className="w-5 border-t-2 border-dashed" style={{ borderColor: "#EF4444" }} /> Shared identifier
          </div>
        </div>
        <div className="panel p-4">
          <div className="label-xs mb-2">Node Detail</div>
          {selected ? (
            <div>
              <div className="font-head font-semibold text-[var(--text)]">{selected.label}</div>
              <div className="text-xs text-[var(--text-3)] mt-0.5 capitalize">{selected.type}</div>
              <div className="mt-3 flex items-center justify-between">
                <span className="text-xs text-[var(--text-2)]">Risk Score</span>
                <span className="font-mono font-bold" style={{ color: selected.risk > 70 ? "#EF4444" : "#FBBF24" }}>{selected.risk}</span>
              </div>
              <div className="h-1.5 rounded-full bg-[var(--surface)] mt-1.5 overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${selected.risk}%`, background: selected.risk > 70 ? "#EF4444" : "#FBBF24" }} />
              </div>
            </div>
          ) : (
            <div className="text-xs text-[var(--text-3)]">Click any node to inspect its profile and risk.</div>
          )}
        </div>
      </div>
    </div>
  );
}
