import React from "react";
import { Link } from "react-router-dom";
import { KpiCard } from "../kit";
import { cjKpiPath } from "../../lib/cjMetricQuery";
import { formatCjValue } from "../../lib/cjMetricQuery";

/** Reusable CJ-KPI card — links to governed drill-down route. */
export default function CjKpiCard({ kpi, summary, loading, returnTo, className = "" }) {
  if (loading) {
    return (
      <div className={`rounded-lg border border-[var(--border)] p-4 animate-pulse bg-[var(--surface)] ${className}`}>
        <div className="h-3 w-24 bg-[var(--border)] rounded mb-2" />
        <div className="h-8 w-16 bg-[var(--border)] rounded" />
      </div>
    );
  }
  const id = kpi?.id || summary?.id;
  const label = kpi?.name || summary?.name || id;
  const value = summary?.value ?? kpi?.value;
  const unit = summary?.unit || kpi?.unit;
  const href = `${cjKpiPath(id)}${returnTo ? `?returnTo=${encodeURIComponent(returnTo)}` : ""}`;

  return (
    <KpiCard
      testid={`cj-card-${id}`}
      label={label}
      value={formatCjValue(value, unit)}
      sub={summary?.integration_status === "event_mart" ? "event mart" : summary?.integration_status === "seed_mart" ? "seed mart" : summary?.integration_status || kpi?.family || "CJ-KPI"}
      href={href}
      className={className}
    />
  );
}

export function CjKpiCardLink({ kpiId, label, children, returnTo }) {
  const qs = returnTo ? `?returnTo=${encodeURIComponent(returnTo)}` : "";
  return <Link to={`${cjKpiPath(kpiId)}${qs}`} className="text-[var(--primary)] hover:underline">{children || label || kpiId}</Link>;
}
