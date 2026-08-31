import React, { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useParams, useSearchParams } from "react-router-dom";
import api, { downloadExport } from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, DataTable, CHART, Badge } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { DIVISION_WORKSPACES, IGR_DIVISIONS, divisionWorkspacePath } from "../lib/modules";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { ACTION_METRIC } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import MaharashtraMap from "../components/MaharashtraMap";
import RankedBar from "@/components/viz/RankedBar";
import CatBar from "@/components/viz/CatBar";
import Funnel from "@/components/viz/Funnel";
import StackedBar from "@/components/viz/StackedBar";
import { Download, AlertTriangle } from "lucide-react";

function mergeWorkspacePacks(packs) {
  const tiles = [];
  const seen = new Set();
  const extras = {};
  packs.forEach((p) => {
    (p?.tiles || []).forEach((t) => {
      if (!t?.id || seen.has(t.id)) return;
      seen.add(t.id);
      tiles.push(t);
    });
    Object.assign(extras, p?.extras || {});
  });
  return { tiles, extras, scope_key: packs.find((p) => p?.scope_key)?.scope_key };
}

export default function DivisionWorkspaces() {
  const { workspaceId } = useParams();
  const { user, setPreviewDivision } = useAuth();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [searchParams, setSearchParams] = useSearchParams();
  const active = Math.min(7, Math.max(1, Number(workspaceId) || 1));
  const meta = DIVISION_WORKSPACES.find((w) => w.id === active);
  const nativeDivision = user?.division || user?.jurisdiction?.division || "Pune";
  const isNativeDig = user?.role === "DIG";
  const division = isNativeDig ? nativeDivision : (searchParams.get("division") || "Pune");
  const [pack, setPack] = useState(null);
  const [actions, setActions] = useState([]);
  const [assigning, setAssigning] = useState(null);

  useEffect(() => {
    drill.setDrill({
      fy: drill.fy || "2025-26",
      geoLevel: "division",
      geoKey: division,
      division,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [division]);

  useEffect(() => {
    let cancelled = false;
    setPack(null);
    const qs = user?.role === "IGR-HQ" ? `?division=${encodeURIComponent(division)}` : "";
    const loadOne = (id) => api.get(`/certify/workspaces/${id}${qs}`).then((r) => r.data).catch((e) => {
      if (e.response?.status !== 429) throw e;
      return new Promise((resolve) => setTimeout(resolve, 1200)).then(() => api.get(`/certify/workspaces/${id}${qs}`).then((r) => r.data));
    });
    Promise.all((meta?.hqIds || []).map(loadOne))
      .then((packs) => { if (!cancelled) setPack(mergeWorkspacePacks(packs)); })
      .catch(() => { if (!cancelled) setPack({ error: true }); });
    return () => { cancelled = true; };
  }, [active, division, meta?.hqIds, user?.role]);

  useEffect(() => {
    if (active !== 7) return undefined;
    api.get("/executive/overview").then((r) => {
      const rows = (r.data?.priority_actions || []).filter((a) => !division || a.division === division);
      setActions(rows);
    }).catch(() => setActions([]));
    return undefined;
  }, [active, division]);

  const extras = pack?.extras || {};
  const geo = (extras.geo_breakdown || []).filter((r) => !division || r.division === division);
  const sroUtil = (extras.sro_util || []).filter((s) => !division || s.division === division);
  const slaRows = useMemo(() => extras.sla || [], [extras.sla]);
  const leagueRows = useMemo(
    () => [...geo].sort((a, b) => (b.achievement || 0) - (a.achievement || 0)),
    [geo],
  );
  const riskRows = useMemo(
    () => [...geo].sort((a, b) => (b.risk_index || 0) - (a.risk_index || 0)),
    [geo],
  );
  const slaStack = useMemo(() => {
    const rows = slaRows;
    const districts = [...new Set(rows.map((r) => r.district || "Unknown"))].slice(0, 8);
    const statuses = [...new Set(rows.map((r) => r.status || "Unknown"))];
    return districts.map((d) => {
      const out = { name: d };
      statuses.forEach((s) => {
        out[s] = rows.filter((r) => (r.district || "Unknown") === d && (r.status || "Unknown") === s).length;
      });
      return out;
    });
  }, [slaRows]);
  const slaStatusKeys = useMemo(
    () => [...new Set(slaRows.map((r) => r.status || "Unknown"))],
    [slaRows],
  );

  if (user?.role === "JDR") {
    return <Navigate to="/district" replace />;
  }
  if (user?.role === "SRO") {
    return <Navigate to="/sro" replace />;
  }
  if (user?.role && user.role !== "DIG" && user.role !== "IGR-HQ") {
    return <Navigate to="/" replace />;
  }

  const prev = active > 1 ? active - 1 : null;
  const next = active < 7 ? active + 1 : null;
  const hrefFor = (id) => toMetric(id, { fy: drill.fy || "2025-26", division });
  const qsDiv = user?.role === "IGR-HQ" ? division : undefined;
  const exportPath = `/export/executive.pdf${qsDiv ? `?division=${encodeURIComponent(qsDiv)}` : ""}`;

  const assignAction = async (a, i) => {
    setAssigning(i);
    try {
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: "executive",
        severity: a.severity,
        division: a.division,
        district: a.district,
        metric: a.metric,
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from division action pack",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  return (
    <div data-testid="div-workspace-page">
      <PageHeader
        testid="div-ws-header"
        title={`${division} · ${meta?.name || `Workspace ${active}`}`}
        subtitle="Division workspace · same catalog KPI IDs as HQ packs, scoped to this division."
        actions={(
          <div className="flex items-center gap-2">
            {user?.role === "IGR-HQ" && (
              <select
                className="btn-ghost text-xs px-2 py-1.5"
                value={division}
                data-testid="division-picker"
                onChange={(e) => {
                  const d = e.target.value;
                  setPreviewDivision?.(d);
                  setSearchParams({ division: d });
                }}
              >
                {IGR_DIVISIONS.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            )}
            {prev && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={divisionWorkspacePath(prev, qsDiv)} data-testid="div-ws-prev">
                ← {DIVISION_WORKSPACES.find((w) => w.id === prev)?.short}
              </Link>
            )}
            {next && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={divisionWorkspacePath(next, qsDiv)} data-testid="div-ws-next">
                {DIVISION_WORKSPACES.find((w) => w.id === next)?.short} →
              </Link>
            )}
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport(exportPath, "division_brief.pdf")}>
              <Download size={13} /> Brief
            </button>
          </div>
        )}
      />

      <div className="flex items-center gap-3 text-sm mb-4">
        <Link className="text-xs text-[var(--primary)]" to={qsDiv ? `/division?division=${encodeURIComponent(qsDiv)}` : "/division"}>
          ← Division Command Centre
        </Link>
        <span className="text-[var(--text-3)] text-xs">Workspace {active} of 7 · HQ analogue {meta?.hqIds?.join(", ")}</span>
      </div>

      {!pack ? <Loader label="Loading workspace…" /> : pack.error ? (
        <div className="text-sm text-[var(--crit)]">Failed to load workspace</div>
      ) : (
        <div className="grid gap-4">
          <InsightPack module="workspace" data={pack} extra={{ label: meta?.name, geo }} />
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {(pack.tiles || []).map((t) => (
              <KpiCard
                key={t.id}
                testid={`ws-kpi-${t.id}`}
                label={t.meta?.label || t.id}
                value={t.value != null ? (typeof t.value === "number" && t.value > 1000 ? t.value.toLocaleString() : t.value) : "—"}
                meta={t.meta}
                accent={t.meta?.certify_match ? CHART.green : CHART.primary}
                selected={drill.metricId === t.id}
                onExplain={() => drill.setMetricId(t.id)}
                href={hrefFor(t.id)}
                spark={t.spark}
              />
            ))}
          </div>

          {(active === 1 || active === 2) && geo.length > 0 && (
            <Panel testid="div-ws-geo" title="Districts in this division" subtitle="Clipped map · catalog grain is district">
              <MaharashtraMap
                variant="choropleth"
                clipToPoints
                mapTitle={`${division} · DISTRICTS`}
                points={geo}
                valueKey="achievement"
                unit="%"
                active={drill.district}
                onSelect={(p) => drill.setDrill({ geoLevel: "district", geoKey: p.name, division, district: p.name })}
                scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
              />
            </Panel>
          )}

          {active === 2 && (
            <div className="grid lg:grid-cols-2 gap-4">
              <RankedBar
                testid="div-ws-league"
                title="District achievement"
                subtitle="Click a district"
                ariaLabel="District achievement"
                rows={leagueRows.map((r) => ({ name: r.name, value: r.achievement }))}
                onSelect={(r) => r?.name && drill.setDrill({ geoLevel: "district", geoKey: r.name, division, district: r.name })}
              />
              <DataTable
                testid="div-ws-district-table"
                rowKey="name"
                onRow={(r) => drill.setDrill({ geoLevel: "district", geoKey: r.name, division, district: r.name })}
                rows={leagueRows}
                columns={[
                  { key: "name", label: "District" },
                  { key: "revenue_cr", label: "₹ Cr" },
                  { key: "achievement", label: "Ach %" },
                ]}
              />
            </div>
          )}

          {active === 3 && (
            <div className="grid gap-4" data-testid="div-ws-sro-command">
              {sroUtil.length > 0 && (
                <div className="grid lg:grid-cols-2 gap-4">
                  <CatBar
                    title="SRO utilisation"
                    subtitle="CAP-02 grain · dashed line = 100%"
                    testid="div-ws-sro-util"
                    rows={sroUtil}
                    nameKey="name"
                    valueKey="utilisation"
                    referenceY={100}
                    onSelect={(r) => drill.setDrill({
                      geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division || division,
                    })}
                  />
                  <CatBar
                    title="SRO wait P50"
                    subtitle="SRV-04 grain · minutes"
                    testid="div-ws-sro-wait"
                    rows={sroUtil}
                    nameKey="name"
                    valueKey="wait_p50"
                    onSelect={(r) => drill.setDrill({
                      geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division || division,
                    })}
                  />
                </div>
              )}
              <DataTable
                testid="div-ws-sro-table"
                rowKey="code"
                onRow={(r) => drill.setDrill({
                  geoLevel: "sro", geoKey: r.code, district: r.district, division: r.division || division,
                })}
                rows={[...sroUtil].sort((a, b) => (b.utilisation || 0) - (a.utilisation || 0))}
                columns={[
                  { key: "code", label: "Code" },
                  { key: "name", label: "Office" },
                  { key: "district", label: "District" },
                  { key: "utilisation", label: "Util %" },
                  { key: "wait_p50", label: "Wait P50" },
                  { key: "wait_p90", label: "Wait P90" },
                  { key: "backlog", label: "Backlog" },
                ]}
              />
            </div>
          )}

          {active === 4 && (
            <div className="grid gap-4" data-testid="div-ws-pendency">
              {slaStack.length > 0 && (
                <StackedBar
                  title="Open cases / SLA"
                  subtitle="PEN family grain · district in this division"
                  testid="div-ws-sla"
                  rows={slaStack}
                  stackKeys={slaStatusKeys}
                  onSelect={(r) => r?.name && drill.setDrill({ geoLevel: "district", geoKey: r.name, division, district: r.name })}
                />
              )}
              <DataTable
                testid="div-ws-pendency-table"
                rowKey="name"
                onRow={(r) => drill.setDrill({ geoLevel: "district", geoKey: r.name, division, district: r.name })}
                rows={[...geo].sort((a, b) => (b.pendency || 0) - (a.pendency || 0))}
                columns={[
                  { key: "name", label: "District" },
                  { key: "pendency", label: "Pendency" },
                  { key: "achievement", label: "Ach %" },
                ]}
              />
            </div>
          )}

          {active === 5 && (
            <div className="grid lg:grid-cols-2 gap-4" data-testid="div-ws-risk">
              <RankedBar
                testid="div-ws-risk-league"
                title="District risk index"
                subtitle="RSK-03 grain"
                ariaLabel="District risk in division"
                rows={riskRows.map((r) => ({ name: r.name, value: r.risk_index }))}
                onSelect={(r) => r?.name && drill.setDrill({ geoLevel: "district", geoKey: r.name, division, district: r.name })}
              />
              <DataTable
                testid="div-ws-refund-cases"
                rowKey="id"
                onRow={(r) => r.district && drill.setDrill({ geoLevel: "district", geoKey: r.district, division, district: r.district })}
                rows={slaRows.map((r, i) => ({ ...r, id: `${r.title || "case"}-${i}` }))}
                columns={[
                  { key: "title", label: "Case" },
                  { key: "status", label: "Status" },
                  { key: "district", label: "District" },
                ]}
              />
            </div>
          )}

          {active === 6 && extras.online_funnel && (
            <Funnel
              title="Citizen appointment funnel"
              subtitle="SRV / CIT grain · sandbox journey steps"
              testid="div-ws-funnel"
              rows={extras.online_funnel}
              nameKey="step"
              valueKey="n"
              onSelect={(r) => drill.setSlice("funnelStep", r.step || r.name)}
            />
          )}

          {active === 7 && (
            <div className="grid md:grid-cols-2 gap-4" data-testid="div-ws-actions">
              {actions.map((a, i) => (
                <div key={i} className="panel p-5 flex items-start gap-4">
                  <AlertTriangle size={18} className="text-[var(--saffron)] mt-1" />
                  <div className="flex-1">
                    <Badge status={a.severity} />
                    <button
                      type="button"
                      className="block text-sm font-medium mt-2 text-left"
                      onClick={() => drill.setDrill({
                        geoLevel: "district",
                        geoKey: a.district,
                        district: a.district,
                        division,
                        metricId: ACTION_METRIC[a.metric] || "REV-08",
                      })}
                    >
                      {a.title}
                    </button>
                    <button className="btn-ghost px-3 py-1 text-[11px] mt-3" disabled={assigning === i}
                      onClick={() => assignAction(a, i)}>
                      {assigning === i ? "Assigning…" : "Assign to JDR"}
                    </button>
                  </div>
                </div>
              ))}
              {!actions.length && <div className="text-sm text-[var(--text-3)]">No priority actions in this division.</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
