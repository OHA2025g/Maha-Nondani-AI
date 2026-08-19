import React from "react";
import { Link } from "react-router-dom";
import { Badge } from "../kit";
import { formatValue } from "../../lib/format";
import { fmtPct } from "../../lib/api";
import { applicableHeroFields } from "../../lib/metricQuery";
import { relatedMetricHref } from "../../lib/metricLinks";
import { MetricSection } from "./MetricStates";
import { MetricSparkline } from "./MetricVisual";

function fmt(unit, value) {
  if (value == null || value === "") return "—";
  if (typeof value === "string" && Number.isNaN(Number(value))) return value;
  return formatValue(value, unit);
}

export function MetricBreadcrumbs({ metric, scope }) {
  const bits = [
    { to: "/", label: "Command Centre" },
    { to: relatedMetricHref(metric?.id || metric?.canonical_id, scope), label: metric?.id },
  ];
  if (scope?.geoKey && scope.geoLevel !== "state") {
    bits.push({ to: null, label: `${scope.geoLevel}: ${scope.geoKey}` });
  }
  return (
    <nav className="text-xs text-[var(--text-3)] flex flex-wrap gap-1 mb-3" data-testid="metric-breadcrumbs" aria-label="Breadcrumb">
      {bits.map((b, i) => (
        <span key={i} className="flex items-center gap-1">
          {i > 0 && <span aria-hidden="true">›</span>}
          {b.to ? <Link className="text-[var(--primary)] hover:underline" to={b.to}>{b.label}</Link> : b.label}
        </span>
      ))}
    </nav>
  );
}

export function MetricPageHeader({ metric, scope, aliasWarning }) {
  return (
    <div className="mb-4" data-testid="metric-page-header">
      <MetricBreadcrumbs metric={metric} scope={scope} />
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="label-xs">{metric?.id} · {metric?.domain} · {metric?.module}</div>
          <h1 className="font-head text-2xl font-bold text-[var(--text)] mt-1">{metric?.label}</h1>
          <p className="text-sm text-[var(--text-2)] mt-1 max-w-3xl">{metric?.formula}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge status={metric?.certification_status === "certified" ? "Healthy" : "Degraded"}>
            {metric?.certification_status || "sandbox"}
          </Badge>
          {metric?.alias_of && <Badge status="Medium">alias → {metric.alias_of}</Badge>}
        </div>
      </div>
      {aliasWarning && (
        <div className="panel p-3 mt-3 text-sm" role="status" data-testid="metric-alias-banner">
          {aliasWarning}
        </div>
      )}
    </div>
  );
}

export function MetricHero({ summary, unit, loading, error, onRetry, unauthorized, insufficient, stale, sparkline }) {
  const fields = applicableHeroFields(summary, unit);
  return (
    <MetricSection
      enabled
      title="Snapshot"
      testid="metric-hero-wrap"
      loading={loading}
      error={error}
      onRetry={onRetry}
      unauthorized={unauthorized}
      insufficient={insufficient}
      stale={stale}
      empty={!loading && !error && !summary}
    >
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3" data-testid="metric-hero">
        {fields.map((c) => (
          <div key={c.key} className="kpi p-4" data-testid={c.testid}>
            <div className="label-xs">{c.label}</div>
            <div className="font-mono text-xl font-bold mt-1 text-[var(--text)]">
              {c.key === "current" ? (summary?.formatted || fmt(unit, c.value)) : fmt(c.unit || unit, c.value)}
            </div>
          </div>
        ))}
      </div>
      {sparkline?.length > 0 && <div className="mt-3"><MetricSparkline rows={sparkline} /></div>}
    </MetricSection>
  );
}

export function MetricTarget({ summary, unit, enabled, loading, error, onRetry }) {
  const s = summary || {};
  if (!enabled) return null;
  const has = s.target != null;
  return (
    <MetricSection
      enabled={enabled}
      title="Target"
      testid="metric-target-panel"
      loading={loading}
      error={error}
      onRetry={onRetry}
      empty={!loading && !error && !has}
      emptyLabel="No target for this metric"
    >
      <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
        <div>Target: <strong className="font-mono">{fmt(unit === "%" ? "%" : unit, s.target)}</strong></div>
        <div>Variance: <strong className="font-mono">{s.variance == null ? "—" : fmt(unit, s.variance)}</strong></div>
        <div>Achievement: <strong className="font-mono">{s.achievement == null ? "—" : fmtPct(s.achievement)}</strong></div>
      </div>
    </MetricSection>
  );
}

export function MetricStatus({ summary, rec }) {
  const s = summary || {};
  const bits = [];
  if (s.status) bits.push(["Status", s.status]);
  if (s.confidence != null) bits.push(["Confidence", `${Math.round(s.confidence * 100)}%`]);
  if (rec?.freshness || s.freshness) bits.push(["Freshness", rec?.freshness || s.freshness]);
  if (rec?.certification_status) bits.push(["Certification", rec.certification_status]);
  if (rec?.owner) bits.push(["Owner", rec.owner]);
  if (!bits.length) return null;
  return (
    <div className="flex flex-wrap gap-4 text-sm text-[var(--text-2)] mb-4" data-testid="metric-status">
      {bits.map(([label, value]) => (
        <span key={label}>{label}: <strong className="text-[var(--text)]">{value}</strong></span>
      ))}
    </div>
  );
}
