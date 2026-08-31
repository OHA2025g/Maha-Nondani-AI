import React, { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, DataTable, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { EXECUTIVE_WORKSPACES, workspacePath } from "../lib/modules";
import { useDrill } from "../lib/drillContext";
import { workspaceDeepLink } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import MaharashtraMap from "../components/MaharashtraMap";
import { misQueryString } from "../components/MisFilters";
import Waterfall from "@/components/viz/Waterfall";
import Treemap from "@/components/viz/Treemap";
import Funnel from "@/components/viz/Funnel";
import RankedBar from "@/components/viz/RankedBar";
import StackedBar from "@/components/viz/StackedBar";
import RangeBar from "@/components/viz/RangeBar";
import Histogram from "@/components/viz/Histogram";
import Pareto from "@/components/viz/Pareto";
import SmallMultiples from "@/components/viz/SmallMultiples";
import CatBar from "@/components/viz/CatBar";
import TrendChart from "@/components/viz/TrendChart";

function countField(rows, field) {
  const out = {};
  (rows || []).forEach((r) => {
    const k = r?.[field] || "Unknown";
    out[k] = (out[k] || 0) + 1;
  });
  return out;
}

function stackOne(name, counts) {
  return [{ name, ...counts }];
}

/** PDF Executive workspace page — opened from Command Centre sidebar submenu */
export default function ExecutiveWorkspaces() {
  const { workspaceId } = useParams();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const active = Math.min(15, Math.max(1, Number(workspaceId) || 1));
  const [ws, setWs] = useState(null);
  const meta = EXECUTIVE_WORKSPACES.find((w) => w.id === active);

  useEffect(() => {
    setWs(null);
    api.get(`/certify/workspaces/${active}`).then((r) => setWs(r.data)).catch(() => setWs({ error: true }));
  }, [active]);

  const prev = active > 1 ? active - 1 : null;
  const next = active < 15 ? active + 1 : null;

  const selectDistrict = (name, division) => {
    if (!name) return;
    drill.setDrill({ geoLevel: "district", geoKey: name, division });
  };

  const extras = ws?.extras || {};
  const geoRows = extras.geo_breakdown || [];
  const filteredGeo = drill.district
    ? geoRows.filter((r) => r.name === drill.district)
    : drill.division
      ? geoRows.filter((r) => r.division === drill.division)
      : geoRows;
  const [mis, setMis] = useState(null);
  const [mapMode, setMapMode] = useState("density");

  useEffect(() => {
    const qs = misQueryString({}, drill);
    api.get(`/executive/mis?workspace=${active}&${qs}`).then((r) => setMis(r.data)).catch(() => setMis(null));
  }, [active, drill.district, drill.fy, drill.geoLevel, drill.geoKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const bd = mis?.breakdowns || {};
  const misItems = (mis?.sections || []).flatMap((s) => s.items || []);
  const pick = (id) => misItems.find((i) => i.id === id);

  const clickSro = (r) => {
    if (!r?.sro) return;
    drill.setDrill({ geoLevel: "sro", geoKey: r.sro, district: r.district, division: r.division });
  };

  const incidentStack = useMemo(
    () => stackOne("Incidents", countField(extras.incidents, "severity")),
    [extras.incidents],
  );
  const incidentMttr = useMemo(
    () => (extras.incidents || []).map((r) => ({
      name: r.title || r.id,
      p50: Math.max(0, (Number(r.mttr_min) || 0) * 0.5),
      p90: Number(r.mttr_min) || 0,
      code: r.id,
    })),
    [extras.incidents],
  );
  const slaStack = useMemo(() => {
    const rows = extras.sla || [];
    const districts = [...new Set(rows.map((r) => r.district || "Unknown"))].slice(0, 6);
    const statuses = [...new Set(rows.map((r) => r.status || "Unknown"))];
    return districts.map((d) => {
      const out = { name: d };
      statuses.forEach((s) => {
        out[s] = rows.filter((r) => (r.district || "Unknown") === d && (r.status || "Unknown") === s).length;
      });
      return out;
    });
  }, [extras.sla]);
  const slaStatusKeys = useMemo(
    () => [...new Set((extras.sla || []).map((r) => r.status || "Unknown"))],
    [extras.sla],
  );

  const geoTableCols = [
    { key: "name", label: "District" },
    { key: "division", label: "Division" },
    { key: "revenue_cr", label: "₹ Cr" },
    { key: "achievement", label: "Ach %" },
  ];

  const sroSeries = [
    {
      id: "rev",
      name: "Top 10 revenue SROs",
      valueKey: "revenue_cr",
      rows: bd.sro_revenue_top10 || [],
      columns: [
        { key: "sro", label: "SRO" },
        { key: "district", label: "District" },
        { key: "revenue_cr", label: "₹ Cr" },
      ],
    },
    {
      id: "growth",
      name: "Top 10 SRO growth",
      valueKey: "growth_pct",
      rows: bd.sro_growth_top10 || [],
      columns: [
        { key: "sro", label: "SRO" },
        { key: "district", label: "District" },
        { key: "growth_pct", label: "Growth %" },
        { key: "rev_cr", label: "₹ Cr" },
      ],
    },
    {
      id: "ach",
      name: "Lowest achievement offices",
      valueKey: "achievement",
      rows: bd.sro_achievement_low10 || [],
      columns: [
        { key: "sro", label: "SRO" },
        { key: "district", label: "District" },
        { key: "achievement", label: "Ach %" },
      ],
    },
  ];

  return (
    <div data-testid="exec-workspace-page">
      <PageHeader
        testid="exec-ws-header"
        title={ws?.workspace?.name || meta?.name || `Workspace ${active}`}
        subtitle="Command Centre workspace · click a KPI or table row to drill and link dependents."
        actions={(
          <div className="flex items-center gap-2">
            {prev && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={workspacePath(prev)} data-testid="ws-prev">
                ← {EXECUTIVE_WORKSPACES.find((w) => w.id === prev)?.short}
              </Link>
            )}
            {next && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={workspacePath(next)} data-testid="ws-next">
                {EXECUTIVE_WORKSPACES.find((w) => w.id === next)?.short} →
              </Link>
            )}
          </div>
        )}
      />

      {!ws ? <Loader label="Loading workspace…" /> : ws.error ? (
        <div className="text-sm text-[var(--crit)]">Failed to load workspace</div>
      ) : (
        <div className="grid gap-4">
          <div className="flex items-center gap-2 text-sm">
            <span className="text-[var(--text-3)] text-xs">Workspace {active} of 15</span>
            {active === 1 && (
              <Link className="text-xs text-[var(--primary)]" to={workspaceDeepLink(drill.metricId, drill.district)}>
                Open State Overview
              </Link>
            )}
            {active === 15 && (
              <Link className="text-xs text-[var(--primary)]" to="/?tab=actions">Open Action Centre tab</Link>
            )}
          </div>
          <InsightPack module="workspace" data={ws} extra={{ label: meta?.name, geo: filteredGeo }} />
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {(ws.tiles || []).map((t) => (
              <KpiCard
                key={t.id}
                testid={`ws-kpi-${t.id}`}
                label={t.meta?.label || t.id}
                value={t.value != null ? (typeof t.value === "number" && t.value > 1000 ? t.value.toLocaleString() : t.value) : "—"}
                meta={t.meta}
                accent={t.meta?.certify_match ? CHART.green : CHART.primary}
                selected={drill.metricId === t.id}
                onExplain={() => drill.setMetricId(t.id)}
                href={toMetric(t.id)}
                spark={t.spark}
              />
            ))}
          </div>

          {active === 1 && filteredGeo.length > 0 && (
            <Panel
              testid="ws-geo-breakdown"
              title="District revenue achievement map"
              subtitle="Colour = target achievement % · hover or click a district for all four metrics"
            >
              <MaharashtraMap
                variant="choropleth"
                points={filteredGeo}
                valueKey="achievement"
                unit="%"
                active={drill.district}
                onSelect={(p) => selectDistrict(p.name, p.division)}
                scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
                cardFields={[
                  { key: "division", label: "Division" },
                  { key: "name", label: "District" },
                  { key: "revenue_cr", label: "₹ Cr" },
                  { key: "achievement", label: "Ach %", suffix: "%" },
                ]}
              />
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 mt-4" data-testid="ws-geo-district-cards">
                {[...filteredGeo].sort((a, b) => (b.revenue_cr || 0) - (a.revenue_cr || 0)).map((r) => {
                  const ach = r.achievement ?? 0;
                  const achColor = ach >= 95 ? "#10B981" : ach >= 75 ? "#FBBF24" : "#EF4444";
                  const selected = drill.district === r.name;
                  return (
                    <button
                      type="button"
                      key={r.name}
                      data-testid={`ws-geo-card-${r.name}`}
                      onClick={() => selectDistrict(r.name, r.division)}
                      className={`text-left panel p-3 transition-shadow ${selected ? "ring-2 ring-[var(--primary)]" : "hover:shadow-md"}`}
                    >
                      <div className="font-head text-sm font-semibold text-[var(--text)] truncate">{r.name}</div>
                      <div className="text-[11px] text-[var(--text-3)] mb-2">{r.division} Division</div>
                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <div className="text-[10px] uppercase text-[var(--text-3)]">₹ Cr</div>
                          <div className="font-mono text-sm font-semibold">{r.revenue_cr?.toLocaleString?.() ?? r.revenue_cr}</div>
                        </div>
                        <div>
                          <div className="text-[10px] uppercase text-[var(--text-3)]">Ach %</div>
                          <div className="font-mono text-sm font-semibold" style={{ color: achColor }}>{ach}%</div>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </Panel>
          )}

          {extras.bridge && (
            <Waterfall
              title="Revenue bridge"
              subtitle="Click a component"
              testid="ws-revenue-bridge"
              rows={extras.bridge.map((r) => ({
                ...r,
                kind: r.value < 0 ? "sub" : (r.step === "Net" ? "total" : "add"),
              }))}
              nameKey="step"
              valueKey="value"
              onSelect={(r) => drill.setSlice("bridgeStep", r.step || r.name)}
              table={{
                columns: [{ key: "step", label: "Component" }, { key: "value", label: "₹ Cr" }],
                rows: extras.bridge.map((r) => ({ ...r, id: r.step })),
                rowKey: "id",
                onRow: (r) => drill.setSlice("bridgeStep", r.step),
              }}
            />
          )}

          {extras.instrument_mix && (
            <Treemap
              title="Instrument mix"
              subtitle="Click an article"
              testid="ws-instrument-mix"
              rows={extras.instrument_mix}
              nameKey="article"
              valueKey="share"
              onSelect={(r) => drill.setSlice("article", r.name || r.article)}
              table={{
                columns: [{ key: "article", label: "Article" }, { key: "share", label: "Share %" }],
                rows: extras.instrument_mix.map((r) => ({ ...r, id: r.article })),
                rowKey: "id",
                onRow: (r) => drill.setSlice("article", r.article),
              }}
            />
          )}

          {extras.online_funnel && (
            <Funnel
              title="Online funnel"
              subtitle="Click a step"
              testid="ws-online-funnel"
              rows={extras.online_funnel}
              nameKey="step"
              valueKey="n"
              onSelect={(r) => drill.setSlice("funnelStep", r.step || r.name)}
              table={{
                columns: [{ key: "step", label: "Step" }, { key: "n", label: "Count" }],
                rows: extras.online_funnel.map((r) => ({ ...r, id: r.step })),
                rowKey: "id",
                onRow: (r) => drill.setSlice("funnelStep", r.step),
              }}
            />
          )}

          {extras.sro_util && (
            <CatBar
              title="SRO utilisation"
              subtitle="Click an office · dashed line = 100%"
              testid="ws-sro-util"
              rows={extras.sro_util}
              nameKey="name"
              valueKey="utilisation"
              referenceY={100}
              onSelect={(r) => drill.setDrill({
                geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division,
              })}
              table={{
                columns: [
                  { key: "name", label: "SRO" },
                  { key: "district", label: "District" },
                  { key: "utilisation", label: "Util %" },
                ],
                rows: extras.sro_util.map((r) => ({ ...r, id: r.code || r.name })),
                rowKey: "id",
                onRow: (r) => drill.setDrill({
                  geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division,
                }),
              }}
            />
          )}

          {Array.isArray(extras.zones) && extras.zones.length > 0 && (
            <RankedBar
              title="ASR zones"
              testid="ws-asr-zones"
              rows={extras.zones}
              nameKey="name"
              valueKey="risk_index"
              onSelect={(r) => selectDistrict(r.name, r.division)}
              table={{
                columns: [{ key: "name", label: "Zone / district" }, { key: "risk_index", label: "Risk" }],
                rows: extras.zones.map((r) => ({ ...r, id: r.name })),
                rowKey: "id",
                onRow: (r) => selectDistrict(r.name, r.division),
              }}
            />
          )}

          {filteredGeo.length > 0 && active !== 1 && (
            <Panel title="Breakdown by district" subtitle="Dependent visual · click to drill" testid="ws-geo-pair">
              <RankedBar
                framed={false}
                testid="ws-geo-summary"
                ariaLabel="District revenue summary"
                rows={filteredGeo}
                nameKey="name"
                valueKey="revenue_cr"
                maxCategories={6}
                onSelect={(r) => selectDistrict(r.name, r.division)}
              />
              <div className="mt-4">
                <DataTable
                  testid="ws-geo-breakdown-table"
                  rowKey="name"
                  rows={filteredGeo}
                  onRow={(r) => selectDistrict(r.name, r.division)}
                  columns={geoTableCols}
                />
              </div>
            </Panel>
          )}

          {extras.payment_feed_rows != null && (
            <Panel title="Challan / defacement" testid="ws-payment-pair">
              <div className="text-sm mb-2">{extras.payment_feed_rows} payment_feed rows · {extras.reconcile_note}</div>
              <RankedBar
                framed={false}
                testid="ws-payment-summary"
                ariaLabel="Payment sample by district"
                rows={(extras.sample || []).map((r) => ({
                  name: r.district || r.id,
                  value: Number(r.value) || 0,
                  ...r,
                }))}
                onSelect={(r) => selectDistrict(r.district)}
              />
              <div className="mt-4">
                <DataTable
                  rowKey="id"
                  rows={extras.sample || []}
                  onRow={(r) => selectDistrict(r.district)}
                  columns={[
                    { key: "id", label: "ID" },
                    { key: "district", label: "District" },
                    { key: "value", label: "Value" },
                  ]}
                />
              </div>
            </Panel>
          )}

          {extras.incidents && (
            <div className="grid gap-4 lg:grid-cols-2" data-testid="ws-incidents">
              <StackedBar
                title="Incidents by severity"
                testid="ws-incidents-stack"
                rows={incidentStack}
                stackKeys={Object.keys(incidentStack[0] || {}).filter((k) => k !== "name")}
                onSelect={(r) => {
                  drill.setSlice("system", r.title || r.name);
                  drill.setDrill({ metricId: "SYS-01" });
                }}
                table={{
                  columns: [
                    { key: "id", label: "ID" },
                    { key: "title", label: "Title" },
                    { key: "severity", label: "Sev" },
                    { key: "mttr_min", label: "MTTR min" },
                  ],
                  rows: (extras.incidents || []).map((r) => ({ ...r })),
                  rowKey: "id",
                  onRow: (r) => {
                    drill.setSlice("system", r.title);
                    drill.setDrill({ metricId: "SYS-01" });
                  },
                }}
              />
              <RangeBar
                title="MTTR range"
                testid="ws-incidents-mttr"
                rows={incidentMttr}
                nameKey="name"
                loKey="p50"
                hiKey="p90"
                idKey="code"
                table={{
                  columns: [
                    { key: "id", label: "ID" },
                    { key: "title", label: "Title" },
                    { key: "severity", label: "Sev" },
                    { key: "mttr_min", label: "MTTR min" },
                  ],
                  rows: (extras.incidents || []).map((r) => ({ ...r })),
                  rowKey: "id",
                }}
              />
            </div>
          )}

          {extras.recovery && (
            <Funnel
              title="Recovery stages"
              testid="ws-recovery"
              rows={extras.recovery}
              nameKey="stage"
              valueKey="cr"
              onSelect={(r) => drill.setSlice("recoveryStage", r.stage || r.name)}
              table={{
                columns: [{ key: "stage", label: "Stage" }, { key: "cr", label: "₹ Cr" }],
                rows: extras.recovery.map((r) => ({ ...r, id: r.stage })),
                rowKey: "id",
                onRow: (r) => drill.setSlice("recoveryStage", r.stage),
              }}
            />
          )}

          {Array.isArray(extras.sla) && extras.sla.length > 0 && (
            <StackedBar
              title="Open cases / SLA"
              testid="ws-sla-stack"
              rows={slaStack}
              stackKeys={slaStatusKeys}
              onSelect={(r) => selectDistrict(r.name)}
              table={{
                columns: [
                  { key: "title", label: "Title" },
                  { key: "status", label: "Status" },
                  { key: "district", label: "District" },
                ],
                rows: (extras.sla || []).map((r, i) => ({ ...r, id: r.title || String(i) })),
                rowKey: "id",
                onRow: (r) => selectDistrict(r.district),
              }}
            />
          )}

          {mis && (
            <div className="grid gap-4" data-testid="mis-workspace-extras">
              {misItems.length > 0 && [2, 3, 5, 6, 7, 8, 9, 11, 12, 14].includes(active) && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {misItems.map((t) => (
                    <KpiCard
                      key={`mis-${t.id}`}
                      testid={`mis-ws-kpi-${t.id}`}
                      label={t.kpi}
                      value={t.value != null ? (typeof t.value === "number" ? t.value.toLocaleString() : t.value) : "—"}
                      sub={t.unit}
                      selected={drill.metricId === t.id}
                      onExplain={() => drill.setMetricId(t.id)}
                      href={toMetric(t.id)}
                      meta={t.collision_status ? { collision_status: t.collision_status } : undefined}
                    />
                  ))}
                </div>
              )}

              {active === 2 && (
                <>
                  {bd.duty_stack && (
                    <CatBar
                      title="Stamp duty, registration fees, cess"
                      subtitle="Sandbox fact mart"
                      testid="ws-duty-stack"
                      rows={bd.duty_stack}
                      nameKey="step"
                      valueKey="value"
                      table={{
                        columns: [{ key: "step", label: "Component" }, { key: "value", label: "₹ Cr" }],
                        rows: (bd.duty_stack || []).map((r) => ({ ...r, id: r.step })),
                        rowKey: "id",
                      }}
                    />
                  )}
                  <CatBar
                    title="Revenue by FY"
                    testid="ws-revenue-by-fy"
                    rows={mis.related?.revenue_by_fy || []}
                    nameKey="fy"
                    valueKey="revenue_cr"
                    table={{
                      columns: [{ key: "fy", label: "FY" }, { key: "revenue_cr", label: "₹ Cr" }],
                      rows: (mis.related?.revenue_by_fy || []).map((r) => ({ ...r, id: r.fy })),
                      rowKey: "id",
                    }}
                  />
                </>
              )}

              {active === 3 && (
                <>
                  <TrendChart
                    title="Registrations over time"
                    testid="ws-volume-series"
                    ariaLabel="Registrations over time"
                    rows={bd.volume_series || []}
                    xKey="month"
                    kind="area"
                    series={[{ key: "count", type: "area", name: "Registrations", stroke: "var(--viz-cat-1)" }]}
                    height={220}
                  />
                  <CatBar
                    title="Seasonal demand (peak months highlighted)"
                    testid="ws-seasonal"
                    rows={bd.seasonal || []}
                    nameKey="month"
                    valueKey="count"
                    highlightKey="peak"
                    table={{
                      columns: [
                        { key: "month", label: "Month" },
                        { key: "count", label: "Regs" },
                        { key: "peak", label: "Peak", render: (r) => (r.peak ? "Yes" : "") },
                      ],
                      rows: (bd.seasonal || []).map((r) => ({ ...r, id: r.month })),
                      rowKey: "id",
                    }}
                  />
                  {bd.urban_rural && (
                    <div className="grid gap-4 lg:grid-cols-2" data-testid="ws-urban-rural">
                      <CatBar
                        title="Rural vs urban — registrations"
                        testid="ws-urban-rural-regs"
                        rows={bd.urban_rural}
                        nameKey="segment"
                        valueKey="registrations"
                        table={{
                          columns: [
                            { key: "segment", label: "Segment" },
                            { key: "registrations", label: "Regs" },
                            { key: "revenue_cr", label: "₹ Cr" },
                          ],
                          rows: (bd.urban_rural || []).map((r) => ({ ...r, id: r.segment })),
                          rowKey: "id",
                        }}
                      />
                      <CatBar
                        title="Rural vs urban — revenue (₹ Cr)"
                        testid="ws-urban-rural-rev"
                        rows={bd.urban_rural}
                        nameKey="segment"
                        valueKey="revenue_cr"
                        table={{
                          columns: [
                            { key: "segment", label: "Segment" },
                            { key: "registrations", label: "Regs" },
                            { key: "revenue_cr", label: "₹ Cr" },
                          ],
                          rows: (bd.urban_rural || []).map((r) => ({ ...r, id: r.segment })),
                          rowKey: "id",
                        }}
                      />
                    </div>
                  )}
                </>
              )}

              {active === 4 && (
                <SmallMultiples
                  title="SRO top-10 league"
                  subtitle="Revenue, growth, and lowest achievement"
                  testid="ws-sro-multiples"
                  cols={1}
                  rows={sroSeries}
                  renderSeries={({ rows, series }) => (
                    <RankedBar
                      framed={false}
                      testid={`sro-${series.id}`}
                      rows={rows}
                      nameKey="sro"
                      valueKey={series.valueKey}
                      onSelect={clickSro}
                      table={{
                        columns: series.columns,
                        rows: rows.map((r) => ({ ...r, id: r.sro })),
                        rowKey: "id",
                        onRow: clickSro,
                        testid: series.id === "rev" ? "sro-revenue-top10" : series.id === "growth" ? "sro-growth-top10" : "sro-achievement-low10",
                      }}
                    />
                  )}
                />
              )}

              {active === 5 && (
                <>
                  <Histogram
                    title="Pendency ageing"
                    testid="ws-pendency-ageing"
                    rows={bd.ageing || []}
                    nameKey="bucket"
                    valueKey="count"
                    table={{
                      columns: [{ key: "bucket", label: "Bucket" }, { key: "count", label: "Count" }],
                      rows: (bd.ageing || []).map((r) => ({ ...r, id: r.bucket })),
                      rowKey: "id",
                    }}
                  />
                  <CatBar
                    title="Rejection reasons"
                    testid="ws-rejection-reasons"
                    ariaLabel="Rejection reasons"
                    rows={bd.rejection_reasons || []}
                    nameKey="reason"
                    valueKey="count"
                    height={220}
                  />
                </>
              )}

              {active === 6 && (
                <CatBar
                  title="Waiting time by slot"
                  testid="ws-wait-slot"
                  rows={bd.wait_by_slot || []}
                  nameKey="slot"
                  valueKey="avg_wait"
                  table={{
                    columns: [{ key: "slot", label: "Slot" }, { key: "avg_wait", label: "Avg wait (min)" }],
                    rows: (bd.wait_by_slot || []).map((r) => ({ ...r, id: r.slot })),
                    rowKey: "id",
                  }}
                />
              )}

              {active === 7 && (
                <RankedBar
                  title="Registrations per officer"
                  testid="ws-officer-regs"
                  rows={bd.officer_table || []}
                  nameKey="officer"
                  valueKey="completed"
                  table={{
                    columns: [{ key: "officer", label: "Officer" }, { key: "completed", label: "Completed" }],
                    rows: (bd.officer_table || []).map((r) => ({ ...r, id: r.officer })),
                    rowKey: "id",
                  }}
                />
              )}

              {active === 8 && pick("RSK-01") && (
                <Panel title="Suspected undervaluation">
                  <div className="text-sm">Count {pick("RSK-01")?.value} · Exposure ₹ {pick("RSK-02")?.value} Cr</div>
                </Panel>
              )}

              {active === 9 && (
                <Panel
                  title="Geographic density"
                  subtitle="REG-16 density mode (achievement remains on Command Centre geo tab)"
                  actions={(
                    <button type="button" className="btn-ghost text-xs px-2 py-1" onClick={() => setMapMode((m) => (m === "density" ? "achievement" : "density"))}>
                      Map: {mapMode}
                    </button>
                  )}
                >
                  <MaharashtraMap
                    variant="choropleth"
                    points={mapMode === "density"
                      ? (bd.geo_density || []).map((r) => ({ name: r.name, density: r.density, achievement: 0 }))
                      : filteredGeo}
                    valueKey={mapMode === "density" ? "density" : "achievement"}
                    unit={mapMode === "density" ? "" : "%"}
                    scale={mapMode === "density"
                      ? [[0, "#DBEAFE"], [0.05, "#3B82F6"], [0.2, "#1E3A8A"]]
                      : [[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
                    onSelect={(p) => selectDistrict(p.name, p.division)}
                    active={drill.district}
                  />
                </Panel>
              )}

              {active === 12 && bd.recon && (
                <Waterfall
                  title="3-way recon (challan / bank / defaced)"
                  testid="ws-recon-waterfall"
                  rows={[
                    { step: "Challan", value: bd.recon.challan, kind: "total" },
                    { step: "Bank", value: bd.recon.bank, kind: "add" },
                    { step: "Defaced", value: bd.recon.defaced, kind: "add" },
                    { step: "Gap", value: bd.recon.gap, kind: "sub" },
                  ]}
                  table={{
                    columns: [{ key: "k", label: "Leg" }, { key: "v", label: "₹ Cr" }],
                    rows: [
                      { id: "Challan", k: "Challan", v: bd.recon.challan },
                      { id: "Bank", k: "Bank", v: bd.recon.bank },
                      { id: "Defaced", k: "Defaced", v: bd.recon.defaced },
                      { id: "Gap", k: "Gap", v: bd.recon.gap },
                    ],
                    rowKey: "id",
                  }}
                />
              )}

              {active === 14 && (
                <Pareto
                  title="Missing / incorrect fields"
                  testid="ws-missing-pareto"
                  rows={bd.missing_by_field || []}
                  nameKey="field"
                  valueKey="count"
                  table={{
                    columns: [
                      { key: "field", label: "Field" },
                      { key: "count", label: "Count" },
                      { key: "pct", label: "%" },
                    ],
                    rows: (bd.missing_by_field || []).map((r) => ({ ...r, id: r.field })),
                    rowKey: "id",
                  }}
                />
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
