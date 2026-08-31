import React from "react";
import { Link } from "react-router-dom";
import { Badge } from "../kit";
import { formatValue } from "../../lib/format";
import { fmtPct } from "../../lib/api";
import { applicableHeroFields } from "../../lib/metricQuery";
import { grainCrumbs } from "../../lib/metricLinks";
import { grainBanners, observedSeries } from "../../lib/metricGuardrails";
import { MetricSection } from "./MetricStates";
import { MetricSparkline } from "./MetricVisual";
import Bullet from "@/components/viz/Bullet";

const BULLET_METRICS = new Set(["REV-08", "SRV-03"]);

const STATUS_BADGE = {
  "On Track": "Healthy",
  Watch: "Medium",
  "At Risk": "High",
  Critical: "Critical",
  "Not Applicable": "Medium",
  "Insufficient Data": "Degraded",
};

function statusBadge(status) {
  return STATUS_BADGE[status] || status;
}

function fmt(unit, value) {
  if (value == null || value === "") return "—";
  if (typeof value === "string" && Number.isNaN(Number(value))) return value;
  return formatValue(value, unit);
}

export function MetricBreadcrumbs({ metric, scope }) {
  const crumbs = grainCrumbs({
    metricId: metric?.id || metric?.canonical_id,
    family: metric?.family,
    scope,
    returnTo: scope?.returnTo,
  });
  return (
    <nav className="text-xs text-[var(--text-3)] flex flex-wrap gap-1 mb-3" data-testid="metric-breadcrumbs" aria-label="Breadcrumb">
      {crumbs.map((b, i) => (
        <span key={b.testid || i} className="flex items-center gap-1">
          {i > 0 && <span aria-hidden="true">›</span>}
          {b.current || !b.to ? (
            <span data-testid={b.testid}>{b.label}</span>
          ) : (
            <Link className="text-[var(--primary)] hover:underline" data-testid={b.testid} to={b.to}>{b.label}</Link>
          )}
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
      {grainBanners(metric).map((b) => (
        <div key={b.testid} className="panel p-3 mt-3 text-sm" role="status" data-testid={b.testid}>
          {b.text}
        </div>
      ))}
    </div>
  );
}

export function MetricHero({ summary, unit, loading, error, onRetry, unauthorized, insufficient, stale, sparkline }) {
  const fields = applicableHeroFields(summary, unit);
  const spark = observedSeries(sparkline);
  const status = summary?.status;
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
      <div className="flex flex-wrap items-center gap-2 mb-3" data-testid="metric-hero-status">
        {status ? (
          <span data-testid="metric-hero-status-chip"><Badge status={statusBadge(status)}>{status}</Badge></span>
        ) : null}
        {unit ? <span className="text-xs text-[var(--text-3)]" data-testid="metric-hero-unit">Unit: {unit}</span> : null}
      </div>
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
      {spark.length > 0 && <div className="mt-3"><MetricSparkline rows={spark} /></div>}
    </MetricSection>
  );
}

export function MetricTarget({ summary, unit, enabled, loading, error, onRetry, metricId }) {
  const snap = summary || {};
  if (!enabled) return null;
  const has = snap.target != null || (BULLET_METRICS.has(metricId) && (snap.current_value != null || snap.value != null || snap.achievement != null));
  const showBullet = BULLET_METRICS.has(metricId) && (snap.current_value != null || snap.value != null || snap.achievement != null);
  const pctMetric = unit === "%" || metricId === "REV-08" || metricId === "SRV-03";
  const current = pctMetric
    ? (Number(snap.achievement ?? snap.current_value ?? snap.value) || 0)
    : (Number(snap.current_value ?? snap.value) || 0);
  const target = pctMetric ? 100 : (Number(snap.target) || 0);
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
        <div>Target: <strong className="font-mono">{fmt(pctMetric ? "%" : unit, pctMetric ? target : snap.target)}</strong></div>
        <div>Variance: <strong className="font-mono">{snap.variance == null ? "—" : fmt(unit, snap.variance)}</strong></div>
        <div>Achievement: <strong className="font-mono">{snap.achievement == null ? "—" : fmtPct(snap.achievement)}</strong></div>
      </div>
      {showBullet ? (
        <div className="mt-4" data-testid="metric-target-bullet">
          <Bullet
            framed={false}
            testid="metric-bullet"
            ariaLabel={`${metricId} value versus target`}
            rows={[{
              name: metricId === "REV-08" ? "Achievement vs target" : "SLA vs target",
              value: current,
              target,
              bandLow: pctMetric ? 75 : Math.min(current, target) * 0.9,
              bandHigh: pctMetric ? 95 : Math.max(current, target) * 1.05,
            }]}
          />
        </div>
      ) : null}
    </MetricSection>
  );
}

export function MetricStatus({ summary, rec }) {
  const s = summary || {};
  const bits = [];
  if (s.confidence != null) bits.push(["Confidence", `${Math.round(s.confidence * 100)}%`]);
  if (rec?.freshness || s.freshness) bits.push(["Freshness", rec?.freshness || s.freshness]);
  if (rec?.certification_status) bits.push(["Certification", rec.certification_status]);
  if (rec?.owner) bits.push(["Owner", rec.owner]);
  if (!s.status && !bits.length) return null;
  return (
    <div className="flex flex-wrap gap-4 text-sm text-[var(--text-2)] mb-4 items-center" data-testid="metric-status">
      {s.status ? (
        <span className="flex items-center gap-2" data-testid="metric-status-chip">
          Status: <Badge status={statusBadge(s.status)}>{s.status}</Badge>
        </span>
      ) : null}
      {bits.map(([label, value]) => (
        <span key={label}>{label}: <strong className="text-[var(--text)]">{value}</strong></span>
      ))}
    </div>
  );
}
