import React, { useState } from "react";
import NodeLink from "@/components/viz/NodeLink";
import Bullet from "@/components/viz/Bullet";

const TYPE = {
  party: { color: "var(--viz-cat-1)", label: "Party" },
  property: { color: "var(--viz-cat-4)", label: "Property" },
  witness: { color: "var(--viz-cat-2)", label: "Witness/Intermediary" },
};

export default function NetworkGraph({ nodes, edges, onSelect }) {
  const [selected, setSelected] = useState(null);

  return (
    <div className="grid lg:grid-cols-[1fr_260px] gap-4" data-testid="network-graph">
      <NodeLink
        rows={nodes}
        edges={edges}
        layout="ring"
        framed={false}
        maxCategories={48}
        height={480}
        ariaLabel="Entity network graph"
        testid="network-graph-viz"
        onSelect={(n) => {
          setSelected(n);
          onSelect && onSelect(n);
        }}
      />

      <div className="space-y-3">
        <div className="panel p-3">
          <div className="label-xs mb-2">Legend</div>
          <div data-testid="network-legend">
          {Object.values(TYPE).map((t) => (
            <div key={t.label} className="flex items-center gap-2 text-xs text-[var(--text-2)] mb-1.5">
              <span className="h-3 w-3 rounded-full" style={{ background: t.color }} /> {t.label}
            </div>
          ))}
          <div className="flex items-center gap-2 text-xs text-[var(--text-2)] mt-1">
            <span className="w-5 border-t-2 border-dashed" style={{ borderColor: "var(--viz-div-neg)" }} /> Shared identifier
          </div>
          </div>
        </div>
        <div className="panel p-4">
          <div className="label-xs mb-2">Node Detail</div>
          {selected ? (
            <div>
              <div className="font-head font-semibold text-[var(--text)]" data-testid="network-node-label">{selected.label}</div>
              <div className="text-xs text-[var(--text-3)] mt-0.5 capitalize">{selected.type}</div>
              <div className="mt-3">
                <Bullet
                  value={selected.risk}
                  max={100}
                  thresholds={[35, 70]}
                  label="Risk Score"
                  framed={false}
                  testid="network-node-risk"
                />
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
