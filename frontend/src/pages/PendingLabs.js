import React, { useEffect, useState } from "react";
import api from "../lib/api";
import { PageHeader, Panel, Loader, Badge, TabNav, DataTable } from "../components/kit";

const TABS = [
  { id: "exec", label: "Executive+" },
  { id: "forecast", label: "Forecast+" },
  { id: "risk", label: "Risk / Fraud+" },
  { id: "office", label: "Office / Refund+" },
  { id: "citizen", label: "Citizen / ASR+" },
  { id: "copilot", label: "Copilot+" },
  { id: "gov", label: "Data / Gov" },
];

export default function PendingLabs() {
  const [tab, setTab] = useState("exec");
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");

  const load = async (t = tab) => {
    setData(null);
    try {
      if (t === "exec") {
        const [targets, ticker, treemap, compare, overlays] = await Promise.all([
          api.get("/mods/executive/targets"),
          api.get("/mods/executive/ticker"),
          api.get("/mods/executive/treemap"),
          api.get("/mods/executive/compare"),
          api.get("/mods/executive/context-overlays"),
        ]);
        setData({ targets: targets.data, ticker: ticker.data, treemap: treemap.data, compare: compare.data, overlays: overlays.data });
      } else if (t === "forecast") {
        const [s, a, g, c] = await Promise.all([
          api.get("/mods/forecast/seasonality"),
          api.get("/mods/forecast/attributions"),
          api.get("/mods/forecast/gap-closure"),
          api.get("/mods/forecast/consensus"),
        ]);
        setData({ seasonality: s.data, attributions: a.data, gap: g.data, consensus: c.data });
      } else if (t === "risk") {
        const [d, o, w, ty, inv] = await Promise.all([
          api.get("/mods/risk/detectors"),
          api.get("/mods/risk/outcomes"),
          api.get("/mods/risk/watchlist"),
          api.get("/mods/fraud/typologies"),
          api.get("/mods/fraud/investigation/N1"),
        ]);
        setData({ detectors: d.data, outcomes: o.data, watch: w.data, typologies: ty.data, board: inv.data });
      } else if (t === "office") {
        const [th, hm, geo, age, par] = await Promise.all([
          api.get("/mods/office/throughput"),
          api.get("/mods/office/heatmap"),
          api.get("/mods/office/geo-access"),
          api.get("/mods/refund/ageing"),
          api.get("/mods/refund/pareto"),
        ]);
        setData({ throughput: th.data, heatmap: hm.data, geo: geo.data, ageing: age.data, pareto: par.data });
      } else if (t === "citizen") {
        const [j, csat, parcels, comps, neut] = await Promise.all([
          api.get("/mods/citizen/journey-events"),
          api.get("/mods/citizen/csat"),
          api.get("/mods/asr/parcels"),
          api.get("/mods/asr/comps"),
          api.get("/mods/asr/revenue-neutral"),
        ]);
        setData({ journey: j.data, csat: csat.data, parcels: parcels.data, comps: comps.data, neutral: neut.data });
      } else if (t === "copilot") {
        const [cross, lb, budget, tpl, narr] = await Promise.all([
          api.get("/mods/copilot/cross-module"),
          api.get("/mods/copilot/leaderboard"),
          api.get("/mods/copilot/budget"),
          api.get("/mods/copilot/templates"),
          api.get("/mods/copilot/anomaly-narration"),
        ]);
        setData({ cross: cross.data, leaderboard: lb.data, budget: budget.data, templates: tpl.data, narr: narr.data });
      } else {
        const [ret, drift, codes, bias, health] = await Promise.all([
          api.get("/gov/retention"),
          api.get("/gov/schema-drift/isarita"),
          api.get("/gov/reason-codes"),
          api.get("/gov/bias-metrics"),
          api.get("/pending/integrations/health"),
        ]);
        setData({ retention: ret.data, drift: drift.data, codes: codes.data, bias: bias.data, health: health.data });
      }
    } catch (e) {
      setMsg(e.response?.data?.detail || e.message);
      setData({});
    }
  };

  useEffect(() => { load(tab); }, [tab]);

  return (
    <div>
      <PageHeader testid="labs-header" title="Capability Labs (236 Track)"
        subtitle="Sandbox product surfaces for remaining roadmap items — Executive through ASR, Copilot, data & governance." />
      {msg && <div className="text-sm text-[var(--crit)] mb-2">{msg}</div>}
      <TabNav tabs={TABS} active={tab} onChange={setTab} />
      {!data ? <Loader label="Loading labs…" /> : (
        <div className="grid gap-4 mt-2">
          {tab === "exec" && (
            <>
              <Panel title="Live ticker"><ul className="text-sm space-y-1">{(data.ticker?.events || []).map((e, i) => <li key={i}>{e.text}</li>)}</ul></Panel>
              <Panel title="Period compare"><pre className="text-xs overflow-auto">{JSON.stringify(data.compare, null, 2)}</pre></Panel>
              <Panel title="Targets"><DataTable rowKey="district" rows={data.targets?.annual || []} columns={[
                { key: "district", label: "District" }, { key: "target", label: "Target" }, { key: "actual", label: "Actual" }, { key: "pct", label: "%" },
              ]} /></Panel>
              <Panel title="Context overlays"><pre className="text-xs">{JSON.stringify(data.overlays, null, 2)}</pre></Panel>
            </>
          )}
          {tab === "forecast" && (
            <>
              <Panel title="Consensus blend"><pre className="text-xs">{JSON.stringify(data.consensus, null, 2)}</pre></Panel>
              <Panel title="Gap-closure recommendations"><DataTable rowKey="action" rows={data.gap?.recommendations || []} columns={[
                { key: "action", label: "Action" }, { key: "impact_cr", label: "Impact Cr" },
              ]} /></Panel>
              <Panel title="Feature attributions"><DataTable rowKey="name" rows={data.attributions?.features || []} columns={[
                { key: "name", label: "Feature" }, { key: "weight", label: "Weight" },
              ]} /></Panel>
            </>
          )}
          {tab === "risk" && (
            <>
              <Panel title="Detectors"><DataTable rowKey="id" rows={data.detectors?.detectors || []} columns={[
                { key: "label", label: "Detector" }, { key: "hits", label: "Hits" },
              ]} /></Panel>
              <Panel title="Fraud typologies"><DataTable rowKey="id" rows={data.typologies?.patterns || []} columns={[
                { key: "label", label: "Pattern" }, { key: "networks", label: "Networks" },
              ]} /></Panel>
              <Panel title="Investigation board"><pre className="text-xs">{JSON.stringify(data.board, null, 2)}</pre></Panel>
            </>
          )}
          {tab === "office" && (
            <>
              <Panel title="Throughput"><DataTable rowKey="sro" rows={data.throughput?.counters || []} columns={[
                { key: "sro", label: "SRO" }, { key: "per_hour", label: "/hr" }, { key: "wait_min", label: "Wait" }, { key: "no_show_pct", label: "No-show %" },
              ]} /></Panel>
              <Panel title="Refund ageing"><DataTable rowKey="bucket" rows={data.ageing?.buckets || []} columns={[
                { key: "bucket", label: "Bucket" }, { key: "count", label: "Count" }, { key: "amount_lakh", label: "₹L" },
              ]} /></Panel>
              <Panel title="Geo access"><pre className="text-xs">{JSON.stringify(data.geo, null, 2)}</pre></Panel>
            </>
          )}
          {tab === "citizen" && (
            <>
              <Panel title="Journey funnel"><DataTable rowKey="step" rows={data.journey?.events || []} columns={[
                { key: "step", label: "Step" }, { key: "count", label: "Count" },
              ]} /></Panel>
              <Panel title="CSAT / NPS"><div className="text-sm">NPS {data.csat?.nps} · CSAT {data.csat?.csat}</div></Panel>
              <Panel title="ASR parcels (sandbox GIS)"><Badge status="On Track">{data.parcels?.mode}</Badge>
                <div className="text-xs mt-2">{data.parcels?.features?.length || 0} features · zone {data.parcels?.zone}</div>
              </Panel>
              <Panel title="Revenue-neutral optimiser"><pre className="text-xs">{JSON.stringify(data.neutral, null, 2)}</pre></Panel>
            </>
          )}
          {tab === "copilot" && (
            <>
              <Panel title="Anomaly narration"><p className="text-sm">{data.narr?.narrative}</p></Panel>
              <Panel title="Cross-module insights"><DataTable rowKey="text" rows={data.cross?.insights || []} columns={[
                { key: "from", label: "From" }, { key: "to", label: "To" }, { key: "text", label: "Insight" },
              ]} /></Panel>
              <Panel title="Budget"><div className="text-sm">{data.budget?.used}/{data.budget?.limit} used</div></Panel>
              <Panel title="Actions">
                <button className="btn-primary text-xs px-3 py-1.5 mr-2" onClick={async () => {
                  const { data: r } = await api.post("/mods/copilot/nl-chart", { prompt: "top districts by revenue" });
                  setMsg(`Chart: ${r.spec?.title}`);
                }}>NL → Chart</button>
                <button className="btn-ghost text-xs px-3 py-1.5 mr-2" onClick={async () => {
                  const { data: r } = await api.post("/mods/copilot/scheduled-report");
                  setMsg(`Digest ${r.id}`);
                }}>Weekly AI digest</button>
                <button className="btn-ghost text-xs px-3 py-1.5" onClick={async () => {
                  const { data: r } = await api.post("/mods/copilot/rag?q=undervaluation");
                  setMsg(r.answer);
                }}>RAG circulars</button>
              </Panel>
            </>
          )}
          {tab === "gov" && (
            <>
              <Panel title="Integration health (Track 2)">
                <div className="grid sm:grid-cols-3 gap-2 text-sm">
                  {Object.entries(data.health?.integrations || {}).map(([k, v]) => (
                    <div key={k} className="panel p-2 flex justify-between"><span>{k}</span><Badge status={v === "live" ? "On Track" : "Pending"}>{v}</Badge></div>
                  ))}
                </div>
              </Panel>
              <Panel title="Schema drift"><pre className="text-xs">{JSON.stringify(data.drift, null, 2)}</pre></Panel>
              <Panel title="Reason codes"><DataTable rowKey="code" rows={data.codes?.codes || []} columns={[
                { key: "code", label: "Code" }, { key: "label", label: "Label" }, { key: "legal_ref", label: "Legal ref" },
              ]} /></Panel>
              <Panel title="Actions">
                <button className="btn-primary text-xs px-3 py-1.5 mr-2" onClick={async () => {
                  await api.post("/gov/ingest/stream/push", { source: "isarita", payload: { id: `X-${Date.now()}`, district: "Pune", value: 1 } });
                  setMsg("Stream event processed");
                }}>Push stream event</button>
                <button className="btn-ghost text-xs px-3 py-1.5" onClick={async () => {
                  await api.post("/gov/broadcast", { title: "HQ notice", body: "Sandbox broadcast" });
                  setMsg("Broadcast sent");
                }}>HQ broadcast</button>
              </Panel>
            </>
          )}
        </div>
      )}
    </div>
  );
}
