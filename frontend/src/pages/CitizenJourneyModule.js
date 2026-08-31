import React, { useEffect, useMemo } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, Loader, LoadError } from "../components/kit";
import CjMetricFilters from "../components/citizen/CjMetricFilters";
import CjKpiCard from "../components/citizen/CjKpiCard";
import CjModuleNav from "../components/citizen/CjModuleNav";
import Funnel from "@/components/viz/Funnel";
import Sankey from "@/components/viz/Sankey";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import MaharashtraMap from "../components/MaharashtraMap";
import TrendChart from "@/components/viz/TrendChart";
import Donut from "@/components/viz/Donut";
import CatBar from "@/components/viz/CatBar";
import RankedBar from "@/components/viz/RankedBar";
import ScatterPlot from "@/components/viz/ScatterPlot";
import { cjQueryString, withDefaultCjFy } from "../lib/cjMetricQuery";
import { cjModulePath, cjModuleHref, shouldRedirectModuleRoute } from "../lib/cjModuleQuery";
import { cjStagePath } from "../lib/cjStageQuery";

function PanelAlerts({ rows }) {
  if (!rows?.length) return null;
  return (
    <Panel testid="cj-module-alerts" title="Experience alerts" subtitle="Governed signals for leadership review">
      <ul className="space-y-2 text-sm">
        {rows.map((a, i) => (
          <li key={i} className={`px-3 py-2 rounded border ${a.severity === "warning" ? "border-[var(--gold)] bg-[var(--surface-2)]" : "border-[var(--border)]"}`}>
            <span className="text-xs uppercase text-[var(--text-3)] mr-2">{a.severity}</span>
            {a.message}
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function PanelSamplePaths({ rows }) {
  if (!rows?.length) return (
    <Panel testid="cj-module-paths" title="Sample journey paths" subtitle="Pseudonymous stitched paths from event mart">
      <p className="text-sm text-[var(--text-3)] py-6 text-center">No sample paths available.</p>
    </Panel>
  );
  return (
    <Panel testid="cj-module-paths" title="Sample journey paths" subtitle="Pseudonymous stitched paths from event mart">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
              <th className="py-2 pr-3">Journey</th>
              <th className="py-2 pr-3">District</th>
              <th className="py-2 pr-3">Service</th>
              <th className="py-2 pr-3">Stages</th>
              <th className="py-2">Events</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.journey_id} className="border-b border-[var(--border)]">
                <td className="py-2 pr-3 font-mono text-xs">{r.journey_id}</td>
                <td className="py-2 pr-3">{r.district}</td>
                <td className="py-2 pr-3">{r.service_type}</td>
                <td className="py-2 pr-3">{r.stage_count}</td>
                <td className="py-2">{r.event_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

export default function CitizenJourneyModule() {
  const { moduleId } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();

  useEffect(() => {
    if (params.get("fy")) return;
    setParams(withDefaultCjFy(params), { replace: true });
  }, [params, setParams]);

  const qs = useMemo(() => cjQueryString({ fy: params.get("fy") || "2025-26", extras: Object.fromEntries(params) }), [params]);
  const enc = moduleId ? encodeURIComponent(moduleId) : "";
  const usesDashboard = moduleId ? !shouldRedirectModuleRoute(moduleId) : false;
  const dash = useFetch(moduleId && usesDashboard ? `/citizen-journey/modules/${enc}/dashboard?${qs}` : null);
  const returnTo = `${cjModulePath(moduleId)}?${qs}`;

  useEffect(() => {
    if (!moduleId || usesDashboard) return;
    navigate(`${cjModuleHref(moduleId)}?${qs}`, { replace: true });
  }, [moduleId, usesDashboard, navigate, qs]);

  if (!moduleId) return <LoadError error="Missing module id" />;
  if (!usesDashboard) return <Loader label="Opening module command centre…" />;
  if (dash.loading && !dash.data) return <Loader label="Loading module dashboard…" />;
  if (dash.error || !dash.data) return <LoadError error={dash.error} onRetry={dash.refetch} />;

  const data = dash.data;
  const panels = data.panel_data || {};
  const frictionCells = (panels.friction_heatmap || []).map((f) => ({
    ...f,
    row: f.row || f.stage,
    col: f.col || f.issue,
    value: Number(f.value) || 0,
  }));
  const stageRows = panels.stage_conversions || [];
  const stageOrder = [...new Set(frictionCells.map((c) => c.row).filter(Boolean))];
  const issueOrder = [...new Set(frictionCells.map((c) => c.col).filter(Boolean))];

  return (
    <div data-testid={`cj-module-${moduleId}`}>
      <PageHeader
        testid="cj-module-header"
        title={data.name}
        subtitle={`${data.module_id} · ${data.kpi_count} KPIs · ${data.integration_status}`}
        actions={
          <div className="flex gap-3 text-sm">
            <Link to="/citizen" className="text-[var(--primary)] hover:underline">← Command Centre</Link>
            <Link to="/citizen-journey/registry" className="text-[var(--primary)] hover:underline">KPI Registry</Link>
          </div>
        }
      />

      <CjModuleNav />

      <CjMetricFilters />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        {(data.kpis || []).map((k) => (
          <CjKpiCard key={k.id} kpi={k} summary={k} returnTo={returnTo} />
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-4 md:gap-6 mb-6">
        {panels.funnel?.length > 0 && (
          <Panel testid="cj-module-funnel" title="Journey funnel" subtitle="12-stage lifecycle conversion — click a stage to drill">
            <Funnel
              stages={panels.funnel}
              testid="cj-module-funnel-viz"
              ariaLabel="Module journey funnel"
              onSelect={(row) => row?.stage && navigate(`${cjStagePath(row.stage)}?returnTo=${encodeURIComponent(returnTo)}`)}
            />
          </Panel>
        )}

        {panels.sankey?.links?.length > 0 && (
          <Panel testid="cj-module-sankey" title="Stage flow" subtitle="Volume between journey stages">
            <Sankey
              stages={panels.funnel}
              height={320}
              testid="cj-module-sankey-viz"
              ariaLabel="Journey stage sankey"
            />
          </Panel>
        )}

        {panels.district_map?.length > 0 && (
          <Panel testid="cj-module-map" className="lg:col-span-2" title="District completion map" subtitle="Completion rate by district (mart-backed)">
            <MaharashtraMap
              variant="choropleth"
              points={panels.district_map}
              valueKey="completion_rate"
              unit="%"
              scale={[[0, "#FEE2E2"], [60, "#FDE68A"], [75, "#86EFAC"], [85, "#22C55E"]]}
            />
          </Panel>
        )}

        {frictionCells.length > 0 && (
          <Panel testid="cj-module-friction" className="lg:col-span-2" title="Friction heatmap" subtitle="Intensity by stage and issue type">
            <MatrixHeatmap
              cells={frictionCells}
              rowKey="row"
              colKey="col"
              valueKey="value"
              rowOrder={stageOrder.length ? stageOrder : undefined}
              colOrder={issueOrder.length ? issueOrder : undefined}
              testid="cj-module-friction-grid"
              ariaLabel="Friction heatmap"
            />
          </Panel>
        )}

        {stageRows.length > 0 && (
          <Panel testid="cj-module-stage-bar" title="Stage conversion" subtitle="Step-wise conversion rates">
            <CatBar rows={stageRows} nameKey="stage" bars={[{ key: "conversion_rate", name: "%" }]} height={280} ariaLabel="Stage conversions" />
          </Panel>
        )}

        {panels.language_share?.length > 0 && (
          <Panel testid="cj-module-language" title="Language demand" subtitle="Share of journeys by UI language">
            <Donut rows={panels.language_share} nameKey="lang" valueKey="share" height={280} ariaLabel="Language share" />
          </Panel>
        )}

        {panels.csat_trend?.length > 0 && (
          <Panel testid="cj-module-csat" title="CSAT & effort trend" subtitle="Monthly satisfaction vs effort">
            <TrendChart
              rows={panels.csat_trend}
              xKey="month"
              height={280}
              series={[
                { key: "csat", type: "line", name: "CSAT" },
                { key: "effort", type: "line", name: "Effort", dashed: true },
              ]}
              ariaLabel="CSAT trend"
            />
          </Panel>
        )}

        {panels.call_drivers?.length > 0 && (
          <Panel testid="cj-module-calls" title="Call drivers" subtitle="Support volume and avoidable share">
            <RankedBar rows={panels.call_drivers} nameKey="driver" bars={[{ key: "calls", name: "Calls" }, { key: "avoidable", name: "Avoidable %" }]} height={280} ariaLabel="Call drivers" />
          </Panel>
        )}

        {panels.cohorts?.length > 0 && (
          <Panel testid="cj-module-cohorts" title="Cohort completion" subtitle="First-time vs repeat journeys">
            <ScatterPlot
              rows={panels.cohorts.map((c) => ({ ...c, x: c.completion, y: c.starts, label: c.segment }))}
              xKey="x"
              yKey="y"
              labelKey="label"
              height={280}
              ariaLabel="Cohort scatter"
            />
          </Panel>
        )}

        {["search_breakdown", "forms_breakdown", "payment_breakdown", "appointment_breakdown", "error_breakdown", "grievance_trend"].map((key) => {
          const rows = panels[key];
          if (!rows?.length) return null;
          const title = key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
          return (
            <Panel key={key} testid={`cj-module-${key}`} title={title}>
              <CatBar rows={rows} nameKey="label" bars={[{ key: "value", name: "Count" }]} height={240} ariaLabel={title} />
            </Panel>
          );
        })}

        {panels.dq_summary && Object.keys(panels.dq_summary).length > 0 && (
          <Panel testid="cj-module-dq" title="Data quality summary" subtitle="Event mart observability">
            <dl className="grid grid-cols-2 gap-3 text-sm">
              {Object.entries(panels.dq_summary).map(([k, v]) => (
                <div key={k}>
                  <dt className="text-[var(--text-3)] text-xs uppercase">{k.replace(/_/g, " ")}</dt>
                  <dd className="font-mono">{String(v)}</dd>
                </div>
              ))}
            </dl>
          </Panel>
        )}
      </div>

      {panels.alerts?.length > 0 && <PanelAlerts rows={panels.alerts} />}
      {panels.sample_paths && <PanelSamplePaths rows={panels.sample_paths} />}

      {moduleId === "M15" && (
        <Panel testid="cj-module-registry" title="KPI governance" subtitle="Full CJ-KPI dictionary">
          <p className="text-sm mb-3">{data.kpi_count} governed metrics in the CJ-KPI registry.</p>
          <Link to="/citizen-journey/registry" className="text-[var(--primary)] hover:underline">Open full registry →</Link>
        </Panel>
      )}
    </div>
  );
}
