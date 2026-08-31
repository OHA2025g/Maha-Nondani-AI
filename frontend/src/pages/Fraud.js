import React, { useState } from "react";
import api from "../lib/api";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";
import NetworkGraph from "../components/NetworkGraph";
import { useMetricHref } from "../lib/metricLinks";
import RankedBar from "@/components/viz/RankedBar";
import Timeline from "@/components/viz/Timeline";
import CatBar from "@/components/viz/CatBar";
import TrendChart from "@/components/viz/TrendChart";

const TABS = [
  { id: "overview", label: "Executive Overview" },
  { id: "networks", label: "Top Networks" },
  { id: "explorer", label: "Network Explorer" },
  { id: "entity", label: "Entity 360" },
];

export default function Fraud() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/fraud/overview");
  const [tab, setTab] = useState("overview");
  const [net, setNet] = useState(null);
  const [netBusy, setNetBusy] = useState(false);
  const [entity, setEntity] = useState(null);

  const openNetwork = async (n) => {
    setTab("explorer"); setNetBusy(true); setNet(null);
    try { const { data: d } = await api.get(`/fraud/network/${n.network_id}`); setNet(d); }
    finally { setNetBusy(false); }
  };

  const loadEntity = async (id = "PARTY-001") => {
    const { data: d } = await api.get(`/wave/fraud/entity/${id}`);
    setEntity(d); setTab("entity");
  };

  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  return (
    <div>
      <PageHeader testid="fraud-header" title="Fraud & Collusion Network Analytics"
        subtitle="Detect organised, repeated patterns across registrations that cannot be found by examining transactions in isolation."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="fd-leads" label="Active Network Leads" value={fmtNum(k.active_leads)} sub="under review" accent={CHART.primary} href={metricHref("NW-01")} />
        <KpiCard testid="fd-critical" label="Critical Networks" value={fmtNum(k.critical)} sub="highest severity" accent={CHART.red} href={metricHref("NW-02")} />
        <KpiCard testid="fd-cross" label="Cross-District" value={fmtNum(k.cross_district)} sub="multi-jurisdiction" accent={CHART.saffron} href={metricHref("NW-05")} />
        <KpiCard testid="fd-exposure" label="Potential Exposure" value={"₹" + k.exposure_cr + " Cr"} sub="revenue at risk" accent={CHART.gold} href={metricHref("NW-07")} />
        <KpiCard testid="fd-parties" label="Parties Connected" value={fmtNum(k.parties_connected)} sub="in graph" href={metricHref("NW-03")} />
        <KpiCard testid="fd-props" label="Properties Connected" value={fmtNum(k.properties_connected)} sub="in graph" accent={CHART.teal} href={metricHref("NW-03")} />
        <KpiCard testid="fd-conv" label="Conversion Rate" value={fmtPct(k.conversion_rate)} sub="leads → cases" trend={3.5} accent={CHART.green} href={metricHref("NW-08")} />
        <KpiCard testid="fd-fnr" label="False-Network Rate" value={fmtPct(k.false_network_rate)} sub="lower is better" trend={-2.1} href={metricHref("NW-06")} />
      </div>

      <InsightPack module="fraud" data={data} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="fraud-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="fraud-map" className="lg:col-span-2" title="Network Risk Map" subtitle="Detected fraud/collusion networks per district">
            <MaharashtraMap
              variant="choropleth"
              points={data.heat}
              valueKey="networks"
              unit=""
              scale={[[0, "#DBEAFE"], [1, "#FBBF24"], [2, "#F97316"], [3, "#EF4444"]]}
            />
          </Panel>
          <CatBar
            testid="fraud-drivers"
            title="Risk Driver Composition"
            subtitle="Contribution to network risk"
            ariaLabel="Fraud risk drivers"
            rows={data.drivers}
            nameKey="name"
            valueKey="value"
            layout="vertical"
            height={340}
            yAxisWidth={130}
          />
          <TrendChart
            testid="fraud-trend"
            className="lg:col-span-3"
            title="Leads vs Confirmed Trend"
            subtitle="Monthly detection & confirmation"
            ariaLabel="Leads versus confirmed trend"
            rows={data.trend}
            xKey="month"
            height={260}
            series={[
              { key: "leads", type: "line", name: "Leads" },
              { key: "confirmed", type: "line", name: "Confirmed" },
            ]}
          />
        </div>
      )}

      {tab === "networks" && (
        <Panel testid="top-networks" title="Top Suspicious Networks" subtitle="Click a network to open the graph explorer" className="fade-up">
          <RankedBar
            framed={false}
            testid="networks-risk-summary"
            ariaLabel="Top networks by risk score"
            rows={(data.top_networks || []).slice(0, 8).map((r) => ({
              name: r.name || r.network_id, value: r.risk_score,
            }))}
          />
          <div className="mt-4">
            <DataTable testid="networks-table" rowKey="network_id" onRow={openNetwork} columns={[
              { key: "network_id", label: "Network" },
              { key: "name", label: "Name" },
              { key: "district", label: "District" },
              { key: "severity", label: "Severity", render: (r) => <Badge status={r.severity} /> },
              { key: "risk_score", label: "Risk", render: (r) => <span className="font-bold" style={{ color: r.risk_score >= 80 ? "#EF4444" : "#F97316" }}>{r.risk_score}</span> },
              { key: "parties", label: "Parties" },
              { key: "properties", label: "Props" },
              { key: "exposure_lakh", label: "Exposure ₹L", render: (r) => fmtNum(r.exposure_lakh) },
              { key: "status", label: "Status", render: (r) => <Badge status={r.status} /> },
            ]} rows={data.top_networks} />
          </div>
        </Panel>
      )}

      {tab === "explorer" && (
        <div className="fade-up">
          {netBusy && <Loader label="Building network graph…" />}
          {!netBusy && !net && (
            <Panel testid="explorer-empty"><div className="text-sm text-[var(--text-3)] py-16 text-center">Select a network from the <button className="text-[var(--primary)]" onClick={() => setTab("networks")}>Top Networks</button> tab to explore its graph.</div></Panel>
          )}
          {net && (
            <>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-4">
                <div className="panel p-3"><div className="label-xs">Network</div><div className="font-mono font-bold text-[var(--text)] text-sm mt-1">{net.network_id}</div></div>
                <div className="panel p-3"><div className="label-xs">Risk</div><div className="font-mono font-bold text-sm mt-1" style={{ color: "#EF4444" }}>{net.risk_score}</div></div>
                <div className="panel p-3"><div className="label-xs">Severity</div><div className="mt-1"><Badge status={net.severity} /></div></div>
                <div className="panel p-3"><div className="label-xs">Cycles</div><div className="font-mono font-bold text-[var(--text)] text-sm mt-1">{net.cycle_count}</div></div>
                <div className="panel p-3"><div className="label-xs">Exposure</div><div className="font-mono font-bold text-[var(--gold)] text-sm mt-1">₹{fmtNum(net.exposure_lakh)}L</div></div>
              </div>
              <Panel testid="network-explorer" title={net.name} subtitle="Interactive syndicate graph — click any node for its risk profile · Flag ≠ finding">
                <NetworkGraph nodes={net.nodes} edges={net.edges} />
                <div className="mt-3 flex gap-2">
                  <button className="btn-ghost text-xs px-3 py-1.5" onClick={() => loadEntity(net.nodes?.[0]?.id || "PARTY-001")}>Entity 360</button>
                  <button className="btn-primary text-xs px-3 py-1.5" onClick={() => api.post(`/wave/fraud/refer/${net.network_id}`)}>Refer to enforcement</button>
                </div>
              </Panel>
            </>
          )}
        </div>
      )}

      {tab === "entity" && (
        <Panel title="Entity 360" subtitle={entity?.disclaimer || "Load from network explorer"}>
          {!entity && <button className="btn-primary text-xs px-3 py-1.5" onClick={() => loadEntity()}>Load sample entity</button>}
          {entity && (
            <div className="text-sm space-y-2">
              <div>ID: {entity.entity_id} · Risk {entity.risk_score}</div>
              <div>Networks: {entity.linked_networks} · Properties: {entity.properties} · Txns: {entity.transactions}</div>
              <Timeline
                testid="entity-timeline"
                title="Entity timeline"
                ariaLabel="Entity event timeline"
                rows={(entity.timeline || []).map((e) => ({
                  date: e.ts, name: e.event, event: e.event, ts: e.ts,
                }))}
                dateKey="date"
                nameKey="name"
                table={{
                  rowKey: "ts",
                  rows: entity.timeline || [],
                  columns: [
                    { key: "ts", label: "When" },
                    { key: "event", label: "Event" },
                  ],
                }}
              />
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
