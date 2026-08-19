import React, { useState } from "react";
import { MetricSection } from "@/components/metric/MetricStates";
import { DataTable, ExportBtn } from "@/components/kit";

/**
 * Chart frame — wraps MetricSection when title/subtitle provided.
 * Without a title, renders only the role="img" body (for embedded use).
 */
export default function ChartFrame({
  title,
  subtitle,
  testid,
  enabled = true,
  loading,
  error,
  empty,
  stale,
  unauthorized,
  insufficient,
  onRetry,
  emptyLabel,
  ariaLabel,
  table,
  onExport,
  framed = true,
  children,
  className = "",
}) {
  const [mode, setMode] = useState("chart");
  const hasTable = Boolean(table?.columns && Array.isArray(table.rows));
  const showTable = hasTable && mode === "table";
  const usePanel = framed !== false && Boolean(title || subtitle);

  const toolbar = (hasTable || onExport) ? (
    <div className="flex items-center gap-2" data-testid={testid ? `${testid}-toolbar` : "chart-frame-toolbar"}>
      {hasTable && (
        <div className="flex rounded-lg border border-[var(--border)] overflow-hidden text-xs" role="group" aria-label="Chart or table">
          <button
            type="button"
            data-testid={testid ? `${testid}-mode-chart` : "chart-mode-chart"}
            className={`px-2.5 py-1 ${mode === "chart" ? "bg-[var(--primary)]/15 text-[var(--text)] font-medium" : "text-[var(--text-3)]"}`}
            onClick={() => setMode("chart")}
          >
            Chart
          </button>
          <button
            type="button"
            data-testid={testid ? `${testid}-mode-table` : "chart-mode-table"}
            className={`px-2.5 py-1 ${mode === "table" ? "bg-[var(--primary)]/15 text-[var(--text)] font-medium" : "text-[var(--text-3)]"}`}
            onClick={() => setMode("table")}
          >
            Table
          </button>
        </div>
      )}
      {onExport && <ExportBtn onClick={onExport} />}
    </div>
  ) : null;

  const body = showTable ? (
    <DataTable
      columns={table.columns}
      rows={table.rows}
      rowKey={table.rowKey || "id"}
      testid={table.testid || (testid ? `${testid}-table` : "chart-frame-table")}
      onRow={table.onRow}
    />
  ) : (
    <div
      role="img"
      aria-label={ariaLabel || title || "Chart"}
      className="min-w-0"
      data-testid={testid ? `${testid}-chart` : "chart-frame-chart"}
    >
      {children}
    </div>
  );

  if (!usePanel) {
    return (
      <div data-testid={testid || "chart-frame"} className={`min-w-0 ${className}`.trim()}>
        {toolbar && <div className="mb-2 flex justify-end">{toolbar}</div>}
        {empty && !loading && !error ? (
          <div className="text-center text-sm text-[var(--text-3)] py-8" data-testid="viz-empty" role="status">
            {emptyLabel || "No data"}
          </div>
        ) : body}
      </div>
    );
  }

  return (
    <MetricSection
      title={title}
      subtitle={subtitle}
      testid={testid}
      className={className}
      enabled={enabled}
      loading={loading}
      error={error}
      empty={empty}
      stale={stale}
      unauthorized={unauthorized}
      insufficient={insufficient}
      onRetry={onRetry}
      emptyLabel={emptyLabel}
      actions={toolbar}
    >
      {body}
    </MetricSection>
  );
}
