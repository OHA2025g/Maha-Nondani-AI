import React, { useState } from "react";
import api from "../lib/api";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";
import { ArrowRight } from "lucide-react";
import { useMetricHref } from "../lib/metricLinks";
import CatBar from "@/components/viz/CatBar";
import TrendChart from "@/components/viz/TrendChart";
import Histogram from "@/components/viz/Histogram";

const TABS = [
  { id: "overview", label: "Command Centre" },
  { id: "queue", label: "Queue & Demand" },
  { id: "scorecard", label: "SRO Scorecards" },
  { id: "optimiser", label: "Staffing Optimiser" },
  { id: "reco", label: "Approval Recs" },
];

export default function Office() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/office/overview");
  const { data: sros } = useFetch("/office/sros");
  const { data: opt } = useFetch("/wave/office/optimiser");
  const [tab, setTab] = useState("overview");
  const [sim, setSim] = useState({ sro_code: "", added_staff: 2, added_counters: 1 });
  const [simRes, setSimRes] = useState(null);
  const [busy, setBusy] = useState(false);

  const runSim = async () => {
    const code = sim.sro_code || (sros && sros[0]?.code);
    if (!code) return;
    setBusy(true);
    try { const { data: r } = await api.post("/office/simulate", { ...sim, sro_code: code }); setSimRes(r); }
    finally { setBusy(false); }
  };

  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  return (
    <div>
      <PageHeader testid="office-header" title="Office Performance & Capacity Optimisation"
        subtitle="Balance manpower, appointments and service capacity so citizens receive consistent service across all Sub-Registrar Offices."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="of-sros" label="Active SROs" value={fmtNum(k.total_sros)} sub="statewide" accent={CHART.primary} href={metricHref("CAP-07")} />
        <KpiCard testid="of-wait" label="Avg Wait Time" value={k.avg_wait_min + " min"} sub="median" trend={-3.2} accent={CHART.gold} href={metricHref("SRV-04")} />
        <KpiCard testid="of-util" label="Capacity Utilisation" value={fmtPct(k.capacity_utilisation)} sub="demand vs capacity" accent={CHART.saffron} href={metricHref("CAP-02")} />
        <KpiCard testid="of-ftr" label="First-Time-Right" value={fmtPct(k.first_time_right)} sub="service quality" trend={1.9} accent={CHART.green} href={metricHref("SRV-02")} />
        <KpiCard testid="of-completion" label="Completion Rate" value={fmtPct(k.completion_rate)} sub="registrations" trend={0.8} href={metricHref("SRV-01")} />
        <KpiCard testid="of-backlog" label="Backlog" value={fmtNum(k.backlog)} sub="pending items" trend={-6.1} accent={CHART.red} href={metricHref("PEN-01")} />
        <KpiCard testid="of-overloaded" label="Overloaded Offices" value={fmtNum(k.overloaded_offices)} sub=">100% utilisation" accent={CHART.red} href={metricHref("CAP-06")} />
        <KpiCard testid="of-noshow" label="No-Show Rate" value={fmtPct(k.no_show_rate)} sub="appointments" trend={-1.2} href={metricHref("SRV-07")} />
      </div>

      <InsightPack module="office" data={data} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="office-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="capacity-map" className="lg:col-span-2" title="Capacity & Wait-Time Map" subtitle="Average wait time (minutes) by district">
            <MaharashtraMap
              variant="choropleth"
              points={data.capacity_map}
              valueKey="avg_wait"
              unit="m"
              scale={[[0, "#10B981"], [30, "#FBBF24"], [55, "#F97316"], [80, "#EF4444"]]}
            />
          </Panel>
          <CatBar
            testid="overloaded-list"
            title="Most Overloaded Offices"
            subtitle="Utilisation > 100% · dashed line = 100%"
            ariaLabel="Overloaded offices utilisation with 100 percent reference"
            layout="vertical"
            height={280}
            rows={(data.overloaded || []).slice(0, 8).map((r) => ({
              name: r.code, utilisation: r.utilisation, code: r.code,
            }))}
            nameKey="name"
            valueKey="utilisation"
            referenceX={100}
            table={{
              testid: "overloaded-table",
              rowKey: "id",
              rows: data.overloaded || [],
              columns: [
                { key: "code", label: "SRO" },
                { key: "district", label: "District" },
                { key: "utilisation", label: "Util", render: (r) => <span className="font-bold text-[var(--crit)]">{r.utilisation}%</span> },
                { key: "wait_p90", label: "P90 Wait", render: (r) => r.wait_p90 + "m" },
              ],
            }}
          />
        </div>
      )}

      {tab === "queue" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="demand-series"
            title="Weekly Demand vs Capacity"
            subtitle="Citizen arrivals"
            ariaLabel="Demand versus capacity"
            rows={data.demand_series}
            xKey="day"
            height={300}
            kind="composed"
            series={[
              { key: "arrivals", type: "area", name: "Arrivals" },
              { key: "capacity", type: "line", name: "Capacity", dashed: true, fill: "none" },
            ]}
          />
          <CatBar
            testid="hourly-queue"
            title="Intraday Wait & Queue"
            subtitle="By hour of day"
            ariaLabel="Hourly wait and queue"
            rows={data.hourly}
            nameKey="hour"
            height={300}
            bars={[
              { key: "wait", name: "Wait (min)" },
              { key: "queue", name: "Queue len" },
            ]}
          />
        </div>
      )}

      {tab === "scorecard" && (
        <Panel testid="sro-scorecards" title="Sub-Registrar Office Scorecards" subtitle="Multidimensional performance" className="fade-up">
          <Histogram
            framed={false}
            testid="sro-score-hist"
            ariaLabel="SRO score distribution"
            rows={(() => {
              const buckets = { "0-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0 };
              (sros || []).forEach((r) => {
                const s = Number(r.score) || 0;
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
            <DataTable testid="sro-table" rowKey="id" columns={[
              { key: "code", label: "SRO" }, { key: "district", label: "District" },
              { key: "score", label: "Score", render: (r) => <span className="font-bold" style={{ color: r.score >= 80 ? "#10B981" : r.score >= 60 ? "#FBBF24" : "#EF4444" }}>{r.score}</span> },
              { key: "utilisation", label: "Util", render: (r) => r.utilisation + "%" },
              { key: "wait_p50", label: "Wait P50", render: (r) => r.wait_p50 + "m" },
              { key: "completion_rate", label: "Completion", render: (r) => r.completion_rate + "%" },
              { key: "first_time_right", label: "FTR", render: (r) => r.first_time_right + "%" },
              { key: "backlog", label: "Backlog" },
              { key: "grievances", label: "Grievances" },
            ]} rows={sros || []} />
          </div>
        </Panel>
      )}

      {tab === "optimiser" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="optimiser-controls" title="Staffing Re-allocation" subtitle="Simulate capacity changes">
            <label className="label-xs">Select Office</label>
            <select data-testid="sim-sro" value={sim.sro_code} onChange={(e) => setSim({ ...sim, sro_code: e.target.value })}
              className="input-dark w-full px-3 py-2.5 text-sm mt-1 mb-4">
              {(sros || []).slice(0, 40).map((s) => <option key={s.id} value={s.code}>{s.code} · {s.district}</option>)}
            </select>
            {[["added_staff", "Additional Staff", 0, 12], ["added_counters", "Additional Counters", 0, 6]].map(([key, label, min, max]) => (
              <div key={key} className="mb-4">
                <div className="flex justify-between text-sm mb-1"><span className="text-[var(--text-2)]">{label}</span><span className="font-mono font-bold text-[var(--gold)]">+{sim[key]}</span></div>
                <input type="range" min={min} max={max} value={sim[key]} data-testid={`sim-${key}`}
                  onChange={(e) => setSim({ ...sim, [key]: Number(e.target.value) })} className="w-full accent-[var(--primary)]" />
              </div>
            ))}
            <button onClick={runSim} disabled={busy} data-testid="run-sim" className="btn-primary w-full py-2.5 disabled:opacity-60">{busy ? "Simulating…" : "Simulate Impact"}</button>
          </Panel>
          <Panel testid="optimiser-result" className="lg:col-span-2" title="Projected Impact" subtitle="Before vs after re-allocation">
            {!simRes ? <div className="text-sm text-[var(--text-3)] py-20 text-center">Configure and run a simulation to see the projected wait-time reduction.</div> : (
              <div>
                <div className="flex items-center justify-center gap-6 py-4">
                  {[["Before", simRes.before, "#64748B"], ["After", simRes.after, "#10B981"]].map(([lbl, o, col], idx) => (
                    <React.Fragment key={lbl}>
                      {idx === 1 && <ArrowRight className="text-[var(--gold)]" />}
                      <div className="panel p-5 text-center min-w-[160px]">
                        <div className="label-xs" style={{ color: col }}>{lbl}</div>
                        <div className="font-mono text-3xl font-bold mt-2" style={{ color: col }}>{o.wait_p50}m</div>
                        <div className="text-xs text-[var(--text-3)] mt-1">P90 {o.wait_p90}m · {o.utilisation}% util · {o.staff} staff</div>
                      </div>
                    </React.Fragment>
                  ))}
                </div>
                <div className="panel p-4 text-center mt-2">
                  <div className="label-xs">Median Wait Reduction</div>
                  <div className="font-mono text-2xl font-bold text-[var(--green)] mt-1" style={{ color: "#10B981" }}>{simRes.wait_reduction_pct}%</div>
                  <div className="text-xs text-[var(--text-3)] mt-1">{simRes.name}</div>
                </div>
              </div>
            )}
          </Panel>
        </div>
      )}

      {tab === "reco" && (
        <CatBar
          testid="staffing-recs"
          title="Staffing recommendations"
          subtitle={opt?.disclaimer || "Human approval required · wait index before/after"}
          ariaLabel="Staffing recommendations before after paired bars"
          rows={(opt?.recommendations || []).map((r) => ({
            name: r.sro,
            before: 100,
            after: Math.max(0, 100 - (Number(r.expected_wait_drop_pct) || 0)),
          }))}
          nameKey="name"
          height={280}
          bars={[
            { key: "before", name: "Wait index (before)" },
            { key: "after", name: "Wait index (after)" },
          ]}
          table={{
            rowKey: "sro",
            rows: opt?.recommendations || [],
            columns: [
              { key: "sro", label: "SRO" },
              { key: "name", label: "Name" },
              { key: "action", label: "Action" },
              { key: "delta_staff", label: "+Staff" },
              { key: "expected_wait_drop_pct", label: "Wait ↓ %" },
              { key: "approve", label: "Approve", render: (r) => (
                <button className="btn-primary text-[11px] px-2 py-1" onClick={() => api.post(`/wave/office/optimiser/${r.sro}/approve`)}>Approve</button>
              )},
            ],
          }}
        />
      )}
    </div>
  );
}
