import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area,
} from "recharts";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, DataTable, CHART, tooltipStyle } from "../components/kit";
import { EXECUTIVE_WORKSPACES, workspacePath } from "../lib/modules";
import { useDrill } from "../lib/drillContext";
import { workspaceDeepLink } from "../lib/drillLinks";
import MaharashtraMap from "../components/MaharashtraMap";
import { misQueryString } from "../components/MisFilters";

/** PDF Executive workspace page — opened from Command Centre sidebar submenu */
export default function ExecutiveWorkspaces() {
  const { workspaceId } = useParams();
  const drill = useDrill();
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
  }, [active, drill.district, drill.fy, drill.geoLevel, drill.geoKey]); // drill object identity changes each render

  const bd = mis?.breakdowns || {};
  const misItems = (mis?.sections || []).flatMap((s) => s.items || []);
  const pick = (id) => misItems.find((i) => i.id === id);

  const clickSro = (r) => {
    if (!r?.sro) return;
    drill.setDrill({ geoLevel: "sro", geoKey: r.sro, district: r.district, division: r.division });
  };

  return (
    <div data-testid="exec-workspace-page">
      <PageHeader
        testid="exec-ws-header"
        title={ws?.workspace?.name || meta?.name || `Workspace ${active}`}
        subtitle="Command Centre workspace · click a KPI or table row to drill and link dependents."
        actions={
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
        }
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
              />
            ))}
          </div>
          {filteredGeo.length > 0 && active === 1 && (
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
          {filteredGeo.length > 0 && active !== 1 && (
            <Panel title="Breakdown by district" subtitle="Dependent visual · click to drill">
              <DataTable testid="ws-geo-breakdown-table" rowKey="name" rows={filteredGeo} onRow={(r) => selectDistrict(r.name, r.division)} columns={[
                { key: "name", label: "District" },
                { key: "division", label: "Division" },
                { key: "revenue_cr", label: "₹ Cr" },
                { key: "achievement", label: "Ach %" },
              ]} />
            </Panel>
          )}
          {extras.bridge && (
            <Panel title="Revenue bridge" subtitle="Click a component">
              <DataTable rowKey="step" rows={extras.bridge} onRow={(r) => drill.setSlice("bridgeStep", r.step)} columns={[
                { key: "step", label: "Component" },
                { key: "value", label: "₹ Cr" },
              ]} />
            </Panel>
          )}
          {extras.instrument_mix && (
            <Panel title="Instrument mix" subtitle="Click an article">
              <DataTable rowKey="article" rows={extras.instrument_mix} onRow={(r) => drill.setSlice("article", r.article)} columns={[
                { key: "article", label: "Article" }, { key: "share", label: "Share %" },
              ]} />
            </Panel>
          )}
          {extras.online_funnel && (
            <Panel title="Online funnel" subtitle="Click a step">
              <DataTable rowKey="step" rows={extras.online_funnel} onRow={(r) => drill.setSlice("funnelStep", r.step)} columns={[
                { key: "step", label: "Step" }, { key: "n", label: "Count" },
              ]} />
            </Panel>
          )}
          {extras.sro_util && (
            <Panel title="SRO utilisation" subtitle="Click an office">
              <DataTable rowKey="code" rows={extras.sro_util} onRow={(r) => drill.setDrill({
                geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division,
              })} columns={[
                { key: "name", label: "SRO" }, { key: "district", label: "District" }, { key: "utilisation", label: "Util %" },
              ]} />
            </Panel>
          )}
          {Array.isArray(extras.zones) && extras.zones.length > 0 && (
            <Panel title="ASR zones">
              <DataTable rowKey="name" rows={extras.zones} onRow={(r) => selectDistrict(r.name, r.division)} columns={[
                { key: "name", label: "Zone / district" }, { key: "risk_index", label: "Risk" },
              ]} />
            </Panel>
          )}
          {extras.payment_feed_rows != null && (
            <Panel title="Challan / defacement">
              <div className="text-sm mb-2">{extras.payment_feed_rows} payment_feed rows · {extras.reconcile_note}</div>
              <DataTable rowKey="id" rows={extras.sample || []} onRow={(r) => selectDistrict(r.district)} columns={[
                { key: "id", label: "ID" },
                { key: "district", label: "District" },
                { key: "value", label: "Value" },
              ]} />
            </Panel>
          )}
          {extras.incidents && (
            <Panel title="Incidents / continuity">
              <DataTable rowKey="id" rows={extras.incidents} onRow={(r) => {
                drill.setSlice("system", r.title);
                drill.setDrill({ metricId: "SYS-01" });
              }} columns={[
                { key: "id", label: "ID" },
                { key: "title", label: "Title" },
                { key: "severity", label: "Sev" },
                { key: "mttr_min", label: "MTTR min" },
              ]} />
            </Panel>
          )}
          {extras.recovery && (
            <Panel title="Recovery stages">
              <DataTable rowKey="stage" rows={extras.recovery} onRow={(r) => drill.setSlice("recoveryStage", r.stage)} columns={[
                { key: "stage", label: "Stage" }, { key: "cr", label: "₹ Cr" },
              ]} />
            </Panel>
          )}
          {Array.isArray(extras.sla) && extras.sla.length > 0 && (
            <Panel title="Open cases / SLA">
              <DataTable rowKey="title" rows={extras.sla} onRow={(r) => selectDistrict(r.district)} columns={[
                { key: "title", label: "Title" },
                { key: "status", label: "Status" },
                { key: "district", label: "District" },
              ]} />
            </Panel>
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
                    />
                  ))}
                </div>
              )}
              {active === 2 && bd.duty_stack && (
                <Panel title="Stamp duty, registration fees, cess" subtitle="Sandbox fact mart">
                  <ResponsiveContainer width="100%" height={220}>
                    <BarChart data={bd.duty_stack}>
                      <CartesianGrid stroke={CHART.grid} vertical={false} />
                      <XAxis dataKey="step" stroke={CHART.axis} fontSize={11} />
                      <YAxis stroke={CHART.axis} fontSize={11} />
                      <Tooltip {...tooltipStyle} />
                      <Bar dataKey="value" fill={CHART.gold} name="₹ Cr" />
                    </BarChart>
                  </ResponsiveContainer>
                  <DataTable rowKey="fy" rows={mis.related?.revenue_by_fy || []} columns={[
                    { key: "fy", label: "FY" }, { key: "revenue_cr", label: "₹ Cr" },
                  ]} />
                </Panel>
              )}
              {active === 3 && (
                <>
                  <Panel title="Registrations over time">
                    <ResponsiveContainer width="100%" height={220}>
                      <AreaChart data={bd.volume_series || []}>
                        <CartesianGrid stroke={CHART.grid} vertical={false} />
                        <XAxis dataKey="month" stroke={CHART.axis} fontSize={11} />
                        <YAxis stroke={CHART.axis} fontSize={11} />
                        <Tooltip {...tooltipStyle} />
                        <Area type="monotone" dataKey="count" stroke={CHART.primary} fill={CHART.primary} fillOpacity={0.25} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </Panel>
                  <Panel title="Seasonal demand (peak months highlighted)">
                    <DataTable rowKey="month" rows={bd.seasonal || []} columns={[
                      { key: "month", label: "Month" },
                      { key: "count", label: "Regs" },
                      { key: "peak", label: "Peak", render: (r) => r.peak ? "Yes" : "" },
                    ]} />
                  </Panel>
                  {bd.urban_rural && (
                    <Panel title="Rural vs urban">
                      <DataTable rowKey="segment" rows={bd.urban_rural} columns={[
                        { key: "segment", label: "Segment" },
                        { key: "registrations", label: "Regs" },
                        { key: "revenue_cr", label: "₹ Cr" },
                      ]} />
                    </Panel>
                  )}
                </>
              )}
              {active === 4 && (
                <>
                  <Panel title="Top 10 revenue SROs" subtitle="Registration high contributing areas">
                    <DataTable testid="sro-revenue-top10" rowKey="sro" rows={bd.sro_revenue_top10 || []} onRow={clickSro} columns={[
                      { key: "sro", label: "SRO" },
                      { key: "district", label: "District" },
                      { key: "revenue_cr", label: "₹ Cr" },
                    ]} />
                  </Panel>
                  <Panel title="Top 10 SRO growth" subtitle="vs prior FY">
                    <DataTable testid="sro-growth-top10" rowKey="sro" rows={bd.sro_growth_top10 || []} onRow={clickSro} columns={[
                      { key: "sro", label: "SRO" },
                      { key: "district", label: "District" },
                      { key: "growth_pct", label: "Growth %" },
                      { key: "rev_cr", label: "₹ Cr" },
                    ]} />
                  </Panel>
                  <Panel title="Lowest achievement offices">
                    <DataTable testid="sro-achievement-low10" rowKey="sro" rows={bd.sro_achievement_low10 || []} onRow={clickSro} columns={[
                      { key: "sro", label: "SRO" },
                      { key: "district", label: "District" },
                      { key: "achievement", label: "Ach %" },
                    ]} />
                  </Panel>
                </>
              )}
              {active === 5 && (
                <>
                  <Panel title="Pendency ageing">
                    <DataTable rowKey="bucket" rows={bd.ageing || []} columns={[
                      { key: "bucket", label: "Bucket" }, { key: "count", label: "Count" },
                    ]} />
                  </Panel>
                  <Panel title="Rejection reasons">
                    <ResponsiveContainer width="100%" height={220}>
                      <BarChart data={bd.rejection_reasons || []}>
                        <CartesianGrid stroke={CHART.grid} vertical={false} />
                        <XAxis dataKey="reason" stroke={CHART.axis} fontSize={10} />
                        <YAxis stroke={CHART.axis} fontSize={11} />
                        <Tooltip {...tooltipStyle} />
                        <Bar dataKey="count" fill={CHART.red} />
                      </BarChart>
                    </ResponsiveContainer>
                  </Panel>
                </>
              )}
              {active === 6 && (
                <Panel title="Waiting time by slot">
                  <DataTable rowKey="slot" rows={bd.wait_by_slot || []} columns={[
                    { key: "slot", label: "Slot" }, { key: "avg_wait", label: "Avg wait (min)" },
                  ]} />
                </Panel>
              )}
              {active === 7 && (
                <Panel title="Registrations per officer">
                  <DataTable rowKey="officer" rows={bd.officer_table || []} columns={[
                    { key: "officer", label: "Officer" }, { key: "completed", label: "Completed" },
                  ]} />
                </Panel>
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
                  actions={
                    <button type="button" className="btn-ghost text-xs px-2 py-1" onClick={() => setMapMode((m) => m === "density" ? "achievement" : "density")}>
                      Map: {mapMode}
                    </button>
                  }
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
                <Panel title="3-way recon (challan / bank / defaced)">
                  <DataTable rowKey="k" rows={[
                    { k: "Challan", v: bd.recon.challan },
                    { k: "Bank", v: bd.recon.bank },
                    { k: "Defaced", v: bd.recon.defaced },
                    { k: "Gap", v: bd.recon.gap },
                  ]} columns={[{ key: "k", label: "Leg" }, { key: "v", label: "₹ Cr" }]} />
                </Panel>
              )}
              {active === 14 && (
                <Panel title="Missing / incorrect fields">
                  <DataTable rowKey="field" rows={bd.missing_by_field || []} columns={[
                    { key: "field", label: "Field" },
                    { key: "count", label: "Count" },
                    { key: "pct", label: "%" },
                  ]} />
                </Panel>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
