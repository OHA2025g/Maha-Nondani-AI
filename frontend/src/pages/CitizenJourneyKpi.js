import React, { useEffect, useMemo } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, Loader, LoadError, KpiCard, CHART } from "../components/kit";
import CjMetricFilters from "../components/citizen/CjMetricFilters";
import TrendChart from "@/components/viz/TrendChart";
import CatBar from "@/components/viz/CatBar";
import {
  cjQueryString, formatCjValue, readCjSearch, statusTone, withDefaultCjFy, cjKpiPath,
} from "../lib/cjMetricQuery";

function FreshnessBadge({ freshness, dq }) {
  const cov = freshness?.coverage || "pending";
  const tone = dq?.status === "ok" ? "text-[var(--green)]" : "text-[var(--gold)]";
  return (
    <div className="text-xs text-[var(--text-3)] flex flex-wrap gap-3 mt-2">
      <span>Refresh: {freshness?.label || "—"}</span>
      <span>As of: {freshness?.as_of ? new Date(freshness.as_of).toLocaleString() : "—"}</span>
      <span className={tone}>Data quality: {dq?.status || "pending"}</span>
      <span>Coverage: {cov}</span>
    </div>
  );
}

export default function CitizenJourneyKpi() {
  const { kpiId } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const enc = kpiId ? encodeURIComponent(kpiId) : "";

  useEffect(() => {
    if (params.get("fy")) return;
    setParams(withDefaultCjFy(params), { replace: true });
  }, [params, setParams]);

  const scope = useMemo(() => readCjSearch(params), [params]);
  const qs = useMemo(() => cjQueryString(scope), [scope]);
  const returnTo = params.get("returnTo") || "/citizen";

  const def = useFetch(kpiId ? `/citizen-journey/kpis/${enc}` : null);
  const summary = useFetch(kpiId ? `/citizen-journey/kpis/${enc}/summary?${qs}` : null);
  const series = useFetch(kpiId ? `/citizen-journey/kpis/${enc}/series?${qs}` : null);
  const breakdown = useFetch(kpiId ? `/citizen-journey/kpis/${enc}/breakdown?${qs}&dimension=${params.get("dimension") || "journeyStage"}` : null);

  if (!kpiId) return <LoadError error="Missing KPI id" />;
  if (def.loading && !def.data) return <Loader label="Loading KPI definition…" />;
  if (def.error) return <LoadError error={def.error} onRetry={def.refetch} />;

  const rec = def.data;
  const sum = summary.data;
  const st = sum?.status || "unknown";
  const tone = statusTone(st);

  return (
    <div data-testid="cj-kpi-detail">
      <PageHeader
        testid="cj-kpi-header"
        title={rec.name}
        subtitle={`${rec.id} · ${rec.module_name} · ${rec.family}`}
        actions={
          <Link to={returnTo} className="text-sm text-[var(--primary)] hover:underline" data-testid="cj-kpi-back">
            ← Back
          </Link>
        }
      />

      <CjMetricFilters />

      <Panel testid="cj-kpi-identity" title="Definition" className="mb-4">
        <div className="grid md:grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-[var(--text-3)] text-xs uppercase mb-1">Formula</p>
            <p className="font-mono text-[var(--text-2)]">{rec.formula}</p>
            {rec.numerator && <p className="mt-2 text-xs text-[var(--text-3)]">Numerator: {rec.numerator}</p>}
            {rec.denominator && <p className="text-xs text-[var(--text-3)]">Denominator: {rec.denominator}</p>}
          </div>
          <div className="space-y-1 text-sm">
            <p><span className="text-[var(--text-3)]">Unit:</span> {rec.unit}</p>
            <p><span className="text-[var(--text-3)]">Direction:</span> {rec.direction}</p>
            <p><span className="text-[var(--text-3)]">Owner:</span> {rec.owner}</p>
            <p><span className="text-[var(--text-3)]">Target:</span> {rec.target != null ? formatCjValue(rec.target, rec.unit) : "—"}</p>
            {rec.catalog_analog && (
              <p>
                <span className="text-[var(--text-3)]">Catalog analog:</span>{" "}
                <Link to={`/metrics/${rec.catalog_analog}?returnTo=${encodeURIComponent(cjKpiPath(kpiId))}`} className="text-[var(--primary)]">
                  {rec.catalog_analog}
                </Link>
              </p>
            )}
          </div>
        </div>
        <FreshnessBadge freshness={sum?.freshness} dq={sum?.data_quality} />
      </Panel>

      {summary.loading ? <Loader label="Loading summary…" /> : summary.error ? (
        <LoadError error={summary.error} onRetry={summary.refetch} />
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          <KpiCard testid="cj-hero-value" label="Current" value={formatCjValue(sum?.value, sum?.unit)} accent={CHART.primary} />
          <KpiCard testid="cj-hero-prev" label="Previous" value={formatCjValue(sum?.previous, sum?.unit)} />
          <KpiCard
            testid="cj-hero-delta"
            label="Delta"
            value={sum?.delta?.absolute != null ? formatCjValue(sum.delta.absolute, sum.unit) : "—"}
            sub={sum?.delta?.percentage != null ? `${sum.delta.percentage}%` : undefined}
          />
          <KpiCard
            testid="cj-hero-status"
            label="Status"
            value={st.replace(/_/g, " ")}
            sub={sum?.integration_status}
            accent={tone === "success" ? CHART.green : tone === "danger" ? CHART.red : CHART.gold}
          />
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-4 mb-6">
        <Panel testid="cj-kpi-trend" title="Trend" subtitle="Target line when configured">
          {series.loading ? <Loader /> : (
            <TrendChart
              rows={series.data?.points || []}
              xKey="period"
              height={260}
              series={[{ key: "value", type: "line", name: rec.name }, { key: "target", type: "line", name: "Target", dashed: true }]}
              ariaLabel={`${rec.name} trend`}
            />
          )}
        </Panel>
        <Panel testid="cj-kpi-breakdown" title="Breakdown" subtitle={`Dimension: ${params.get("dimension") || "journeyStage"}`}>
          {breakdown.loading ? <Loader /> : breakdown.data?.rows?.length ? (
            <CatBar
              rows={breakdown.data.rows}
              nameKey="label"
              bars={[{ key: "value", name: rec.unit }]}
              height={260}
              ariaLabel={`${rec.name} breakdown`}
            />
          ) : (
            <p className="text-sm text-[var(--text-3)] py-8 text-center">
              Breakdown pending — event mart required for this dimension ({breakdown.data?.integration_status || "pending_mart"}).
            </p>
          )}
        </Panel>
      </div>

      {rec.related_metrics?.length > 0 && (
        <Panel testid="cj-kpi-related" title="Related metrics" className="mb-6">
          <div className="flex flex-wrap gap-2">
            {rec.related_metrics.map((rid) => (
              <button
                key={rid}
                type="button"
                className="text-xs px-3 py-1.5 rounded-full border border-[var(--border)] hover:border-[var(--primary)]"
                onClick={() => navigate(`${cjKpiPath(rid)}?${qs}&returnTo=${encodeURIComponent(returnTo)}`)}
              >
                {rid}
              </button>
            ))}
          </div>
        </Panel>
      )}

      <Panel testid="cj-kpi-lineage" title="Governance" subtitle="CJ-KPI registry v1">
        <p className="text-xs text-[var(--text-3)]">
          Version {rec.version} · Sources: {(rec.source_systems || []).join(", ")} ·
          Integration: {sum?.integration_status || "registry_only"}
        </p>
      </Panel>
    </div>
  );
}
