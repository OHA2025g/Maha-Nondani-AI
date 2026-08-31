import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, TabNav, ExportBtn, CHART } from "../components/kit";
import { cjKpiPath } from "../lib/cjMetricQuery";
import { cjModulePath, cjModuleHref } from "../lib/cjModuleQuery";
import { cjStagePath } from "../lib/cjStageQuery";
import CjModuleNav from "../components/citizen/CjModuleNav";
import InsightPack from "../components/InsightPack";
import MaharashtraMap from "../components/MaharashtraMap";
import { fmtNum, fmtPct } from "../lib/api";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import Funnel from "@/components/viz/Funnel";
import RankedBar from "@/components/viz/RankedBar";
import DivergingBar from "@/components/viz/DivergingBar";
import TrendChart from "@/components/viz/TrendChart";
import Donut from "@/components/viz/Donut";
import CatBar from "@/components/viz/CatBar";
import ScatterPlot from "@/components/viz/ScatterPlot";

const TABS = [
  { id: "funnel", label: "Journey Funnel" },
  { id: "friction", label: "Friction Heatmap" },
  { id: "experience", label: "Experience & Grievance" },
  { id: "themes", label: "NLP Themes" },
];

const STAGES = ["Search", "Data Entry", "Payment", "Appointment", "Office Visit"];
const ISSUES = ["Errors", "Timeouts", "Abandonment", "Retries", "Grievances"];

export default function Citizen() {
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useFetch("/citizen/overview");
  const { data: griev } = useFetch("/wave/citizen/grievances");
  const [tab, setTab] = useState("funnel");
  const [frictionView, setFrictionView] = useState("stage");
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;
  const frictionSource = frictionView === "district"
    ? (data.frictions_district || [])
    : (data.frictions_stage || data.frictions || []);
  const frictionCells = frictionSource.map((f) => ({
    ...f,
    row: f.row || f.stage || f.district,
    col: f.col || f.issue,
    value: Number(f.value) || 0,
  }));
  const frictionRows = frictionView === "district"
    ? [...new Set(frictionCells.map((c) => c.row).filter(Boolean))]
    : (data.friction_stage_order || STAGES);

  return (
    <div>
      <PageHeader testid="citizen-header" title="Citizen Journey & Experience Analytics"
        subtitle="M1 Executive Command Centre — KPIs, funnel, friction heatmap, district map, and governed drill-downs."
        actions={<ExportBtn />} />

      <CjModuleNav />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="cz-starts" label="Journey Starts" value={fmtNum(k.journey_starts)} sub="this period" accent={CHART.primary} href={cjKpiPath("CJ-KPI-001") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-completion" label="Completion Rate" value={fmtPct(k.completion_rate)} sub="end-to-end" trend={2.3} accent={CHART.green} href={cjKpiPath("CJ-KPI-002") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-abandon" label="Abandonment Rate" value={fmtPct(k.abandonment_rate)} sub="dropped off" trend={-1.8} accent={CHART.red} href={cjKpiPath("CJ-KPI-003") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-ftr" label="First-Time-Right" value={fmtPct(k.first_time_right)} sub="no rework" trend={1.4} accent={CHART.gold} href={cjKpiPath("CJ-KPI-006") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-journey" label="Avg Journey Time" value={k.avg_journey_days + " d"} sub="start → complete" trend={-0.6} href={cjKpiPath("CJ-KPI-007") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-digital" label="Digital Completion" value={fmtPct(k.digital_completion)} sub="online" trend={4.1} accent={CHART.teal} href={cjKpiPath("CJ-KPI-008") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-effort" label="Citizen Effort Index" value={k.effort_index} sub="lower is better" trend={-0.3} href={cjKpiPath("CJ-KPI-009") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-csat" label="CSAT" value={k.csat + " / 5"} sub="satisfaction" trend={1.1} accent={CHART.green} href={cjKpiPath("CJ-KPI-047") + "?returnTo=/citizen"} />
        <KpiCard testid="cz-cei" label="Experience Index" value={k.experience_index != null ? k.experience_index : "—"} sub="leadership composite" href={cjKpiPath("CJ-KPI-057") + "?returnTo=/citizen"} accent={CHART.teal} />
        <KpiCard testid="cz-friction" label="Friction Score" value={k.friction_score != null ? k.friction_score : "—"} sub="lower is better" href={cjKpiPath("CJ-KPI-055") + "?returnTo=/citizen"} accent={CHART.red} />
      </div>

      {(data.alerts || []).length > 0 && (
        <Panel testid="citizen-alerts" title="Command alerts" subtitle="Mart-backed signals for leadership action" className="mb-6">
          <div className="space-y-2">
            {data.alerts.map((alert, idx) => (
              <div key={idx} className="flex flex-wrap items-center gap-3 p-3 rounded-lg border border-[var(--border)] text-sm">
                <span className="text-xs uppercase tracking-wide text-[var(--text-3)]">{alert.severity}</span>
                <span>{alert.message}</span>
                {alert.module && (
                  <Link to={cjModulePath(alert.module)} className="text-[var(--primary)] hover:underline ml-auto">{alert.module}</Link>
                )}
              </div>
            ))}
          </div>
        </Panel>
      )}

      {(data.cei_trend || []).length > 0 && (
        <Panel testid="citizen-cei-trend" title="Citizen Experience Index trend" subtitle="Composite from completion, FTR, and CSAT" className="mb-6">
          <TrendChart
            rows={data.cei_trend}
            xKey="month"
            height={220}
            series={[{ key: "cei", type: "line", name: "CEI" }]}
            ariaLabel="CEI trend"
          />
        </Panel>
      )}

      {(data.district_map || []).length > 0 && (
        <Panel testid="citizen-district-map" title="District completion map" subtitle="Journey completion rate by district" className="mb-6">
          <MaharashtraMap
            variant="choropleth"
            points={data.district_map}
            valueKey="completion_rate"
            unit="%"
            scale={[[0, "#EF4444"], [60, "#FBBF24"], [75, "#10B981"], [90, "#059669"]]}
          />
        </Panel>
      )}

      <InsightPack module="citizen" data={data} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="citizen-tabs" />

      {tab === "funnel" && (
        <Panel testid="journey-funnel" title="End-to-End Citizen Journey Funnel"
          subtitle={data.funnel_stages === 12 ? "12-stage lifecycle — conversion & drop-off across the registration journey" : "Conversion & drop-off across the registration lifecycle"}
          className="fade-up">
          <Funnel
            stages={data.funnel}
            testid="journey-funnel-viz"
            ariaLabel="Citizen journey funnel"
            onSelect={(row) => row?.stage && navigate(cjStagePath(row.stage) + "?returnTo=/citizen")}
          />
        </Panel>
      )}

      {tab === "friction" && (
        <Panel testid="friction-heatmap" title="Step-Wise Friction Heatmap" subtitle="Click a cell to drill into stage or filter by district" className="fade-up">
          <div className="flex gap-2 mb-4">
            <button
              type="button"
              className={`text-xs px-3 py-1.5 rounded-full border ${frictionView === "stage" ? "border-[var(--primary)] text-[var(--primary)]" : "border-[var(--border)]"}`}
              onClick={() => setFrictionView("stage")}
              data-testid="friction-view-stage"
            >
              Stage × issue
            </button>
            <button
              type="button"
              className={`text-xs px-3 py-1.5 rounded-full border ${frictionView === "district" ? "border-[var(--primary)] text-[var(--primary)]" : "border-[var(--border)]"}`}
              onClick={() => setFrictionView("district")}
              data-testid="friction-view-district"
            >
              District × issue
            </button>
            <Link to={cjModuleHref("M3")} className="text-xs text-[var(--primary)] ml-auto hover:underline">Friction module (M3) →</Link>
          </div>
          <MatrixHeatmap
            cells={frictionCells}
            rowKey="row"
            colKey="col"
            valueKey="value"
            rowOrder={frictionRows}
            colOrder={ISSUES}
            testid="friction-heatmap-grid"
            ariaLabel="Friction by stage and issue"
            onSelect={(cell) => {
              if (!cell) return;
              if (frictionView === "stage" && (cell.stage || cell.row)) {
                navigate(cjStagePath(cell.stage || cell.row) + "?returnTo=/citizen");
              } else if (frictionView === "district" && (cell.district || cell.row)) {
                navigate(`/citizen?district=${encodeURIComponent(cell.district || cell.row)}`);
              }
            }}
          />
        </Panel>
      )}

      {tab === "experience" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="csat-trend"
            title="CSAT & Effort Trend"
            subtitle="Monthly satisfaction vs effort"
            ariaLabel="CSAT and effort monthly trend"
            rows={data.csat_trend}
            xKey="month"
            height={300}
            series={[
              { key: "csat", type: "line", name: "CSAT" },
              { key: "effort", type: "line", name: "Effort" },
            ]}
          />
          <Donut
            testid="languages"
            title="Language Demand"
            subtitle="Citizen interaction language share"
            ariaLabel="Language demand share"
            rows={data.languages}
            nameKey="lang"
            valueKey="share"
            height={300}
          />
          <CatBar
            testid="call-drivers"
            title="Grievance & Call-Driver Report"
            subtitle="Contact volume and avoidable share by driver"
            ariaLabel="Call drivers and avoidable share"
            rows={data.call_drivers}
            nameKey="driver"
            height={280}
            bars={[
              { key: "calls", name: "Calls" },
              { key: "avoidable", name: "Avoidable %" },
            ]}
          />
        </div>
      )}

      {tab === "themes" && (
        <div className="grid lg:grid-cols-2 gap-4 fade-up">
          <RankedBar
            testid="nlp-themes"
            title="NLP grievance themes"
            subtitle="Bar length = volume; colour = sentiment"
            ariaLabel="Grievance themes by count with sentiment colour"
            rows={(griev?.themes || []).map((t) => ({
              name: t.theme, value: t.count, sentiment: t.sentiment, theme: t.theme, count: t.count,
            }))}
            colorKey="sentiment"
            table={{
              rowKey: "theme",
              rows: griev?.themes || [],
              columns: [
                { key: "theme", label: "Theme" },
                { key: "count", label: "Count" },
                { key: "sentiment", label: "Sentiment" },
              ],
            }}
          />
          <DivergingBar
            testid="citizen-experiments"
            title="Experiments"
            subtitle="Lift % from governed improvement backlog"
            ariaLabel="Experiment lift percent diverging from zero"
            rows={data.experiments || []}
            nameKey="name"
            valueKey="lift_pct"
            mid={0}
            table={{
              rowKey: "id",
              rows: data.experiments || [],
              columns: [
                { key: "name", label: "Experiment" },
                { key: "lift_pct", label: "Lift %" },
                { key: "status", label: "Status" },
              ],
            }}
          />
          <ScatterPlot
            testid="citizen-cohorts"
            title="Cohorts"
            subtitle="Completion × CSAT"
            ariaLabel="Cohort scatter completion versus CSAT"
            rows={data.cohorts || []}
            xKey="completion"
            yKey="csat"
            nameKey="segment"
            xName="Completion %"
            yName="CSAT"
            table={{
              rowKey: "segment",
              rows: data.cohorts || [],
              columns: [
                { key: "segment", label: "Segment" },
                { key: "completion", label: "Completion %" },
                { key: "csat", label: "CSAT" },
              ],
            }}
          />
          <RankedBar
            testid="complaint-hotspots"
            title="Complaint hotspots"
            subtitle="District complaint volume"
            ariaLabel="Complaint hotspots by district"
            rows={(data.hotspots || []).map((h) => ({
              name: h.district, value: h.complaints, district: h.district, complaints: h.complaints,
            }))}
            table={{
              rowKey: "district",
              rows: data.hotspots || [],
              columns: [
                { key: "district", label: "District" },
                { key: "complaints", label: "Complaints" },
              ],
            }}
          />
        </div>
      )}
    </div>
  );
}
