import React, { useState } from "react";
import useFetch from "../lib/useFetch";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";
import { useMetricHref } from "../lib/metricLinks";
import Funnel from "@/components/viz/Funnel";
import Histogram from "@/components/viz/Histogram";
import RankedBar from "@/components/viz/RankedBar";
import Pareto from "@/components/viz/Pareto";

const TABS = [
  { id: "overview", label: "Risk Overview" },
  { id: "leakage", label: "Leakage Analytics" },
  { id: "queue", label: "Officer Review Queue" },
  { id: "assurance", label: "Explainability & Recovery" },
];

function FunnelBars({ data }) {
  return <Funnel stages={data} testid="risk-funnel-bars" ariaLabel="Risk prioritisation funnel" />;
}

export default function Risk() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/risk/overview");
  const { data: cases } = useFetch("/risk/cases");
  const { data: recovery } = useFetch("/wave/risk/recovery");
  const { data: rules } = useFetch("/wave/risk/rules");
  const [tab, setTab] = useState("overview");
  const [detail, setDetail] = useState(null);
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  return (
    <div>
      <PageHeader testid="risk-header" title="Undervaluation & Revenue-Leakage Risk Engine"
        subtitle="Explainable, risk-scored transactions prioritised for authorised officer review — separating risk, confidence and revenue exposure."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="rk-screened" label="Cases in mart" value={fmtNum(k.screened)} sub="live risk_cases (not screened volume)" accent={CHART.primary} href={metricHref("RSK-01")} />
        <KpiCard testid="rk-highrisk" label="High-Risk Cases" value={fmtNum(k.high_risk_cases)} sub="score ≥ 80" trend={8.2} accent={CHART.red} href={metricHref("RSK-04")} />
        <KpiCard testid="rk-exposure" label="Reviewable Exposure" value={"₹" + k.reviewable_exposure_cr + " Cr"} sub="indicative" accent={CHART.gold} href={metricHref("RSK-02")} />
        <KpiCard testid="rk-precision" label="High-Risk Precision" value={fmtPct(k.high_risk_precision)} sub="model quality" trend={2.1} accent={CHART.green} href={metricHref("RSK-05")} />
        <KpiCard testid="rk-review" label="Avg Review Time" value={k.avg_review_days + " d"} sub="per case" trend={-4.0} href={metricHref("RSK-09")} />
        <KpiCard testid="rk-fp" label="False-Positive Rate" value={fmtPct(k.false_positive_rate)} sub="lower is better" trend={-1.8} accent={CHART.saffron} href={metricHref("RSK-08")} />
        <KpiCard testid="rk-confirmed" label="Confirmed Cases" value={fmtNum(k.confirmed_cases)} sub="leakage verified" accent={CHART.red} href={metricHref("RSK-06")} />
        <KpiCard testid="rk-queue" label="Review Queue" value={fmtNum(cases?.length || 0)} sub="pending officers" accent={CHART.primary} href={metricHref("RSK-04")} />
      </div>

      <InsightPack module="risk" data={data} extra={{ cases: cases || [] }} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="risk-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="risk-heatmap" className="lg:col-span-2" title="Maharashtra Risk Heat Map" subtitle="Composite undervaluation risk index by district">
            <MaharashtraMap
              variant="choropleth"
              points={data.heat}
              valueKey="risk_index"
              unit=""
              scale={[[0, "#10B981"], [35, "#FBBF24"], [55, "#F97316"], [70, "#EF4444"]]}
            />
          </Panel>
          <Histogram
            testid="risk-histogram"
            title="Risk Score Distribution"
            subtitle="Case count by score bucket"
            ariaLabel="Risk score distribution"
            rows={data.histogram}
            height={340}
            maxCategories={12}
          />
        </div>
      )}

      {tab === "leakage" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <RankedBar
            testid="leakage-waterfall"
            title="Revenue Leakage Breakdown"
            subtitle="Indicative exposure by mechanism · ₹ Lakh"
            ariaLabel="Leakage by mechanism"
            rows={data.leakage}
            nameKey="name"
            valueKey="value"
            height={300}
          />
          <Pareto
            testid="risk-pareto"
            title="Risk Reason Pareto"
            subtitle="Most frequent flag reasons"
            ariaLabel="Risk reason pareto"
            rows={data.pareto}
            nameKey="reason"
            valueKey="count"
            height={300}
          />
          <Panel testid="risk-funnel" className="lg:col-span-2" title="Risk Prioritisation Funnel" subtitle="Alert → review → confirmation from risk_cases mart only (no screened constant)">
            <FunnelBars data={data.funnel} />
          </Panel>
        </div>
      )}

      {tab === "queue" && (
        <Panel testid="review-queue" title="Officer Review Queue" subtitle="Prioritised by risk score · click row for explainability · Flag ≠ finding" className="fade-up">
          <Histogram
            framed={false}
            testid="risk-queue-hist"
            ariaLabel="Review queue risk score histogram"
            rows={(() => {
              const buckets = { "0-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0 };
              (cases || []).forEach((r) => {
                const s = Number(r.risk_score) || 0;
                if (s >= 90) buckets["90-100"] += 1;
                else if (s >= 80) buckets["80-89"] += 1;
                else if (s >= 70) buckets["70-79"] += 1;
                else if (s >= 60) buckets["60-69"] += 1;
                else buckets["0-59"] += 1;
              });
              return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
            })()}
          />
          <div className="max-h-[540px] overflow-y-auto scroll-thin mt-4">
            <DataTable testid="risk-cases-table" rowKey="id" onRow={async (r) => {
              const id = r.id || r.case_id || r.case_no;
              const { data: d } = await api.get(`/risk/cases/${encodeURIComponent(id)}`);
              setDetail(d);
            }} columns={[
              { key: "case_no", label: "Case" },
              { key: "district", label: "District" },
              { key: "sro", label: "SRO" },
              { key: "risk_score", label: "Risk", render: (r) => <span className="font-bold" style={{ color: r.risk_score >= 80 ? "#EF4444" : r.risk_score >= 60 ? "#F97316" : "#FBBF24" }}>{r.risk_score}</span> },
              { key: "confidence", label: "Conf", render: (r) => r.confidence + "%" },
              { key: "exposure_lakh", label: "Exposure ₹L", render: (r) => r.exposure_lakh },
              { key: "primary_reason", label: "Primary Reason" },
              { key: "sla_days_left", label: "SLA", render: (r) => <span style={{ color: r.sla_days_left < 0 ? "#EF4444" : r.sla_days_left < 5 ? "#FBBF24" : "#10B981" }}>{r.sla_days_left}d</span> },
              { key: "status", label: "Status", render: (r) => <Badge status={r.status} /> },
            ]} rows={cases || []} />
          </div>
        </Panel>
      )}

      {tab === "assurance" && (
        <div className="grid lg:grid-cols-2 gap-4 fade-up">
          <Funnel
            testid="recovery-funnel"
            title="Recovery tracking"
            subtitle={`${recovery?.disclaimer || ""} · Confirmed ${recovery?.confirmed_cases ?? "—"} · ₹${recovery?.exposure_lakh ?? "—"} L exposure`}
            ariaLabel="Recovery pipeline funnel"
            rows={recovery?.pipeline || []}
            nameKey="stage"
            valueKey="count"
            table={{
              rowKey: "stage",
              rows: recovery?.pipeline || [],
              columns: [
                { key: "stage", label: "Stage" },
                { key: "count", label: "Count" },
              ],
            }}
          />
          <Panel title="Rule catalogue" subtitle="Human-editable flags">
            <DataTable rowKey="id" rows={rules?.rules || []} columns={[
              { key: "id", label: "ID" },
              { key: "name", label: "Rule" },
              { key: "severity", label: "Severity", render: (r) => <Badge status={r.severity} /> },
            ]} />
          </Panel>
        </div>
      )}

      {detail && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4" onClick={() => setDetail(null)}>
          <div className="panel p-6 max-w-lg w-full" onClick={(e) => e.stopPropagation()}>
            <h3 className="font-head font-semibold mb-2">Case explainability</h3>
            <p className="text-xs text-[var(--med)] mb-3">{detail.disclaimer}</p>
            <div className="text-sm space-y-1 mb-3">
              {(detail.explainability?.feature_weights || []).map((f) => (
                <div key={f.feature} className="flex justify-between"><span>{f.feature}</span><span>{Math.round(f.weight * 100)}%</span></div>
              ))}
            </div>
            <div className="text-xs text-[var(--text-3)]">Model: {detail.explainability?.model_version}</div>
            <button className="btn-primary mt-4 px-4 py-2 text-sm" onClick={() => setDetail(null)}>Close</button>
          </div>
        </div>
      )}
    </div>
  );
}
