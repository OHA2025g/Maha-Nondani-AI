import React, { useState } from "react";
import api from "../lib/api";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";
import { ArrowRight } from "lucide-react";
import { useMetricHref } from "../lib/metricLinks";
import RankedBar from "@/components/viz/RankedBar";
import Donut from "@/components/viz/Donut";
import TrendChart from "@/components/viz/TrendChart";
import ScatterPlot from "@/components/viz/ScatterPlot";

const TABS = [
  { id: "overview", label: "Market Overview" },
  { id: "valuation", label: "Comparable Valuation" },
  { id: "zones", label: "ASR Zone Explorer" },
  { id: "simulator", label: "ASR Simulator" },
  { id: "committee", label: "Proposals & Objections" },
];

export default function Asr() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/asr/overview");
  const { data: zones } = useFetch("/asr/zones");
  const { data: proposals } = useFetch("/wave/asr/proposals");
  const { data: objections } = useFetch("/wave/asr/objections");
  const [tab, setTab] = useState("overview");
  const [sim, setSim] = useState({ zone_code: "", proposed_change_pct: 10 });
  const [simRes, setSimRes] = useState(null);
  const [busy, setBusy] = useState(false);

  const runSim = async () => {
    const code = sim.zone_code || (zones && zones[0]?.zone_code);
    if (!code) return;
    setBusy(true);
    try { const { data: r } = await api.post("/asr/simulate", { ...sim, zone_code: code }); setSimRes(r); }
    finally { setBusy(false); }
  };

  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  return (
    <div>
      <PageHeader testid="asr-header" title="Property Market Intelligence & ASR Decision-Support"
        subtitle="Compare market values with the Annual Statement of Rates, prioritise zone reviews and simulate revenue-neutral ASR revisions."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="as-zones" label="ASR Zones" value={fmtNum(k.total_zones)} sub="monitored" accent={CHART.primary} href={metricHref("AREA-04")} />
        <KpiCard testid="as-div" label="Avg Market Divergence" value={fmtPct(k.avg_divergence)} sub="market vs ASR" accent={CHART.saffron} href={metricHref("ZONE-02")} />
        <KpiCard testid="as-up" label="Revise Up" value={fmtNum(k.revise_up)} sub="under-priced zones" accent={CHART.red} href={metricHref("ZONE-02")} />
        <KpiCard testid="as-down" label="Revise Down" value={fmtNum(k.revise_down)} sub="over-priced zones" accent={CHART.primary} href={metricHref("PEER-03")} />
        <KpiCard testid="as-appr" label="Avg Appreciation" value={fmtPct(k.avg_appreciation)} sub="1-year" trend={k.avg_appreciation} accent={CHART.green} href={metricHref("AREA-04")} />
        <KpiCard testid="as-txn" label="Total Transactions" value={fmtNum(k.total_transactions)} sub="market evidence" href={metricHref("REG-01")} />
        <KpiCard testid="as-conf" label="Avg Confidence" value={fmtPct(k.avg_confidence)} sub="model quality" accent={CHART.gold} href={metricHref("PEER-03")} />
        <KpiCard testid="as-zonecount" label="Zone Register" value={fmtNum(zones?.length || 0)} sub="all zones" accent={CHART.teal} href={metricHref("AREA-04")} />
      </div>

      <InsightPack module="asr" data={data} extra={{ zones: zones || [] }} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="asr-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="alignment-map" className="lg:col-span-2" title="Market-to-ASR Alignment Map" subtitle="Avg market vs ASR divergence % by district">
            <MaharashtraMap
              variant="choropleth"
              points={data.align_map}
              valueKey="divergence"
              unit="%"
              scale={[[-20, "#3B82F6"], [0, "#10B981"], [25, "#FBBF24"], [50, "#EF4444"]]}
            />
          </Panel>
          <TrendChart
            testid="appreciation-trend"
            title="Zonal Growth Index"
            subtitle="12-month price appreciation"
            ariaLabel="Zonal growth index"
            rows={data.appreciation}
            xKey="month"
            height={340}
            series={[{ key: "index", type: "line", name: "Index" }]}
          />
        </div>
      )}

      {tab === "valuation" && (
        <ScatterPlot
          testid="valuation-scatter"
          title="Declared/ASR vs Market Value"
          subtitle="Each point is a zone · higher above line = larger under-valuation"
          ariaLabel="ASR versus market scatter"
          rows={data.scatter}
          xKey="asr"
          yKey="market"
          zKey="transactions"
          nameKey="zone"
          xName="ASR Rate"
          yName="Market Rate"
          height={420}
        />
      )}

      {tab === "zones" && (
        <Panel testid="zone-explorer" title="ASR Zone Explorer" subtitle="Sorted by divergence — review priority" className="fade-up">
          <RankedBar
            framed={false}
            testid="zones-div-summary"
            ariaLabel="Zones by absolute divergence"
            rows={(zones || []).slice(0, 8).map((z) => ({
              name: z.zone_code, value: Math.abs(Number(z.divergence_pct) || 0),
            }))}
          />
          <div className="max-h-[540px] overflow-y-auto scroll-thin mt-4">
            <DataTable testid="zones-table" rowKey="id" columns={[
              { key: "zone_code", label: "Zone" }, { key: "district", label: "District" },
              { key: "current_asr", label: "ASR ₹/m²", render: (r) => fmtNum(r.current_asr) },
              { key: "market_rate", label: "Market ₹/m²", render: (r) => fmtNum(r.market_rate) },
              { key: "divergence_pct", label: "Divergence", render: (r) => <span className="font-bold" style={{ color: r.divergence_pct > 25 ? "#EF4444" : r.divergence_pct < -12 ? "#3B82F6" : "#10B981" }}>{r.divergence_pct}%</span> },
              { key: "appreciation_1y", label: "Appr 1Y", render: (r) => r.appreciation_1y + "%" },
              { key: "confidence", label: "Conf", render: (r) => r.confidence + "%" },
              { key: "recommendation", label: "Recommendation", render: (r) => <Badge status={r.recommendation} /> },
            ]} rows={zones || []} />
          </div>
        </Panel>
      )}

      {tab === "simulator" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="sim-controls" title="ASR Revision Simulator" subtitle="Model a rate revision">
            <label className="label-xs">Select Zone</label>
            <select data-testid="asr-sim-zone" value={sim.zone_code} onChange={(e) => setSim({ ...sim, zone_code: e.target.value })}
              className="input-dark w-full px-3 py-2.5 text-sm mt-1 mb-4">
              {(zones || []).slice(0, 40).map((z) => <option key={z.zone_code} value={z.zone_code}>{z.zone_code} · {z.district}</option>)}
            </select>
            <div className="mb-4">
              <div className="flex justify-between text-sm mb-1"><span className="text-[var(--text-2)]">Proposed ASR Change</span><span className="font-mono font-bold text-[var(--gold)]">{sim.proposed_change_pct > 0 ? "+" : ""}{sim.proposed_change_pct}%</span></div>
              <input type="range" min={-30} max={50} value={sim.proposed_change_pct} data-testid="asr-slider"
                onChange={(e) => setSim({ ...sim, proposed_change_pct: Number(e.target.value) })} className="w-full accent-[var(--primary)]" />
            </div>
            <button onClick={runSim} disabled={busy} data-testid="run-asr-sim" className="btn-primary w-full py-2.5 disabled:opacity-60">{busy ? "Simulating…" : "Simulate Revision"}</button>
          </Panel>
          <Panel testid="sim-result" className="lg:col-span-2" title="Revision Impact" subtitle="Alignment & revenue effect">
            {!simRes ? <div className="text-sm text-[var(--text-3)] py-20 text-center">Select a zone and proposed change to model the revision impact.</div> : (
              <div>
                <div className="flex items-center justify-center gap-5 py-4 flex-wrap">
                  <div className="panel p-4 text-center min-w-[140px]"><div className="label-xs">Current ASR</div><div className="font-mono text-xl font-bold text-[var(--text)] mt-1">₹{fmtNum(simRes.current_asr)}</div></div>
                  <ArrowRight className="text-[var(--gold)]" />
                  <div className="panel p-4 text-center min-w-[140px]"><div className="label-xs">Proposed ASR</div><div className="font-mono text-xl font-bold text-[var(--gold)] mt-1">₹{fmtNum(simRes.proposed_asr)}</div></div>
                  <div className="panel p-4 text-center min-w-[140px]"><div className="label-xs">Market Rate</div><div className="font-mono text-xl font-bold text-[var(--text)] mt-1">₹{fmtNum(simRes.market_rate)}</div></div>
                </div>
                <div className="grid grid-cols-3 gap-3 mt-2">
                  <div className="panel p-3 text-center"><div className="label-xs">Divergence</div><div className="font-mono font-bold mt-1"><span className="text-[var(--text-3)]">{simRes.old_divergence}%</span> → <span style={{ color: simRes.alignment_improved ? "#10B981" : "#EF4444" }}>{simRes.new_divergence}%</span></div></div>
                  <div className="panel p-3 text-center"><div className="label-xs">Revenue Impact</div><div className="font-mono font-bold text-[var(--gold)] mt-1">₹{fmtNum(simRes.revenue_impact_lakh)}L</div></div>
                  <div className="panel p-3 text-center"><div className="label-xs">Txns Affected</div><div className="font-mono font-bold text-[var(--text)] mt-1">{fmtNum(simRes.transactions_affected)}</div></div>
                </div>
                <div className="mt-4 text-center flex flex-col items-center gap-2">
                  <Badge status={simRes.alignment_improved ? "On Track" : "At Risk"}>{simRes.alignment_improved ? "Improves market alignment" : "Reduces market alignment"}</Badge>
                  <button className="btn-ghost text-xs px-3 py-1.5" onClick={() => api.post("/wave/asr/proposals", {
                    zone_code: sim.zone_code || zones?.[0]?.zone_code,
                    proposed_change_pct: sim.proposed_change_pct,
                    rationale: "Committee draft from simulator",
                  }).then(() => setTab("committee"))}>Save as committee proposal</button>
                </div>
              </div>
            )}
          </Panel>
        </div>
      )}

      {tab === "committee" && (
        <div className="grid lg:grid-cols-2 gap-4 fade-up">
          <Panel title="ASR draft proposals" subtitle="Versioned · committee workflow">
            <DataTable rowKey="id" rows={proposals?.proposals || []} columns={[
              { key: "zone_code", label: "Zone" },
              { key: "proposed_change_pct", label: "Δ %" },
              { key: "status", label: "Status" },
              { key: "version", label: "Ver" },
            ]} />
          </Panel>
          <Panel title="Public objections" subtitle="Citizen identifiers redacted">
            <Donut
              framed={false}
              testid="objections-status"
              ariaLabel="Objections by status"
              rows={Object.entries((objections?.objections || []).reduce((acc, o) => {
                const k = o.status || "Unknown";
                acc[k] = (acc[k] || 0) + 1;
                return acc;
              }, {})).map(([name, value]) => ({ name, value }))}
            />
            <div className="mt-4">
            <DataTable rowKey="id" rows={objections?.objections || []} columns={[
              { key: "id", label: "ID" },
              { key: "zone", label: "Zone" },
              { key: "status", label: "Status" },
              { key: "summary", label: "Summary" },
            ]} />
            </div>
          </Panel>
        </div>
      )}
    </div>
  );
}
