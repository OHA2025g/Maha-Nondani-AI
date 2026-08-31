import React, { useMemo } from "react";
import { MetricSection } from "./MetricStates";
import NodeLink from "@/components/viz/NodeLink";
import StackedBar from "@/components/viz/StackedBar";

export function MetricPlatform({ enabled, data, loading, error, onRetry, onQualityField, onSystem }) {
  const connectors = data?.connectors || [];
  const deps = data?.drivers || [];

  const depNodes = useMemo(
    () => (data?.drivers || []).map((d, i) => ({
      id: String(d.driver || d.id || `dep-${i}`),
      label: d.driver || d.id || `dep-${i}`,
      name: d.driver || d.id || `dep-${i}`,
      status: d.status,
      risk: Number(d.impact) || 1,
      value: Number(d.impact) || 1,
    })),
    [data?.drivers],
  );

  const statusStack = useMemo(() => {
    const counts = {};
    (data?.connectors || []).forEach((c) => {
      const s = c.status || "Unknown";
      counts[s] = (counts[s] || 0) + 1;
    });
    const keys = Object.keys(counts);
    if (!keys.length) return { rows: [], keys: [] };
    return { rows: [{ name: "Connectors", ...counts }], keys };
  }, [data?.connectors]);

  return (
    <MetricSection
      enabled={enabled}
      title="Platform health"
      subtitle={data?.note || "Connectors and dependencies — availability stays the certify constant unless overlaid."}
      testid="metric-platform"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !connectors.length && !deps.length}
    >
      <div className="grid lg:grid-cols-2 gap-4">
        <div>
          <div className="label-xs mb-2">Dependencies / service map</div>
          <NodeLink
            framed={false}
            testid="metric-platform-deps"
            ariaLabel="Platform dependency map"
            rows={depNodes}
            chain={depNodes.map((n) => ({ step: n.label, value: n.value }))}
            onSelect={(n) => {
              if (!n) return;
              if (data?.kind === "quality" && onQualityField) onQualityField(n.id || n.name || n.label);
              else if (onSystem) onSystem(n.id || n.name || n.label);
            }}
            table={{
              columns: [
                { key: "driver", label: "System" },
                { key: "status", label: "Status" },
                { key: "impact", label: "Present" },
              ],
              rows: deps.map((r, i) => ({ ...r, id: r.driver || i })),
              rowKey: "id",
              onRow: (r) => {
                if (data?.kind === "quality" && onQualityField) onQualityField(r.driver);
                else if (onSystem) onSystem(r.driver || r.id);
              },
            }}
          />
        </div>
        <div>
          <div className="label-xs mb-2">Connector scorecard</div>
          <StackedBar
            framed={false}
            testid="metric-platform-connectors"
            ariaLabel="Connector status stacked bar"
            rows={statusStack.rows}
            stackKeys={statusStack.keys}
            table={{
              columns: [
                { key: "id", label: "ID" },
                { key: "name", label: "Name" },
                { key: "status", label: "Status" },
                { key: "refresh", label: "Refresh" },
              ],
              rows: connectors.map((r, i) => ({ ...r, id: r.id || i })),
              rowKey: "id",
            }}
          />
        </div>
      </div>
    </MetricSection>
  );
}
