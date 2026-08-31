import React, { useEffect, useMemo } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, Loader, LoadError, KpiCard } from "../components/kit";
import CjMetricFilters from "../components/citizen/CjMetricFilters";
import CjKpiCard from "../components/citizen/CjKpiCard";
import CjModuleNav from "../components/citizen/CjModuleNav";
import CatBar from "@/components/viz/CatBar";
import Waterfall from "@/components/viz/Waterfall";
import RangeBar from "@/components/viz/RangeBar";
import TrendChart from "@/components/viz/TrendChart";
import Donut from "@/components/viz/Donut";
import RankedBar from "@/components/viz/RankedBar";
import Histogram from "@/components/viz/Histogram";
import Sankey from "@/components/viz/Sankey";
import ScatterPlot from "@/components/viz/ScatterPlot";
import DivergingBar from "@/components/viz/DivergingBar";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import { cjQueryString, formatCjValue, withDefaultCjFy, cjKpiPath } from "../lib/cjMetricQuery";
import { CJ_EXPERIENCE_PATHS, cjStagePath } from "../lib/cjStageQuery";
import { cjModulePath, cjModuleUsesDashboard } from "../lib/cjModuleQuery";

const EXPERIENCE_META = {
  digital: {
    title: "Digital Experience Analytics",
    moduleId: "M4",
    api: "/citizen-journey/experiences/digital",
    subtitle: "Search, forms, and authentication performance",
  },
  payment: {
    title: "Payment Experience",
    moduleId: "M5",
    api: "/citizen-journey/experiences/payment",
    subtitle: "Payment success, failure, retry, and reconciliation",
  },
  appointment: {
    title: "Appointment & Office Experience",
    moduleId: "M6",
    api: "/citizen-journey/experiences/appointment",
    subtitle: "Booking funnel, office wait, and service time",
  },
  support: {
    title: "Call Centre & Support Analytics",
    moduleId: "M7",
    api: "/citizen-journey/experiences/support",
    subtitle: "Contact volume, FCR, handling time, avoidable calls",
  },
  grievance: {
    title: "Grievance Intelligence",
    moduleId: "M8",
    api: "/citizen-journey/experiences/grievance",
    subtitle: "Themes, lifecycle, resolution time, severity",
  },
  satisfaction: {
    title: "Citizen Satisfaction & Feedback",
    moduleId: "M9",
    api: "/citizen-journey/experiences/satisfaction",
    subtitle: "CSAT, effort scores, and experience index inputs",
  },
  language: {
    title: "Language & Accessibility Analytics",
    moduleId: "M10",
    api: "/citizen-journey/experiences/language",
    subtitle: "Language demand share and switch behaviour",
  },
  mining: {
    title: "Journey Mining & Cohort Analytics",
    moduleId: "M11",
    api: "/citizen-journey/experiences/mining",
    subtitle: "Path mining, cohort completion, and sample journey traces",
  },
  incidents: {
    title: "Incident Correlation & Root Cause",
    moduleId: "M12",
    api: "/citizen-journey/experiences/incidents",
    subtitle: "Technical errors, citizen impact chain, and latency signals",
  },
  improvement: {
    title: "Improvement Backlog & Experimentation",
    moduleId: "M13",
    api: "/citizen-journey/experiences/improvement",
    subtitle: "Opportunity scores, impact/effort matrix, and experiment pipeline",
  },
  "data-quality": {
    title: "Data Quality & Observability",
    moduleId: "M14",
    api: "/citizen-journey/experiences/data-quality",
    subtitle: "Event coverage, journey linking, duplicates, and NLP confidence",
  },
  governance: {
    title: "KPI Governance & Metric Dictionary",
    moduleId: "M15",
    api: "/citizen-journey/experiences/governance",
    subtitle: "62 CJ-KPI registry, integration status, and family coverage",
  },
};

export default function CitizenJourneyExperience() {
  const { experience } = useParams();
  const meta = EXPERIENCE_META[experience];
  const [params, setParams] = useSearchParams();

  useEffect(() => {
    if (params.get("fy")) return;
    setParams(withDefaultCjFy(params), { replace: true });
  }, [params, setParams]);

  const qs = useMemo(() => cjQueryString({ fy: params.get("fy") || "2025-26", extras: Object.fromEntries(params) }), [params]);
  const data = useFetch(meta ? `${meta.api}?${qs}` : null);
  const returnTo = CJ_EXPERIENCE_PATHS[experience] ? `${CJ_EXPERIENCE_PATHS[experience]}?${qs}` : "/citizen";

  if (!meta) return <LoadError error="Unknown experience" />;
  if (data.loading && !data.data) return <Loader label={`Loading ${meta.title}…`} />;
  if (data.error || !data.data) return <LoadError error={data.error} onRetry={data.refetch} />;

  const exp = data.data;

  return (
    <div data-testid={`cj-experience-${experience}`}>
      <PageHeader
        title={meta.title}
        subtitle={`${meta.moduleId} · ${exp.integration_status} · ${meta.subtitle}`}
        actions={
          <div className="flex gap-3 text-sm">
            {cjModuleUsesDashboard(meta.moduleId) && (
              <Link to={cjModulePath(meta.moduleId) + `?${qs}`} className="text-[var(--primary)] hover:underline">Module dashboard</Link>
            )}
            <Link to="/citizen" className="text-[var(--primary)] hover:underline">← Command Centre</Link>
          </div>
        }
      />
      <CjModuleNav />
      <CjMetricFilters />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        {(exp.kpi_summaries || []).map((k) => (
          <CjKpiCard key={k.id} kpi={k} summary={k} returnTo={returnTo} />
        ))}
      </div>

      {experience === "digital" && (
        <div className="grid lg:grid-cols-3 gap-4 mb-6">
          <Panel title="Search" testid="cj-digital-search">
            <CatBar
              rows={[
                { label: "Submitted", value: exp.search?.submitted },
                { label: "Success", value: exp.search?.success },
                { label: "Zero-result", value: exp.search?.zero_result },
              ]}
              nameKey="label"
              bars={[{ key: "value", name: "Count" }]}
              height={220}
              ariaLabel="Search funnel"
            />
          </Panel>
          <Panel title="Forms" testid="cj-digital-forms">
            <CatBar
              rows={[
                { label: "Starts", value: exp.forms?.starts },
                { label: "Submitted", value: exp.forms?.submitted },
                { label: "Errors", value: exp.forms?.errors },
                { label: "Saved", value: exp.forms?.saved },
                { label: "Corrected", value: exp.forms?.corrected },
              ]}
              nameKey="label"
              bars={[{ key: "value", name: "Count" }]}
              height={220}
              ariaLabel="Forms funnel"
            />
          </Panel>
          <Panel title="Authentication" testid="cj-digital-auth">
            <CatBar
              rows={[
                { label: "Attempts", value: exp.auth?.attempts },
                { label: "Succeeded", value: exp.auth?.succeeded },
                { label: "OTP failed", value: exp.auth?.otp_failed },
              ]}
              nameKey="label"
              bars={[{ key: "value", name: "Count" }]}
              height={220}
              ariaLabel="Auth funnel"
            />
          </Panel>
          <Panel className="lg:col-span-3" title="Stage drill links" subtitle="Jump to governed stage analytics">
            <div className="flex flex-wrap gap-2">
              {(exp.stages || []).map((st) => (
                <Link key={st} to={`${cjStagePath(st)}?${qs}&returnTo=${encodeURIComponent(returnTo)}`} className="text-xs px-3 py-1.5 rounded-full border border-[var(--border)] hover:border-[var(--primary)]">
                  {st}
                </Link>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {experience === "payment" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Payment waterfall" testid="cj-payment-waterfall">
            <Waterfall rows={exp.waterfall || []} nameKey="step" valueKey="value" height={280} ariaLabel="Payment waterfall" />
          </Panel>
          <Panel title="Reconciliation delay" testid="cj-payment-recon">
            <div className="grid grid-cols-3 gap-3">
              <KpiCard label="P50" value={exp.reconciliation?.p50_hours != null ? `${exp.reconciliation.p50_hours} h` : "—"} />
              <KpiCard label="P75" value={exp.reconciliation?.p75_hours != null ? `${exp.reconciliation.p75_hours} h` : "—"} />
              <KpiCard label="P90" value={exp.reconciliation?.p90_hours != null ? `${exp.reconciliation.p90_hours} h` : "—"} />
            </div>
            <p className="text-xs text-[var(--text-3)] mt-4">
              Abandon after payment failure: {formatCjValue(exp.abandon_after_fail, "count")} journeys
            </p>
            <Link to={cjStagePath("Payment") + `?${qs}`} className="text-sm text-[var(--primary)] mt-3 inline-block hover:underline">
              Open Payment stage drill →
            </Link>
          </Panel>
        </div>
      )}

      {experience === "appointment" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Appointment funnel" testid="cj-appt-funnel">
            <CatBar
              rows={[
                { label: "Searches", value: exp.appointment?.searches },
                { label: "Booked", value: exp.appointment?.booked },
                { label: "Rescheduled", value: exp.appointment?.rescheduled },
                { label: "Cancelled", value: exp.appointment?.cancelled },
                { label: "No-show", value: exp.appointment?.no_show },
              ]}
              nameKey="label"
              bars={[{ key: "value", name: "Count" }]}
              height={260}
              ariaLabel="Appointment funnel"
            />
            <p className="text-xs text-[var(--text-3)] mt-2">
              Lead time P50: {exp.appointment?.lead_p50_days ?? "—"} days · P90: {exp.appointment?.lead_p90_days ?? "—"} days
            </p>
          </Panel>
          <Panel title="Office experience" testid="cj-office-metrics">
            <RangeBar
              rows={[
                { label: "Wait time (min)", p50: exp.office?.wait_p50_min, p90: exp.office?.wait_p90_min },
                { label: "Service time (min)", p50: exp.office?.service_p50_min, p90: exp.office?.service_p90_min },
              ]}
              nameKey="label"
              loKey="p50"
              hiKey="p90"
              height={200}
              ariaLabel="Office wait and service"
            />
            <p className="text-xs text-[var(--text-3)] mt-3">
              FTR {formatCjValue(exp.office?.ftr_rate, "%")} · Repeat visits {formatCjValue(exp.office?.repeat_visit_rate, "%")}
            </p>
            <div className="flex gap-3 mt-3 text-sm">
              <Link to={cjStagePath("Appointment") + `?${qs}`} className="text-[var(--primary)] hover:underline">Appointment stage</Link>
              <Link to={cjStagePath("Office Visit") + `?${qs}`} className="text-[var(--primary)] hover:underline">Office stage</Link>
              {exp.office_link && <Link to={exp.office_link} className="text-[var(--primary)] hover:underline">Legacy office dashboard</Link>}
            </div>
          </Panel>
        </div>
      )}

      {experience === "support" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Support volume" testid="cj-support-volume">
            <CatBar
              rows={[
                { label: "Contacts started", value: exp.support?.started },
                { label: "Resolved", value: exp.support?.resolved },
                { label: "Repeat contacts", value: exp.support?.repeat_contacts },
              ]}
              nameKey="label"
              bars={[{ key: "value", name: "Count" }]}
              height={240}
              ariaLabel="Support volume"
            />
            <p className="text-xs text-[var(--text-3)] mt-2">
              AHT P50: {exp.support?.aht_p50_min ?? "—"} min · P90: {exp.support?.aht_p90_min ?? "—"} min · Avoidable: {formatCjValue(exp.support?.avoidable_pct, "%")}
            </p>
          </Panel>
          <Panel title="Call drivers" testid="cj-support-drivers">
            <RankedBar
              rows={exp.call_drivers || []}
              nameKey="driver"
              bars={[{ key: "calls", name: "Calls" }, { key: "avoidable", name: "Avoidable %" }]}
              height={260}
              ariaLabel="Call drivers"
            />
            <Link to={cjStagePath("Support / Grievance") + `?${qs}`} className="text-sm text-[var(--primary)] mt-3 inline-block hover:underline">
              Open Support stage drill →
            </Link>
          </Panel>
        </div>
      )}

      {experience === "grievance" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Grievance themes" testid="cj-grievance-themes">
            <RankedBar rows={exp.themes || []} nameKey="theme" bars={[{ key: "count", name: "Count" }]} height={260} ariaLabel="Grievance themes" />
          </Panel>
          <Panel title="Lifecycle & resolution" testid="cj-grievance-lifecycle">
            <CatBar rows={exp.lifecycle || []} nameKey="stage" bars={[{ key: "count", name: "Count" }]} height={200} ariaLabel="Grievance lifecycle" />
            <p className="text-xs text-[var(--text-3)] mt-3">
              Resolution P50: {exp.resolution?.p50_hours ?? "—"} h · P90: {exp.resolution?.p90_hours ?? "—"} h · Severity avg: {exp.resolution?.severity_avg ?? "—"}
            </p>
          </Panel>
        </div>
      )}

      {experience === "satisfaction" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="CSAT & effort trend" testid="cj-satisfaction-trend">
            <TrendChart
              rows={exp.csat_trend || []}
              xKey="month"
              height={260}
              series={[
                { key: "csat", type: "line", name: "CSAT" },
                { key: "effort", type: "line", name: "Effort", dashed: true },
              ]}
              ariaLabel="CSAT trend"
            />
            <p className="text-xs text-[var(--text-3)] mt-2">Responses: {exp.response_count ?? 0}</p>
          </Panel>
          <Panel title="CSAT distribution" testid="cj-satisfaction-dist">
            {(exp.csat_distribution || []).length > 0 ? (
              <Histogram rows={exp.csat_distribution} nameKey="rating" valueKey="count" height={240} ariaLabel="CSAT distribution" />
            ) : (
              <p className="text-sm text-[var(--text-3)] py-8 text-center">Distribution pending mart feedback events.</p>
            )}
          </Panel>
        </div>
      )}

      {experience === "language" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Language demand" testid="cj-language-share">
            <Donut rows={exp.language_share || []} nameKey="lang" valueKey="share" height={280} ariaLabel="Language share" />
          </Panel>
          <Panel title="Language switches" testid="cj-language-switches">
            <CatBar
              rows={exp.switch_by_language || []}
              nameKey="lang"
              bars={[{ key: "count", name: "Switches" }]}
              height={220}
              ariaLabel="Switches by language"
            />
            <p className="text-xs text-[var(--text-3)] mt-2">
              Total switches: {exp.switches ?? 0} · Observable sessions: {exp.multilingual_sessions ?? 0}
            </p>
          </Panel>
        </div>
      )}

      {experience === "mining" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="12-stage path flow" testid="cj-mining-sankey" className="lg:col-span-2">
            <Sankey
              nodes={exp.sankey?.nodes}
              links={exp.sankey?.links}
              height={280}
              ariaLabel="Journey stage Sankey"
            />
          </Panel>
          <Panel title="Cohort completion" testid="cj-mining-cohorts">
            <ScatterPlot
              rows={(exp.cohort_dimensions || []).filter((r) => r.dimension === "device")}
              xKey="completion"
              yKey="starts"
              nameKey="segment"
              xName="Completion %"
              yName="Journey starts"
              height={260}
              ariaLabel="Device cohort completion"
            />
          </Panel>
          <Panel title="Top journey paths" testid="cj-mining-paths">
            <RankedBar
              rows={exp.top_paths || []}
              nameKey="path"
              bars={[{ key: "journeys", name: "Journeys" }]}
              height={260}
              ariaLabel="Top journey paths"
            />
          </Panel>
          <Panel className="lg:col-span-2" title="Sample journey traces" testid="cj-mining-samples">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
                    <th className="py-2 pr-4">Journey</th>
                    <th className="py-2 pr-4">District</th>
                    <th className="py-2 pr-4">Stages</th>
                    <th className="py-2">Events</th>
                  </tr>
                </thead>
                <tbody>
                  {(exp.sample_paths || []).map((row) => (
                    <tr key={row.journey_id} className="border-b border-[var(--border)]">
                      <td className="py-2 pr-4 font-mono text-xs">{row.journey_id}</td>
                      <td className="py-2 pr-4">{row.district}</td>
                      <td className="py-2 pr-4">{row.stage_count}</td>
                      <td className="py-2">{row.event_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {experience === "incidents" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Error signals by stage" testid="cj-incidents-signals">
            <RankedBar
              rows={(exp.error_signals || []).map((r) => ({ ...r, label: `${r.stage}: ${r.signal}` }))}
              nameKey="label"
              bars={[{ key: "count", name: "Count" }]}
              height={260}
              ariaLabel="Error signals"
            />
          </Panel>
          <Panel title="Latency (technical errors)" testid="cj-incidents-latency">
            <div className="grid grid-cols-3 gap-3 mb-4">
              <KpiCard label="P50" value={exp.latency?.p50_ms != null ? `${exp.latency.p50_ms} ms` : "—"} />
              <KpiCard label="P75" value={exp.latency?.p75_ms != null ? `${exp.latency.p75_ms} ms` : "—"} />
              <KpiCard label="P90" value={exp.latency?.p90_ms != null ? `${exp.latency.p90_ms} ms` : "—"} />
            </div>
            <CatBar
              rows={(exp.latency_breakdown || []).map((r) => ({ label: r.api, value: r.p50_ms, api: r.api, p50_ms: r.p50_ms }))}
              nameKey="label"
              bars={[{ key: "value", name: "P50 ms" }]}
              height={180}
              ariaLabel="Latency by API"
            />
          </Panel>
          <Panel className="lg:col-span-2" title="Citizen impact chain" testid="cj-incidents-impact">
            <div className="space-y-2">
              {(exp.impact_chain || []).map((row) => (
                <div key={row.incident_id} className="flex flex-wrap items-center gap-3 p-3 rounded-lg border border-[var(--border)] text-sm">
                  <span className="font-medium">{row.title}</span>
                  <span className="text-[var(--text-3)]">{row.severity}</span>
                  <span>MTTR {row.mttr_min ?? "—"} min</span>
                  <span className="text-[var(--primary)]">{row.affected_journeys} journeys affected</span>
                  <span className="text-[var(--text-3)]">Stage: {row.citizen_stage}</span>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {experience === "improvement" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Improvement backlog" testid="cj-improvement-backlog">
            <RankedBar
              rows={exp.backlog || []}
              nameKey="title"
              bars={[{ key: "opportunity_score", name: "Opportunity score" }]}
              height={280}
              ariaLabel="Improvement backlog"
            />
          </Panel>
          <Panel title="Impact vs effort" testid="cj-improvement-matrix">
            <ScatterPlot
              rows={exp.impact_effort_matrix || []}
              xKey="effort"
              yKey="impact"
              nameKey="name"
              xName="Effort"
              yName="Impact"
              height={260}
              ariaLabel="Impact effort matrix"
            />
            <p className="text-xs text-[var(--text-3)] mt-2">
              Top opportunity score: {exp.top_opportunity_score ?? "—"}
            </p>
          </Panel>
          <Panel className="lg:col-span-2" title="Experiment pipeline" testid="cj-improvement-experiments">
            <DivergingBar
              rows={exp.experiments || []}
              nameKey="name"
              valueKey="lift_pct"
              mid={0}
              height={220}
              ariaLabel="Experiment lift"
            />
          </Panel>
        </div>
      )}

      {experience === "data-quality" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="DQ scorecard" testid="cj-dq-scorecard">
            <div className="grid grid-cols-2 gap-3">
              <KpiCard label="Event coverage" value={formatCjValue(exp.dq?.event_coverage_pct, "%")} />
              <KpiCard label="Journey linking" value={formatCjValue(exp.dq?.journey_linking_pct, "%")} />
              <KpiCard label="Missing events" value={formatCjValue(exp.dq?.missing_event_pct, "%")} />
              <KpiCard label="Duplicates" value={formatCjValue(exp.dq?.duplicate_event_pct, "%")} />
            </div>
            <p className="text-xs text-[var(--text-3)] mt-3">
              {exp.dq?.instrumented_events ?? 0} / {exp.catalogue_size ?? 0} catalogue events instrumented · {exp.journey_count ?? 0} journeys
            </p>
          </Panel>
          <Panel title="Classification confidence" testid="cj-dq-nlp">
            <KpiCard
              label="NLP confidence (grievance themes)"
              value={formatCjValue(exp.dq?.classification_confidence, "score")}
              sub="CJ-KPI-062"
            />
            <p className="text-xs text-[var(--text-3)] mt-3">
              Based on labelled grievance theme coverage in the event mart.
            </p>
          </Panel>
          <Panel title="Stage linking quality" testid="cj-dq-stage-matrix" className="lg:col-span-2">
            <MatrixHeatmap
              cells={exp.stage_linking || []}
              rowKey="row"
              colKey="col"
              valueKey="value"
              rowOrder={(exp.stage_linking || []).map((r) => r.stage)}
              colOrder={["Linking %"]}
              height={280}
              ariaLabel="Stage linking heatmap"
            />
          </Panel>
          <Panel title="Event catalogue coverage" testid="cj-dq-coverage" className="lg:col-span-2">
            <div className="overflow-x-auto max-h-72 overflow-y-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
                    <th className="py-2 pr-4">Event</th>
                    <th className="py-2 pr-4">Stage</th>
                    <th className="py-2 pr-4">Required</th>
                    <th className="py-2">Present</th>
                  </tr>
                </thead>
                <tbody>
                  {(exp.event_coverage || []).map((row) => (
                    <tr key={row.event} className="border-b border-[var(--border)]">
                      <td className="py-2 pr-4 font-mono text-xs">{row.event}</td>
                      <td className="py-2 pr-4">{row.stage}</td>
                      <td className="py-2 pr-4">{row.required ? "Yes" : "No"}</td>
                      <td className="py-2">{row.present ? "✓" : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {experience === "governance" && (
        <div className="grid lg:grid-cols-2 gap-4 mb-6">
          <Panel title="Registry summary" testid="cj-governance-summary">
            <div className="grid grid-cols-2 gap-3">
              <KpiCard label="CJ-KPI count" value={exp.kpi_count ?? "—"} sub={exp.version} />
              <KpiCard label="Mart-integrated" value={exp.mart_integrated ?? "—"} sub={`${exp.pending_kpis ?? 0} pending`} />
            </div>
            <Link to="/citizen-journey/registry" className="text-sm text-[var(--primary)] mt-4 inline-block hover:underline">
              Open full KPI registry →
            </Link>
          </Panel>
          <Panel title="KPI families" testid="cj-governance-families">
            <CatBar
              rows={exp.families || []}
              nameKey="family"
              bars={[{ key: "count", name: "KPIs" }]}
              height={240}
              ariaLabel="KPI families"
            />
          </Panel>
          <Panel title="Module coverage" testid="cj-governance-modules" className="lg:col-span-2">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
                    <th className="py-2 pr-4">Module</th>
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2">KPIs</th>
                  </tr>
                </thead>
                <tbody>
                  {(exp.modules || []).map((row) => (
                    <tr key={row.module_id} className="border-b border-[var(--border)]">
                      <td className="py-2 pr-4 font-mono">{row.module_id}</td>
                      <td className="py-2 pr-4">
                        <Link to={cjModulePath(row.module_id) + `?${qs}`} className="text-[var(--primary)] hover:underline">{row.name}</Link>
                      </td>
                      <td className="py-2">{row.kpi_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
          <Panel title="Integration status" testid="cj-governance-integration" className="lg:col-span-2">
            <div className="overflow-x-auto max-h-80 overflow-y-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
                    <th className="py-2 pr-4">ID</th>
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Module</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(exp.integration_matrix || []).map((row) => (
                    <tr key={row.id} className="border-b border-[var(--border)]">
                      <td className="py-2 pr-4 font-mono">
                        <Link to={cjKpiPath(row.id) + `?returnTo=${encodeURIComponent(returnTo)}`} className="text-[var(--primary)] hover:underline">{row.id}</Link>
                      </td>
                      <td className="py-2 pr-4">{row.name}</td>
                      <td className="py-2 pr-4">{row.module_id}</td>
                      <td className="py-2">{row.integration_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}
    </div>
  );
}
