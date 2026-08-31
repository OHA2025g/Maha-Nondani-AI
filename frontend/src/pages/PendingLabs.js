import React, { useEffect, useState } from "react";
import api from "../lib/api";
import { PageHeader, Panel, Loader, Badge, TabNav, DataTable } from "../components/kit";
import InsightPack from "../components/InsightPack";
import RankedBar from "@/components/viz/RankedBar";
import Bullet from "@/components/viz/Bullet";
import Funnel from "@/components/viz/Funnel";
import Treemap from "@/components/viz/Treemap";
import Pareto from "@/components/viz/Pareto";
import MatrixHeatmap from "@/components/viz/MatrixHeatmap";
import CatBar from "@/components/viz/CatBar";
import TrendChart from "@/components/viz/TrendChart";

const TABS = [
  { id: "exec", label: "Executive+" },
  { id: "forecast", label: "Forecast+" },
  { id: "risk", label: "Risk / Fraud+" },
  { id: "office", label: "Office / Refund+" },
  { id: "citizen", label: "Citizen / ASR+" },
  { id: "copilot", label: "Copilot+" },
  { id: "gov", label: "Data / Gov" },
];

const SANDBOX = <Badge status="Pending">sandbox</Badge>;

/** Flatten a plain object into DataTable rows (no JSON dumps). */
function objectRows(obj, keyLabel = "key") {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return [];
  return Object.entries(obj).map(([k, v]) => ({
    [keyLabel]: k,
    value: Array.isArray(v) ? `${v.length} items` : (v && typeof v === "object" ? Object.keys(v).join(", ") : String(v ?? "—")),
  }));
}

function TargetsBar({ rows }) {
  const data = Array.isArray(rows) ? rows : [];
  return (
    <CatBar
      title="Targets — actual vs target"
      subtitle="Sandbox /mods/executive/targets"
      testid="labs-targets-bar"
      ariaLabel="Targets bar chart"
      rows={data.slice(0, 12)}
      nameKey="district"
      height={260}
      bars={[
        { key: "target", name: "Target" },
        { key: "actual", name: "Actual" },
      ]}
      table={{
        columns: [
          { key: "district", label: "District" },
          { key: "target", label: "Target" },
          { key: "actual", label: "Actual" },
          { key: "pct", label: "%" },
        ],
        rows: data.map((r) => ({ ...r, id: r.district })),
        rowKey: "id",
      }}
    />
  );
}

function SeasonalityLine({ months }) {
  const data = (months || []).map((r) => ({ name: `M${r.m}`, value: r.seasonal, ...r }));
  return (
    <TrendChart
      title="Seasonality index"
      subtitle="Sandbox /mods/forecast/seasonality · zero baseline"
      testid="labs-seasonality"
      ariaLabel="Seasonality line chart"
      rows={data}
      xKey="name"
      valueKey="value"
      height={240}
      referenceY={0}
      table={{
        columns: [{ key: "name", label: "Month" }, { key: "value", label: "Index" }],
        rows: data.map((r) => ({ ...r, id: r.name })),
        rowKey: "id",
      }}
    />
  );
}

function ThroughputBar({ rows }) {
  const data = Array.isArray(rows) ? rows : [];
  return (
    <CatBar
      title="Throughput"
      subtitle="Sandbox /mods/office/throughput"
      testid="labs-throughput"
      ariaLabel="Throughput by SRO"
      rows={data}
      nameKey="sro"
      valueKey="per_hour"
      height={220}
      table={{
        columns: [
          { key: "sro", label: "SRO" },
          { key: "per_hour", label: "/hr" },
          { key: "wait_min", label: "Wait" },
          { key: "no_show_pct", label: "No-show %" },
        ],
        rows: data.map((r) => ({ ...r, id: r.sro })),
        rowKey: "id",
      }}
    />
  );
}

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

  useEffect(() => { load(tab); }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const compareRows = objectRows(data?.compare);
  const overlayRows = objectRows(data?.overlays);
  const consensusRows = objectRows(data?.consensus);
  const boardRows = Array.isArray(data?.board?.nodes)
    ? data.board.nodes.map((n, i) => ({ id: n.id || `n-${i}`, label: n.label || n.name || n.id, type: n.type || "—", risk: n.risk ?? "—" }))
    : Array.isArray(data?.board?.cards)
      ? data.board.cards.map((c, i) => ({ id: `c-${i}`, label: c.title, type: c.col || "—", risk: "—" }))
      : objectRows(data?.board);
  const geoRows = Array.isArray(data?.geo?.districts)
    ? data.geo.districts
    : objectRows(data?.geo);
  const neutralRows = objectRows(data?.neutral);
  const driftRows = objectRows(data?.drift);

  const targetRows = data?.targets?.annual || [];
  const bulletRows = targetRows.slice(0, 8).map((r) => ({
    name: r.district,
    value: Number(r.actual) || 0,
    target: Number(r.target) || 0,
    bandLow: (Number(r.target) || 0) * 0.8,
    bandHigh: Number(r.target) || 0,
  }));

  const ageing = data?.ageing?.buckets || [];
  const heatmapCells = (data?.heatmap?.cells || []).map((c) => ({
    row: `D${c.day}`,
    col: `${c.hour}h`,
    value: c.load,
    ...c,
  }));

  return (
    <div>
      <PageHeader
        testid="labs-header"
        title="Capability Labs (236 Track)"
        subtitle="Sandbox product surfaces for remaining roadmap items — Executive through ASR, Copilot, data & governance."
      />
      {msg && <div className="text-sm text-[var(--crit)] mb-2">{msg}</div>}
      {data && <InsightPack module="labs" data={data} />}
      <TabNav tabs={TABS} active={tab} onChange={setTab} />
      {!data ? <Loader label="Loading labs…" /> : (
        <div className="grid gap-4 mt-2">
          {tab === "exec" && (
            <>
              <Panel title="Live ticker" actions={SANDBOX}>
                <ul className="text-sm space-y-1">{(data.ticker?.events || []).map((e, i) => <li key={i}>{e.text}</li>)}</ul>
              </Panel>
              <Panel title="Period compare" actions={SANDBOX}>
                <DataTable rowKey="key" rows={compareRows} columns={[
                  { key: "key", label: "Field" }, { key: "value", label: "Value" },
                ]} />
              </Panel>
              <div className="grid gap-4 lg:grid-cols-2">
                <div>
                  <div className="flex justify-end mb-1">{SANDBOX}</div>
                  <TargetsBar rows={targetRows} />
                </div>
                <div>
                  <div className="flex justify-end mb-1">{SANDBOX}</div>
                  <Bullet
                    title="Target attainment"
                    subtitle="Sandbox /mods/executive/targets"
                    testid="labs-targets-bullet"
                    rows={bulletRows}
                    table={{
                      columns: [
                        { key: "district", label: "District" },
                        { key: "target", label: "Target" },
                        { key: "actual", label: "Actual" },
                        { key: "pct", label: "%" },
                      ],
                      rows: targetRows.map((r) => ({ ...r, id: r.district })),
                      rowKey: "id",
                    }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <Treemap
                  title="Revenue treemap"
                  subtitle="Sandbox /mods/executive/treemap"
                  testid="labs-treemap"
                  rows={data.treemap?.nodes || []}
                  nameKey="name"
                  valueKey="value"
                  table={{
                    columns: [
                      { key: "name", label: "District" },
                      { key: "division", label: "Division" },
                      { key: "value", label: "₹ Cr" },
                    ],
                    rows: (data.treemap?.nodes || []).map((r) => ({ ...r, id: r.name })),
                    rowKey: "id",
                  }}
                />
              </div>
              <Panel title="Context overlays" actions={SANDBOX}>
                <DataTable rowKey="key" rows={overlayRows} columns={[
                  { key: "key", label: "Overlay" }, { key: "value", label: "Value" },
                ]} />
              </Panel>
            </>
          )}

          {tab === "forecast" && (
            <>
              <Panel title="Consensus blend" actions={SANDBOX}>
                <DataTable rowKey="key" rows={consensusRows} columns={[
                  { key: "key", label: "Field" }, { key: "value", label: "Value" },
                ]} />
              </Panel>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <SeasonalityLine months={data.seasonality?.months} />
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <RankedBar
                  title="Gap-closure recommendations"
                  subtitle="Sandbox /mods/forecast/gap-closure"
                  testid="labs-gap-closure"
                  rows={data.gap?.recommendations || []}
                  nameKey="action"
                  valueKey="impact_cr"
                  table={{
                    columns: [{ key: "action", label: "Action" }, { key: "impact_cr", label: "Impact Cr" }],
                    rows: (data.gap?.recommendations || []).map((r) => ({ ...r, id: r.action })),
                    rowKey: "id",
                  }}
                />
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <RankedBar
                  title="Feature attributions (tornado)"
                  subtitle="Sandbox /mods/forecast/attributions"
                  testid="labs-attributions"
                  rows={data.attributions?.features || []}
                  nameKey="name"
                  valueKey="weight"
                  table={{
                    columns: [{ key: "name", label: "Feature" }, { key: "weight", label: "Weight" }],
                    rows: (data.attributions?.features || []).map((r) => ({ ...r, id: r.name })),
                    rowKey: "id",
                  }}
                />
              </div>
            </>
          )}

          {tab === "risk" && (
            <>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <RankedBar
                  title="Detectors"
                  subtitle="Sandbox /mods/risk/detectors"
                  testid="labs-detectors"
                  rows={data.detectors?.detectors || []}
                  nameKey="label"
                  valueKey="hits"
                  table={{
                    columns: [{ key: "label", label: "Detector" }, { key: "hits", label: "Hits" }],
                    rows: (data.detectors?.detectors || []).map((r) => ({ ...r, id: r.id || r.label })),
                    rowKey: "id",
                  }}
                />
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <RankedBar
                  title="Fraud typologies"
                  subtitle="Sandbox /mods/fraud/typologies"
                  testid="labs-typologies"
                  rows={data.typologies?.patterns || []}
                  nameKey="label"
                  valueKey="networks"
                  table={{
                    columns: [{ key: "label", label: "Pattern" }, { key: "networks", label: "Networks" }],
                    rows: (data.typologies?.patterns || []).map((r) => ({ ...r, id: r.id || r.label })),
                    rowKey: "id",
                  }}
                />
              </div>
              <Panel title="Investigation board" actions={SANDBOX}>
                <DataTable rowKey="id" rows={boardRows} columns={[
                  { key: "id", label: "ID" },
                  { key: "label", label: "Label" },
                  { key: "type", label: "Type" },
                  { key: "risk", label: "Risk" },
                ]} />
              </Panel>
            </>
          )}

          {tab === "office" && (
            <>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <ThroughputBar rows={data.throughput?.counters || []} />
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <div>
                  <div className="flex justify-end mb-1">{SANDBOX}</div>
                  <CatBar
                    title="Refund ageing — count"
                    subtitle="Sandbox /mods/refund/ageing"
                    testid="labs-ageing-count"
                    ariaLabel="Refund ageing count"
                    rows={ageing}
                    nameKey="bucket"
                    valueKey="count"
                    height={220}
                    table={{
                      columns: [
                        { key: "bucket", label: "Bucket" },
                        { key: "count", label: "Count" },
                        { key: "amount_lakh", label: "₹L" },
                      ],
                      rows: ageing.map((r) => ({ ...r, id: r.bucket })),
                      rowKey: "id",
                    }}
                  />
                </div>
                <div>
                  <div className="flex justify-end mb-1">{SANDBOX}</div>
                  <CatBar
                    title="Refund ageing — amount (₹L)"
                    subtitle="Sandbox /mods/refund/ageing"
                    testid="labs-ageing-amount"
                    ariaLabel="Refund ageing amount"
                    rows={ageing}
                    nameKey="bucket"
                    valueKey="amount_lakh"
                    height={220}
                    table={{
                      columns: [
                        { key: "bucket", label: "Bucket" },
                        { key: "count", label: "Count" },
                        { key: "amount_lakh", label: "₹L" },
                      ],
                      rows: ageing.map((r) => ({ ...r, id: r.bucket })),
                      rowKey: "id",
                    }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <MatrixHeatmap
                  title="Office load heatmap"
                  subtitle="Sandbox /mods/office/heatmap · day × hour"
                  testid="labs-office-heatmap"
                  rows={heatmapCells}
                  rowKey="row"
                  colKey="col"
                  valueKey="value"
                />
              </div>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <Pareto
                  title="Refund cause Pareto"
                  subtitle="Sandbox /mods/refund/pareto"
                  testid="labs-refund-pareto"
                  rows={(data.pareto?.causes || []).map((r) => ({ name: r.cause, value: r.pct, ...r }))}
                  nameKey="name"
                  valueKey="value"
                  table={{
                    columns: [{ key: "cause", label: "Cause" }, { key: "pct", label: "%" }],
                    rows: (data.pareto?.causes || []).map((r) => ({ ...r, id: r.cause })),
                    rowKey: "id",
                  }}
                />
              </div>
              <Panel title="Geo access" actions={SANDBOX}>
                <DataTable
                  rowKey={geoRows[0]?.district ? "district" : "key"}
                  rows={geoRows}
                  columns={geoRows[0]?.district
                    ? [{ key: "district", label: "District" }, { key: "access", label: "Access" }, { key: "score", label: "Score" }]
                    : [{ key: "key", label: "Field" }, { key: "value", label: "Value" }]}
                />
              </Panel>
            </>
          )}

          {tab === "citizen" && (
            <>
              <div>
                <div className="flex justify-end mb-1">{SANDBOX}</div>
                <Funnel
                  title="Journey funnel"
                  subtitle="Sandbox /mods/citizen/journey-events"
                  testid="labs-journey"
                  rows={data.journey?.events || []}
                  nameKey="step"
                  valueKey="count"
                  table={{
                    columns: [{ key: "step", label: "Step" }, { key: "count", label: "Count" }],
                    rows: (data.journey?.events || []).map((r) => ({ ...r, id: r.step })),
                    rowKey: "id",
                  }}
                />
              </div>
              <Panel title="CSAT / NPS" actions={SANDBOX}>
                <div className="text-sm">NPS {data.csat?.nps} · CSAT {data.csat?.csat}</div>
              </Panel>
              <Panel title="ASR parcels (sandbox GIS)" actions={SANDBOX}>
                <Badge status="On Track">{data.parcels?.mode}</Badge>
                <div className="text-xs mt-2">{data.parcels?.features?.length || 0} features · zone {data.parcels?.zone}</div>
              </Panel>
              <Panel title="Revenue-neutral optimiser" actions={SANDBOX}>
                <DataTable rowKey="key" rows={neutralRows} columns={[
                  { key: "key", label: "Field" }, { key: "value", label: "Value" },
                ]} />
              </Panel>
            </>
          )}

          {tab === "copilot" && (
            <>
              <Panel title="Anomaly narration" actions={SANDBOX}><p className="text-sm">{data.narr?.narrative}</p></Panel>
              <Panel title="Cross-module insights" actions={SANDBOX}>
                <div className="grid gap-2" data-testid="labs-cross-cards">
                  {(data.cross?.insights || []).map((ins, i) => (
                    <div key={i} className="panel p-3 text-sm">
                      <div className="text-[10px] uppercase text-[var(--text-3)] mb-1">{ins.from} → {ins.to}</div>
                      <div className="text-[var(--text-2)]">{ins.text}</div>
                    </div>
                  ))}
                  {!(data.cross?.insights || []).length && (
                    <div className="text-sm text-[var(--text-3)]">No cross-module insights</div>
                  )}
                </div>
              </Panel>
              <Panel title="Budget" actions={SANDBOX}><div className="text-sm">{data.budget?.used}/{data.budget?.limit} used</div></Panel>
              <Panel title="Actions" actions={SANDBOX}>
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
              <Panel title="Schema drift">
                <DataTable rowKey="key" rows={driftRows} columns={[
                  { key: "key", label: "Field" }, { key: "value", label: "Value" },
                ]} />
              </Panel>
              <Panel title="Reason codes" subtitle="Reference catalogue — kept as table">
                <DataTable rowKey="code" rows={data.codes?.codes || []} columns={[
                  { key: "code", label: "Code" }, { key: "label", label: "Label" }, { key: "legal_ref", label: "Legal ref" },
                ]} />
              </Panel>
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
