import React, { useState } from "react";
import useFetch from "../lib/useFetch";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";
import { useMetricHref } from "../lib/metricLinks";
import Histogram from "@/components/viz/Histogram";
import TrendChart from "@/components/viz/TrendChart";
import Funnel from "@/components/viz/Funnel";
import Donut from "@/components/viz/Donut";

const TABS = [
  { id: "overview", label: "Command Centre" },
  { id: "financial", label: "Financial Funnel" },
  { id: "cases", label: "Case Register" },
  { id: "workspace", label: "SLA Workspace" },
];

export default function Refund() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/refund/overview");
  const { data: cases } = useFetch("/refund/cases");
  const [tab, setTab] = useState("overview");
  const [ws, setWs] = useState(null);
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  return (
    <div>
      <PageHeader testid="refund-header" title="Refund & Adjudication Analytics"
        subtitle="End-to-end visibility into pendency, ageing, SLA-breach risk and the refund financial funnel."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="rf-pending" label="Pending Cases" value={fmtNum(k.pending_cases)} sub="open" accent={CHART.primary} href={metricHref("PEN-07")} />
        <KpiCard testid="rf-amount" label="Pending Amount" value={"₹" + k.pending_amount_cr + " Cr"} sub="blocked funds" accent={CHART.gold} href={metricHref("PEN-07")} />
        <KpiCard testid="rf-sla" label="SLA Compliance" value={fmtPct(k.sla_compliance)} sub="within SLA" trend={-2.4} accent={CHART.green} href={metricHref("SRV-03")} />
        <KpiCard testid="rf-90" label=">90 Days" value={fmtNum(k.over_90_days)} sub="aged cases" accent={CHART.red} href={metricHref("PEN-08")} />
        <KpiCard testid="rf-disposal" label="Avg Disposal" value={k.avg_disposal_days + " d"} sub="turnaround" trend={-3.1} href={metricHref("PEN-04")} />
        <KpiCard testid="rf-unpaid" label="Approved Unpaid" value={"₹" + k.approved_unpaid_cr + " Cr"} sub="awaiting payment" accent={CHART.saffron} href={metricHref("PEN-07")} />
        <KpiCard testid="rf-breach" label="Breach Rate" value={fmtPct(k.breach_rate)} sub="SLA breached" accent={CHART.red} href={metricHref("PEN-10")} />
        <KpiCard testid="rf-total" label="Case Register" value={fmtNum(cases?.length || 0)} sub="all statuses" accent={CHART.primary} href={metricHref("PEN-07")} />
      </div>

      <InsightPack module="refund" data={data} extra={{ cases: cases || [] }} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="refund-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="pendency-map" className="lg:col-span-2" title="Pendency Map" subtitle="Pending refund/adjudication cases by district">
            <MaharashtraMap
              variant="choropleth"
              points={data.pendency_map}
              valueKey="pending"
              unit=""
              scale={[[0, "#DBEAFE"], [2, "#FBBF24"], [4, "#F97316"], [6, "#EF4444"]]}
            />
          </Panel>
          <Histogram
            testid="ageing-stack"
            title="Ageing Distribution"
            subtitle="Pending cases by age bucket"
            ariaLabel="Pending refund ageing buckets"
            rows={data.ageing}
            height={340}
            maxCategories={8}
          />
          <TrendChart
            testid="disposal-trend"
            className="lg:col-span-3"
            title="Applications vs Disposal Trend"
            subtitle="Monthly intake and clearance"
            ariaLabel="Applications versus disposal trend"
            rows={data.trend}
            xKey="month"
            height={260}
            series={[
              { key: "received", type: "line", name: "Received" },
              { key: "disposed", type: "line", name: "Disposed" },
            ]}
          />
        </div>
      )}

      {tab === "financial" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Funnel
            testid="refund-funnel"
            title="Refund Process Funnel"
            subtitle="Cases by processing stage"
            ariaLabel="Refund process funnel"
            stages={data.funnel}
            nameKey="stage"
            valueKey="count"
            height={320}
          />
          <Donut
            testid="sla-distribution"
            title="SLA Risk Distribution"
            subtitle="Cases by SLA status"
            ariaLabel="SLA risk distribution"
            rows={data.sla_dist}
            nameKey="status"
            valueKey="count"
            height={320}
          />
        </div>
      )}

      {tab === "cases" && (
        <Panel testid="case-register" title="Refund & Adjudication Case Register" subtitle="Sorted by ageing · click for workspace" className="fade-up">
          <Histogram
            framed={false}
            testid="refund-age-hist"
            ariaLabel="Refund case ageing histogram"
            rows={(() => {
              const buckets = { "0-30": 0, "31-60": 0, "61-90": 0, "90+": 0 };
              (cases || []).forEach((r) => {
                const d = Number(r.age_days) || 0;
                if (d > 90) buckets["90+"] += 1;
                else if (d > 60) buckets["61-90"] += 1;
                else if (d > 30) buckets["31-60"] += 1;
                else buckets["0-30"] += 1;
              });
              return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
            })()}
          />
          <div className="max-h-[540px] overflow-y-auto scroll-thin mt-4">
            <DataTable testid="refund-cases-table" rowKey="id" onRow={async (r) => {
              const id = r.id || r.case_id || r.case_no;
              const { data: d } = await api.get(`/wave/refund/workspace/${encodeURIComponent(id)}`);
              setWs(d); setTab("workspace");
            }} columns={[
              { key: "case_no", label: "Case" }, { key: "district", label: "District" },
              { key: "type", label: "Type" },
              { key: "amount_lakh", label: "Amount ₹L" },
              { key: "age_days", label: "Age", render: (r) => <span style={{ color: r.age_days > 90 ? "#EF4444" : r.age_days > 60 ? "#F97316" : "#94A3B8" }}>{r.age_days}d</span> },
              { key: "stage", label: "Stage" },
              { key: "sla_status", label: "SLA", render: (r) => <Badge status={r.sla_status} /> },
              { key: "status", label: "Status", render: (r) => <Badge status={r.status} /> },
            ]} rows={cases || []} />
          </div>
        </Panel>
      )}

      {tab === "workspace" && (
        <Panel title="Refund case workspace" subtitle={ws ? `Case ${ws.case_no || ws.id}` : "Select a case from the register"}>
          {!ws && <div className="text-sm text-[var(--text-3)]">Open a case from the Case Register tab.</div>}
          {ws && (
            <div className="space-y-3 text-sm">
              <div className="flex gap-2 items-center"><Badge status={ws.sla_status || (ws.sla?.breached ? "Breached" : "On Track")} /> SLA hours left: {ws.sla?.hours_remaining}</div>
              <div>Maker-checker required: {ws.maker_checker?.required ? "Yes" : "No"} · Maker: {ws.maker_checker?.maker || "—"}</div>
              <div>Treasury reconciled: {ws.treasury?.reconciled ? "Yes" : "No"}</div>
              <div>Reason: {ws.reason_analytics?.primary} ({ws.reason_analytics?.theme})</div>
              <button className="btn-primary px-3 py-1.5 text-xs" onClick={() => api.post(`/wave/refund/escalate/${ws.id || ws.case_no}`)}>Escalate SLA</button>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
