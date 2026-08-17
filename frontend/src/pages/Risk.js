import React, { useState } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell, Legend,
} from "recharts";
import useFetch from "../lib/useFetch";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART, tooltipStyle } from "../components/kit";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";

const TABS = [
  { id: "overview", label: "Risk Overview" },
  { id: "leakage", label: "Leakage Analytics" },
  { id: "queue", label: "Officer Review Queue" },
  { id: "assurance", label: "Explainability & Recovery" },
];

function FunnelBars({ data }) {
  const max = Math.max(...data.map((d) => d.count));
  return (
    <div className="space-y-2">
      {data.map((s, i) => (
        <div key={i} data-testid={`funnel-${i}`}>
          <div className="flex justify-between text-xs text-[var(--text-2)] mb-1"><span>{s.stage}</span><span className="font-mono text-[var(--text)]">{fmtNum(s.count)}</span></div>
          <div className="h-6 rounded-md bg-[var(--surface)] overflow-hidden">
            <div className="h-full rounded-md flex items-center" style={{ width: `${Math.max((s.count / max) * 100, 4)}%`, background: `linear-gradient(90deg, ${CHART.series[i % 7]}, ${CHART.series[i % 7]}bb)` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function Risk() {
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
        <KpiCard testid="rk-screened" label="Transactions Screened" value={fmtNum(k.screened)} sub="this cycle" accent={CHART.primary} />
        <KpiCard testid="rk-highrisk" label="High-Risk Cases" value={fmtNum(k.high_risk_cases)} sub="score ≥ 80" trend={8.2} accent={CHART.red} />
        <KpiCard testid="rk-exposure" label="Reviewable Exposure" value={"₹" + k.reviewable_exposure_cr + " Cr"} sub="indicative" accent={CHART.gold} />
        <KpiCard testid="rk-precision" label="High-Risk Precision" value={fmtPct(k.high_risk_precision)} sub="model quality" trend={2.1} accent={CHART.green} />
        <KpiCard testid="rk-review" label="Avg Review Time" value={k.avg_review_days + " d"} sub="per case" trend={-4.0} />
        <KpiCard testid="rk-fp" label="False-Positive Rate" value={fmtPct(k.false_positive_rate)} sub="lower is better" trend={-1.8} accent={CHART.saffron} />
        <KpiCard testid="rk-confirmed" label="Confirmed Cases" value={fmtNum(k.confirmed_cases)} sub="leakage verified" accent={CHART.red} />
        <KpiCard testid="rk-queue" label="Review Queue" value={fmtNum(cases?.length || 0)} sub="pending officers" accent={CHART.primary} />
      </div>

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
          <Panel testid="risk-histogram" title="Risk Score Distribution" subtitle="Case count by score bucket">
            <ResponsiveContainer width="100%" height={340}>
              <BarChart data={data.histogram} margin={{ left: -15, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="bucket" stroke={CHART.axis} fontSize={9} tickLine={false} angle={-40} textAnchor="end" height={50} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" radius={[5, 5, 0, 0]}>
                  {data.histogram.map((d, i) => <Cell key={i} fill={i >= 8 ? CHART.red : i >= 6 ? CHART.saffron : i >= 4 ? CHART.gold : CHART.green} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Panel>
        </div>
      )}

      {tab === "leakage" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Panel testid="leakage-waterfall" title="Revenue Leakage Breakdown" subtitle="Indicative exposure by mechanism · ₹ Lakh">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.leakage} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid stroke={CHART.grid} horizontal={false} />
                <XAxis type="number" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis type="category" dataKey="name" stroke={CHART.axis} fontSize={11} width={120} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="value" radius={[0, 6, 6, 0]}>
                  {data.leakage.map((d, i) => <Cell key={i} fill={CHART.series[i % 7]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="risk-pareto" title="Risk Reason Pareto" subtitle="Most frequent flag reasons">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.pareto} margin={{ left: -15, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="reason" stroke={CHART.axis} fontSize={9} tickLine={false} angle={-30} textAnchor="end" height={80} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" fill={CHART.gold} radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="risk-funnel" className="lg:col-span-2" title="Risk Prioritisation Funnel" subtitle="From screening to confirmed leakage">
            <FunnelBars data={data.funnel} />
          </Panel>
        </div>
      )}

      {tab === "queue" && (
        <Panel testid="review-queue" title="Officer Review Queue" subtitle="Prioritised by risk score · click row for explainability · Flag ≠ finding" className="fade-up">
          <div className="max-h-[540px] overflow-y-auto scroll-thin">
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
          <Panel title="Recovery tracking" subtitle={recovery?.disclaimer}>
            <div className="text-sm space-y-2 mb-3">
              <div>Confirmed: {recovery?.confirmed_cases}</div>
              <div>Exposure: ₹{recovery?.exposure_lakh} L · Recovered: ₹{recovery?.recovered_lakh} L</div>
            </div>
            <DataTable rowKey="stage" rows={recovery?.pipeline || []} columns={[
              { key: "stage", label: "Stage" },
              { key: "count", label: "Count" },
            ]} />
          </Panel>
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
