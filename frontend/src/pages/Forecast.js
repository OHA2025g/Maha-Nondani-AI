import React, { useState } from "react";
import api, { fmtCr, fmtNum, fmtPct } from "../lib/api";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { AlertTriangle, Sliders } from "lucide-react";
import { useMetricHref } from "../lib/metricLinks";
import RangeBar from "@/components/viz/RangeBar";
import RankedBar from "@/components/viz/RankedBar";
import TrendChart from "@/components/viz/TrendChart";
import Waterfall from "@/components/viz/Waterfall";

const TABS = [
  { id: "forecast", label: "State Forecast" },
  { id: "drivers", label: "Driver Analysis" },
  { id: "scenario", label: "Scenario Studio" },
  { id: "accuracy", label: "Accuracy & Alerts" },
  { id: "hierarchy", label: "Hierarchy & MC" },
];

export default function Forecast() {
  const metricHref = useMetricHref();
  const { data, loading, error, refetch } = useFetch("/forecast/overview");
  const { data: hier } = useFetch("/wave/forecast/hierarchy");
  const { data: mc } = useFetch("/wave/forecast/montecarlo");
  const [tab, setTab] = useState("forecast");
  const [scn, setScn] = useState({ duty_rate_change: 0, market_growth: 4, volume_change: 3, online_shift: 5 });
  const [scnRes, setScnRes] = useState(null);
  const [scnBusy, setScnBusy] = useState(false);

  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;

  const runScenario = async () => {
    setScnBusy(true);
    try { const { data: r } = await api.post("/forecast/scenario", scn); setScnRes(r); }
    finally { setScnBusy(false); }
  };

  const sliders = [
    ["duty_rate_change", "Stamp Duty Rate Δ", -20, 20],
    ["market_growth", "Market Growth", -10, 20],
    ["volume_change", "Volume Change", -15, 15],
    ["online_shift", "Digital Shift", 0, 30],
  ];

  return (
    <div>
      <PageHeader testid="forecast-header" title="Stamp-Duty Revenue Forecasting & Scenario Planning"
        subtitle="Hierarchical forecasting, driver decomposition, scenario simulation and early-warning revenue intelligence."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="fc-ytd" label="Revenue YTD" value={fmtCr(k.revenue_ytd)} sub="last 12 months" trend={5.1} accent={CHART.gold} href={metricHref("REV-06")} />
        <KpiCard testid="fc-forecast" label="FY Forecast" value={fmtCr(k.fy_forecast)} sub="next 12 months" trend={3.2} href={metricHref("REV-10")} />
        <KpiCard testid="fc-gap" label="Expected Gap" value={fmtCr(k.expected_gap)} sub="vs target" trend={-1.4} accent={CHART.saffron} href={metricHref("REV-09")} />
        <KpiCard testid="fc-prob" label="Target Probability" value={fmtPct(k.target_probability)} sub={`Risk: ${k.risk_level}`} accent={CHART.primary} href={metricHref("REV-08")} />
      </div>

      <InsightPack module="forecast" data={data} />

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="forecast-tabs" />

      {tab === "forecast" && (
        <div className="grid gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="fan-chart"
            title="Revenue Forecast Fan Chart"
            subtitle="Actuals + probabilistic forecast band · ₹ Crore"
            ariaLabel="Revenue forecast fan chart"
            rows={data.series}
            xKey="period"
            height={340}
            kind="composed"
            series={[
              { key: "upper", type: "area", name: "Upper", stroke: "none", fill: "var(--viz-cat-1)", fillOpacity: 0.22 },
              { key: "lower", type: "area", name: "Lower", stroke: "none", fill: "var(--band-fill)", fillOpacity: 1 },
              { key: "actual", type: "line", name: "Actual" },
              { key: "forecast", type: "line", name: "Forecast", dashed: true },
            ]}
          />
          <Panel testid="district-forecast" title="District Forecast Intelligence" subtitle="Revenue, forecast and target probability by district">
            <RankedBar
              framed={false}
              testid="district-forecast-summary"
              ariaLabel="District forecast ranked by forecast crore"
              rows={(data.district_forecast || []).slice(0, 8).map((r) => ({
                name: r.district, value: r.forecast_cr,
              }))}
            />
            <div className="max-h-96 overflow-y-auto scroll-thin mt-4">
              <DataTable testid="district-forecast-table" rowKey="district" columns={[
                { key: "district", label: "District" }, { key: "division", label: "Division" },
                { key: "revenue_cr", label: "Current ₹Cr", render: (r) => fmtNum(r.revenue_cr) },
                { key: "forecast_cr", label: "Forecast ₹Cr", render: (r) => fmtNum(r.forecast_cr) },
                { key: "growth", label: "Growth", render: (r) => <span style={{ color: r.growth >= 0 ? "#10B981" : "#EF4444" }}>{r.growth}%</span> },
                { key: "target_prob", label: "Target Prob", render: (r) => <span style={{ color: r.target_prob >= 70 ? "#10B981" : r.target_prob >= 40 ? "#FBBF24" : "#EF4444" }}>{r.target_prob}%</span> },
              ]} rows={data.district_forecast} />
            </div>
          </Panel>
        </div>
      )}

      {tab === "drivers" && (
        <Waterfall
          testid="driver-waterfall"
          title="Revenue Driver Waterfall"
          subtitle="Contribution decomposition to FY forecast · ₹ Crore"
          ariaLabel="Revenue driver waterfall"
          rows={(data.drivers || []).map((d) => ({
            ...d,
            kind: d.type === "total" ? "total" : d.type === "pos" || d.type === "base" ? "add" : "sub",
          }))}
          nameKey="name"
          valueKey="value"
          height={380}
          maxCategories={12}
        />
      )}

      {tab === "scenario" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="scenario-controls" title="Assumption Controls" subtitle="Adjust policy & market levers"
            actions={<Sliders size={16} className="text-[var(--gold)]" />}>
            <div className="space-y-5">
              {sliders.map(([key, label, min, max]) => (
                <div key={key}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-[var(--text-2)]">{label}</span>
                    <span className="font-mono font-bold text-[var(--gold)]">{scn[key] > 0 ? "+" : ""}{scn[key]}%</span>
                  </div>
                  <input type="range" min={min} max={max} value={scn[key]} data-testid={`slider-${key}`}
                    onChange={(e) => setScn({ ...scn, [key]: Number(e.target.value) })}
                    className="w-full accent-[var(--primary)]" />
                </div>
              ))}
              <button onClick={runScenario} disabled={scnBusy} data-testid="run-scenario"
                className="btn-primary w-full py-2.5 disabled:opacity-60">{scnBusy ? "Simulating…" : "Run Simulation"}</button>
            </div>
          </Panel>

          <Panel testid="scenario-result" className="lg:col-span-2" title="Scenario Impact" subtitle="Base vs simulated forecast">
            {!scnRes ? (
              <div className="text-sm text-[var(--text-3)] py-20 text-center">Adjust levers and run a simulation to see projected revenue impact.</div>
            ) : (
              <>
                <div className="grid grid-cols-3 gap-3 mb-4">
                  <div className="panel p-3"><div className="label-xs">Base</div><div className="font-mono text-lg font-bold text-[var(--text)]">{fmtCr(scnRes.base_total)}</div></div>
                  <div className="panel p-3"><div className="label-xs">Scenario</div><div className="font-mono text-lg font-bold text-[var(--gold)]">{fmtCr(scnRes.scenario_total)}</div></div>
                  <div className="panel p-3"><div className="label-xs">Delta</div><div className="font-mono text-lg font-bold" style={{ color: scnRes.delta >= 0 ? "#10B981" : "#EF4444" }}>{scnRes.delta >= 0 ? "+" : ""}{fmtNum(scnRes.delta)} ({scnRes.delta_pct}%)</div></div>
                </div>
                <TrendChart
                  testid="scenario-series"
                  framed={false}
                  ariaLabel="Base versus scenario forecast"
                  rows={scnRes.series}
                  xKey="period"
                  height={230}
                  series={[
                    { key: "base", type: "line", name: "Base" },
                    { key: "scenario", type: "line", name: "Scenario" },
                  ]}
                />
                <div className="mt-3 text-sm text-[var(--text-2)]">Target probability under scenario: <span className="font-bold text-[var(--gold)]">{scnRes.target_probability}%</span></div>
              </>
            )}
          </Panel>
        </div>
      )}

      {tab === "accuracy" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Panel testid="accuracy-chart" title="Forecast Accuracy" subtitle={`WAPE ${data.accuracy.wape}% · Bias ${data.accuracy.bias}%`}>
            <div className="grid grid-cols-4 gap-2 mb-4">
              {[["WAPE", data.accuracy.wape + "%"], ["MAE", fmtNum(data.accuracy.mae)], ["RMSE", fmtNum(data.accuracy.rmse)], ["Bias", data.accuracy.bias + "%"]].map(([l, v]) => (
                <div key={l} className="panel p-2.5 text-center"><div className="label-xs">{l}</div><div className="font-mono font-bold text-[var(--text)] text-sm mt-1">{v}</div></div>
              ))}
            </div>
            <TrendChart
              framed={false}
              testid="accuracy-series"
              ariaLabel="Forecast accuracy actual versus predicted"
              rows={data.accuracy_series}
              xKey="period"
              height={240}
              series={[
                { key: "actual", type: "line", name: "Actual" },
                { key: "predicted", type: "line", name: "Predicted", dashed: true },
              ]}
            />
          </Panel>
          <Panel testid="early-warning" title="Revenue Early-Warning Centre" subtitle="Prioritised alerts with lead time">
            <div className="space-y-3">
              {data.alerts.map((a, i) => (
                <div key={i} className="panel p-4" data-testid={`alert-${i}`}>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2"><AlertTriangle size={15} style={{ color: a.severity === "High" ? "#F97316" : "#FBBF24" }} /><Badge status={a.severity} /></div>
                    <span className="text-[11px] text-[var(--text-3)] font-mono">Lead: {a.lead_days}d</span>
                  </div>
                  <div className="text-sm text-[var(--text)] mt-2 font-medium">{a.title}</div>
                  <div className="text-xs text-[var(--text-3)] mt-1">→ {a.recommendation}</div>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {tab === "hierarchy" && (
        <div className="grid lg:grid-cols-2 gap-4 fade-up">
          <RangeBar
            testid="hier-recon"
            title="Hierarchical reconciliation"
            subtitle={`${hier?.method || "Loading…"} · State ${fmtCr(hier?.state?.forecast_cr)} [${fmtCr(hier?.state?.lo)}–${fmtCr(hier?.state?.hi)}] · ${hier?.champion || ""}`}
            ariaLabel="District forecast range lo to hi"
            rows={(hier?.districts || []).slice(0, 12).map((r) => ({
              name: r.name, lo: r.lo, hi: r.hi, forecast_cr: r.forecast_cr,
            }))}
            loKey="lo"
            hiKey="hi"
            table={{
              rowKey: "name",
              rows: (hier?.districts || []).slice(0, 12),
              columns: [
                { key: "name", label: "District" },
                { key: "forecast_cr", label: "Fcst", render: (r) => fmtNum(r.forecast_cr) },
                { key: "lo", label: "Lo" },
                { key: "hi", label: "Hi" },
              ],
            }}
          />
          <Panel title="Monte-Carlo distribution" subtitle={`${mc?.n || 0} samples`}>
            <div className="space-y-2 text-sm">
              <div>P10: {fmtCr(mc?.p10)}</div>
              <div>P50: {fmtCr(mc?.p50)}</div>
              <div>P90: {fmtCr(mc?.p90)}</div>
              <div>Mean: {fmtCr(mc?.mean)}</div>
            </div>
          </Panel>
        </div>
      )}
    </div>
  );
}
