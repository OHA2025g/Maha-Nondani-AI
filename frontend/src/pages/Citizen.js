import React, { useState } from "react";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, TabNav, ExportBtn, CHART } from "../components/kit";
import { fmtNum, fmtPct } from "../lib/api";
import { useMetricHref } from "../lib/metricLinks";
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
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/citizen/overview");
  const { data: griev } = useFetch("/wave/citizen/grievances");
  const { data: experiments } = useFetch("/wave/citizen/experiments");
  const [tab, setTab] = useState("funnel");
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;
  const frictionCells = (data.frictions || []).map((f) => ({
    ...f,
    row: f.stage,
    col: f.issue,
    value: Number(f.value) || 0,
  }));

  return (
    <div>
      <PageHeader testid="citizen-header" title="Citizen Journey & Experience Analytics"
        subtitle="Identify where citizens struggle across the service lifecycle and convert signals into governed service improvements."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="cz-starts" label="Journey Starts" value={fmtNum(k.journey_starts)} sub="this period" accent={CHART.primary} href={metricHref("REG-08")} />
        <KpiCard testid="cz-completion" label="Completion Rate" value={fmtPct(k.completion_rate)} sub="end-to-end" trend={2.3} accent={CHART.green} href={metricHref("SRV-01")} />
        <KpiCard testid="cz-abandon" label="Abandonment Rate" value={fmtPct(k.abandonment_rate)} sub="dropped off" trend={-1.8} accent={CHART.red} href={metricHref("CIT-05")} />
        <KpiCard testid="cz-ftr" label="First-Time-Right" value={fmtPct(k.first_time_right)} sub="no rework" trend={1.4} accent={CHART.gold} href={metricHref("SRV-02")} />
        <KpiCard testid="cz-journey" label="Avg Journey Time" value={k.avg_journey_days + " d"} sub="start → complete" trend={-0.6} href={metricHref("SRV-11")} />
        <KpiCard testid="cz-digital" label="Digital Completion" value={fmtPct(k.digital_completion)} sub="online" trend={4.1} accent={CHART.teal} href={metricHref("SRV-10")} />
        <KpiCard testid="cz-effort" label="Citizen Effort Index" value={k.effort_index} sub="lower is better" trend={-0.3} href={metricHref("CIT-06")} />
        <KpiCard testid="cz-csat" label="CSAT" value={k.csat + " / 5"} sub="satisfaction" trend={1.1} accent={CHART.green} href={metricHref("CIT-03")} />
      </div>

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="citizen-tabs" />

      {tab === "funnel" && (
        <Panel testid="journey-funnel" title="End-to-End Citizen Journey Funnel" subtitle="Conversion & drop-off across the registration lifecycle" className="fade-up">
          <Funnel stages={data.funnel} testid="journey-funnel-viz" ariaLabel="Citizen journey funnel" />
        </Panel>
      )}

      {tab === "friction" && (
        <Panel testid="friction-heatmap" title="Step-Wise Friction Heatmap" subtitle="Friction intensity by journey stage and issue type" className="fade-up">
          <MatrixHeatmap
            cells={frictionCells}
            rowKey="row"
            colKey="col"
            valueKey="value"
            rowOrder={STAGES}
            colOrder={ISSUES}
            testid="friction-heatmap-grid"
            ariaLabel="Friction by stage and issue"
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
            subtitle="Lift % vs zero baseline (signed)"
            ariaLabel="Experiment lift percent diverging from zero"
            rows={experiments?.experiments || []}
            nameKey="name"
            valueKey="lift_pct"
            mid={0}
            table={{
              rowKey: "id",
              rows: experiments?.experiments || [],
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
