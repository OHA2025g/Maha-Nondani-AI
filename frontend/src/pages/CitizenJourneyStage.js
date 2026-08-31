import React, { useEffect, useMemo } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, Loader, LoadError, KpiCard, CHART } from "../components/kit";
import CjMetricFilters from "../components/citizen/CjMetricFilters";
import CjKpiCard from "../components/citizen/CjKpiCard";
import CatBar from "@/components/viz/CatBar";
import { cjQueryString, formatCjValue, withDefaultCjFy, cjKpiPath } from "../lib/cjMetricQuery";
import { cjStagePath } from "../lib/cjStageQuery";

export default function CitizenJourneyStage() {
  const { stageSlug } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();

  useEffect(() => {
    if (params.get("fy")) return;
    setParams(withDefaultCjFy(params), { replace: true });
  }, [params, setParams]);

  const qs = useMemo(() => cjQueryString({ fy: params.get("fy") || "2025-26", extras: Object.fromEntries(params) }), [params]);
  const enc = stageSlug ? encodeURIComponent(stageSlug) : "";
  const drill = useFetch(stageSlug ? `/citizen-journey/stages/${enc}/drill?${qs}` : null);
  const returnTo = `/citizen?${qs}`;

  if (!stageSlug) return <LoadError error="Missing stage" />;
  if (drill.loading && !drill.data) return <Loader label="Loading stage drill…" />;
  if (drill.error || !drill.data) return <LoadError error={drill.error} onRetry={drill.refetch} />;

  const d = drill.data;
  const events = d.events_by_name || [];

  return (
    <div data-testid="cj-stage-drill">
      <PageHeader
        title={d.stage}
        subtitle={`Stage drill · ${d.integration_status}`}
        actions={
          <div className="flex gap-3 text-sm">
            <Link to={returnTo} className="text-[var(--primary)] hover:underline">← Citizen home</Link>
            <Link to={`/citizen-journey/module/M2?${qs}`} className="text-[var(--primary)] hover:underline">Funnel module</Link>
          </div>
        }
      />
      <CjMetricFilters />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        <KpiCard testid="stage-entrants" label="Entrants" value={formatCjValue(d.entrants, "count")} accent={CHART.primary} />
        <KpiCard testid="stage-conv" label="Conversion" value={formatCjValue(d.conversion_rate, "%")} sub="to next stage" accent={CHART.green} />
        <KpiCard testid="stage-drop" label="Drop-off" value={formatCjValue(d.drop_off_rate, "%")} accent={CHART.red} />
        <KpiCard testid="stage-errors" label="Errors" value={formatCjValue(d.errors, "count")} sub={`${d.grievances || 0} grievances`} />
      </div>

      <div className="grid md:grid-cols-3 gap-3 mb-6">
        <KpiCard testid="stage-p50" label="Duration P50" value={d.duration_p50_hours != null ? `${d.duration_p50_hours} h` : "—"} />
        <KpiCard testid="stage-p75" label="Duration P75" value={d.duration_p75_hours != null ? `${d.duration_p75_hours} h` : "—"} />
        <KpiCard testid="stage-p90" label="Duration P90" value={d.duration_p90_hours != null ? `${d.duration_p90_hours} h` : "—"} />
      </div>

      {(d.kpi_summaries || []).length > 0 && (
        <Panel title="Related KPIs" className="mb-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {d.kpi_summaries.map((k) => (
              <CjKpiCard key={k.id} kpi={k} summary={k} returnTo={cjStagePath(stageSlug) + `?${qs}`} />
            ))}
          </div>
        </Panel>
      )}

      {events.length > 0 && (
        <Panel testid="stage-events" title="Events in stage" subtitle="Instrumented event volume">
          <CatBar rows={events} nameKey="event" bars={[{ key: "count", name: "Count" }]} height={280} ariaLabel="Stage events" />
        </Panel>
      )}

      <Panel testid="stage-nav" title="Adjacent stages" className="mt-4">
        <div className="flex flex-wrap gap-2">
          {(d.related_kpis || []).map((kid) => (
            <button
              key={kid}
              type="button"
              className="text-xs px-3 py-1.5 rounded-full border border-[var(--border)] hover:border-[var(--primary)]"
              onClick={() => navigate(`${cjKpiPath(kid)}?${qs}&returnTo=${encodeURIComponent(cjStagePath(stageSlug))}`)}
            >
              {kid}
            </button>
          ))}
        </div>
      </Panel>
    </div>
  );
}
