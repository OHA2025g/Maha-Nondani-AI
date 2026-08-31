import React, { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useParams, useSearchParams } from "react-router-dom";
import api, { downloadExport } from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, DataTable, CHART, Badge } from "../components/kit";
import InsightPack from "../components/InsightPack";
import {
  SRO_WORKSPACES, IGR_DISTRICTS, IGR_DISTRICT_DIVISION, defaultSroOffice, matchSroOffice, sroWorkspacePath,
} from "../lib/modules";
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

export default function SroWorkspaces() {
  const { workspaceId } = useParams();
  const { user, previewDistrict, previewOffice, setPreviewDistrict, setPreviewOffice } = useAuth();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [searchParams, setSearchParams] = useSearchParams();
  const active = Math.min(7, Math.max(1, Number(workspaceId) || 1));
  const meta = SRO_WORKSPACES.find((w) => w.id === active);
  const isNativeSro = user?.role === "SRO";
  const nativeDistrict = user?.district || user?.jurisdiction?.district || "Pune";
  const nativeOffice = user?.office || user?.jurisdiction?.office || defaultSroOffice(nativeDistrict);
  const requestedDistrict = searchParams.get("district");
  const requestedOffice = searchParams.get("office");
  const hqDistrict = (requestedDistrict && IGR_DISTRICT_DIVISION[requestedDistrict])
    ? requestedDistrict
    : (previewDistrict && IGR_DISTRICT_DIVISION[previewDistrict] ? previewDistrict : "Pune");
  const district = isNativeSro ? nativeDistrict : hqDistrict;
  const division = IGR_DISTRICT_DIVISION[district] || user?.division || "Pune";
  const officeName = isNativeSro ? nativeOffice : (requestedOffice || previewOffice || defaultSroOffice(district));
  const [pack, setPack] = useState(null);
  const [sroRows, setSroRows] = useState([]);
  const [actions, setActions] = useState([]);
  const [assigning, setAssigning] = useState(null);

  const mine = matchSroOffice(sroRows, officeName, district);
  const code = mine?.code;
  const officeLabel = mine?.name || officeName;

  useEffect(() => {
    drill.setDrill({
      fy: drill.fy || "2025-26",
      geoLevel: "sro",
      geoKey: code || officeName,
      division,
      district,
      sro: code,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, officeName, division, district]);

  useEffect(() => {
    let cancelled = false;
    setPack(null);
    const qs = user?.role === "IGR-HQ"
      ? `?district=${encodeURIComponent(district)}&office=${encodeURIComponent(officeName)}`
      : "";
    const loadOne = (id) => api.get(`/certify/workspaces/${id}${qs}`).then((r) => r.data).catch((e) => {
      if (e.response?.status !== 429) throw e;
      return new Promise((resolve) => setTimeout(resolve, 1200)).then(() => api.get(`/certify/workspaces/${id}${qs}`).then((r) => r.data));
    });
    Promise.all((meta?.hqIds || []).map(loadOne))
      .then((packs) => { if (!cancelled) setPack(mergeWorkspacePacks(packs)); })
      .catch(() => { if (!cancelled) setPack({ error: true }); });
    return () => { cancelled = true; };
  }, [active, district, officeName, meta?.hqIds, user?.role]);

  useEffect(() => {
    api.get("/office/sros").then((r) => {
      const rows = Array.isArray(r.data) ? r.data : [];
      setSroRows(rows);
    }).catch(() => setSroRows([]));
  }, [district, officeName]);

  useEffect(() => {
    if (active !== 7) return undefined;
    api.get("/executive/overview").then((r) => {
      const rows = (r.data?.priority_actions || []).filter((a) => a.district === district);
      setActions(rows);
    }).catch(() => setActions([]));
    return undefined;
  }, [active, district]);

  const extras = pack?.extras || {};
  const geo = (extras.geo_breakdown || []).filter((r) => r.name === district || r.district === district);
  const districtOffices = (sroRows || []).filter((s) => s.district === district);
  const sroUtil = useMemo(() => {
    const extra = extras.sro_util || [];
    const hit = extra.filter((s) => s.code === code || s.name === mine?.name);
    if (hit.length) return hit;
    if (mine) return [mine];
    return extra.filter((s) => s.district === district).slice(0, 1);
  }, [extras.sro_util, code, mine, district]);
  const slaRows = useMemo(
    () => (extras.sla || []).filter((r) => !district || r.district === district),
    [extras.sla, district],
  );
  const slaStack = useMemo(() => {
    const statuses = [...new Set(slaRows.map((r) => r.status || "Unknown"))];
    const out = { name: officeLabel };
    statuses.forEach((s) => {
      out[s] = slaRows.filter((r) => (r.status || "Unknown") === s).length;
    });
    return statuses.length ? [out] : [];
  }, [slaRows, officeLabel]);
  const slaStatusKeys = useMemo(
    () => [...new Set(slaRows.map((r) => r.status || "Unknown"))],
    [slaRows],
  );

  if (user?.role === "DIG") return <Navigate to="/division" replace />;
  if (user?.role === "JDR") return <Navigate to="/district" replace />;
  if (user?.role && user.role !== "SRO" && user.role !== "IGR-HQ") {
    return <Navigate to="/" replace />;
  }

  const prev = active > 1 ? active - 1 : null;
  const next = active < 7 ? active + 1 : null;
  const hrefFor = (id) => toMetric(id, { fy: drill.fy || "2025-26", division, district, sro: code });
  const qsOffice = user?.role === "IGR-HQ" ? officeName : undefined;
  const qsDist = user?.role === "IGR-HQ" ? district : undefined;
  const exportPath = qsDist
    ? `/export/executive.pdf?district=${encodeURIComponent(qsDist)}&office=${encodeURIComponent(qsOffice || "")}`
    : "/export/executive.pdf";

  const assignAction = async (a, i) => {
    setAssigning(i);
    try {
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: "executive",
        severity: a.severity,
        division: a.division || division,
        district: a.district || district,
        metric: a.metric,
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from SRO action pack",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  return (
    <div data-testid="sro-workspace-page">
      <PageHeader
        testid="sro-ws-header"
        title={`${officeLabel} · ${meta?.name || `Workspace ${active}`}`}
        subtitle="SRO workspace · same catalog KPI IDs as HQ packs, scoped to this office."
        actions={(
          <div className="flex items-center gap-2">
            {user?.role === "IGR-HQ" && (
              <>
                <select
                  className="btn-ghost text-xs px-2 py-1.5"
                  value={district}
                  data-testid="sro-ws-district-picker"
                  onChange={(e) => {
                    const d = e.target.value;
                    const office = defaultSroOffice(d);
                    setPreviewDistrict?.(d);
                    setPreviewOffice?.(office);
                    setSearchParams({ district: d, office });
                  }}
                >
                  {IGR_DISTRICTS.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
                <select
                  className="btn-ghost text-xs px-2 py-1.5"
                  value={mine?.name || officeName}
                  data-testid="sro-ws-office-picker"
                  onChange={(e) => {
                    const name = e.target.value;
                    setPreviewOffice?.(name);
                    setSearchParams({ district, office: name });
                  }}
                >
                  {(districtOffices.length ? districtOffices : [{ name: officeName }]).map((s) => (
                    <option key={s.name} value={s.name}>{s.name}</option>
                  ))}
                </select>
              </>
            )}
            {prev && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={sroWorkspacePath(prev, qsDist, qsOffice)} data-testid="sro-ws-prev">
                ← {SRO_WORKSPACES.find((w) => w.id === prev)?.short}
              </Link>
            )}
            {next && (
              <Link className="btn-ghost text-xs px-2 py-1.5" to={sroWorkspacePath(next, qsDist, qsOffice)} data-testid="sro-ws-next">
                {SRO_WORKSPACES.find((w) => w.id === next)?.short} →
              </Link>
            )}
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport(exportPath, "sro_brief.pdf")}>
              <Download size={13} /> Brief
            </button>
          </div>
        )}
      />

      <div className="flex items-center gap-3 text-sm mb-4">
        <Link className="text-xs text-[var(--primary)]" to={qsDist ? `/sro?district=${encodeURIComponent(qsDist)}&office=${encodeURIComponent(qsOffice || "")}` : "/sro"}>
          ← SRO Command Centre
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

          {active === 1 && geo.length > 0 && (
            <Panel testid="sro-ws-geo" title={district} subtitle="Map clipped to this district">
              <MaharashtraMap
                variant="choropleth"
                clipToPoints
                mapTitle={`${officeLabel} · OFFICE`}
                points={geo}
                valueKey="achievement"
                unit="%"
                active={district}
                onSelect={() => {}}
                scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
              />
            </Panel>
          )}

          {active === 2 && (
            <div className="grid lg:grid-cols-2 gap-4">
              <RankedBar
                testid="sro-ws-league"
                title="Office utilisation"
                subtitle="CAP-02 grain"
                ariaLabel="Office utilisation"
                rows={sroUtil.map((r) => ({ name: r.code || r.name, value: r.utilisation }))}
              />
              <DataTable
                testid="sro-ws-capacity-table"
                rowKey="code"
                rows={[...sroUtil]}
                columns={[
                  { key: "code", label: "Code" },
                  { key: "name", label: "Office" },
                  { key: "utilisation", label: "Util %" },
                  { key: "backlog", label: "Backlog" },
                ]}
              />
            </div>
          )}

          {active === 3 && (
            <div className="grid gap-4" data-testid="sro-ws-sro-command">
              {sroUtil.length > 0 && (
                <div className="grid lg:grid-cols-2 gap-4">
                  <CatBar
                    title="Utilisation"
                    subtitle="CAP-02 grain · dashed line = 100%"
                    testid="sro-ws-sro-util"
                    rows={sroUtil}
                    nameKey="name"
                    valueKey="utilisation"
                    referenceY={100}
                  />
                  <CatBar
                    title="Wait P50"
                    subtitle="SRV-04 grain · minutes"
                    testid="sro-ws-sro-wait"
                    rows={sroUtil}
                    nameKey="name"
                    valueKey="wait_p50"
                  />
                </div>
              )}
              <DataTable
                testid="sro-ws-sro-table"
                rowKey="code"
                rows={[...sroUtil]}
                columns={[
                  { key: "code", label: "Code" },
                  { key: "name", label: "Office" },
                  { key: "utilisation", label: "Util %" },
                  { key: "wait_p50", label: "Wait P50" },
                  { key: "wait_p90", label: "Wait P90" },
                  { key: "backlog", label: "Backlog" },
                ]}
              />
            </div>
          )}

          {active === 4 && (
            <div className="grid gap-4" data-testid="sro-ws-pendency">
              {slaStack.length > 0 && (
                <StackedBar
                  title="Open cases / SLA"
                  subtitle="PEN family grain · this office district"
                  testid="sro-ws-sla"
                  rows={slaStack}
                  stackKeys={slaStatusKeys}
                />
              )}
              <DataTable
                testid="sro-ws-pendency-table"
                rowKey="id"
                rows={slaRows.map((r, i) => ({ ...r, id: `${r.title || "case"}-${i}` }))}
                columns={[
                  { key: "title", label: "Case" },
                  { key: "status", label: "Status" },
                  { key: "district", label: "District" },
                ]}
              />
            </div>
          )}

          {active === 5 && (
            <div className="grid lg:grid-cols-2 gap-4" data-testid="sro-ws-risk">
              <RankedBar
                testid="sro-ws-risk-league"
                title="District risk index"
                subtitle="RSK-03 grain"
                ariaLabel="District risk"
                rows={geo.map((r) => ({ name: r.name, value: r.risk_index }))}
              />
              <DataTable
                testid="sro-ws-refund-cases"
                rowKey="id"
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
              testid="sro-ws-funnel"
              rows={extras.online_funnel}
              nameKey="step"
              valueKey="n"
              onSelect={(r) => drill.setSlice("funnelStep", r.step || r.name)}
            />
          )}

          {active === 7 && (
            <div className="grid md:grid-cols-2 gap-4" data-testid="sro-ws-actions">
              {actions.map((a, i) => (
                <div key={i} className="panel p-5 flex items-start gap-4">
                  <AlertTriangle size={18} className="text-[var(--saffron)] mt-1" />
                  <div className="flex-1">
                    <Badge status={a.severity} />
                    <button
                      type="button"
                      className="block text-sm font-medium mt-2 text-left"
                      onClick={() => drill.setDrill({
                        geoLevel: "sro",
                        geoKey: code || officeName,
                        district,
                        division,
                        sro: code,
                        metricId: ACTION_METRIC[a.metric] || "REV-08",
                      })}
                    >
                      {a.title}
                    </button>
                    <button className="btn-ghost px-3 py-1 text-[11px] mt-3" disabled={assigning === i}
                      onClick={() => assignAction(a, i)}>
                      {assigning === i ? "Assigning…" : "Take action"}
                    </button>
                  </div>
                </div>
              ))}
              {!actions.length && <div className="text-sm text-[var(--text-3)]">No priority actions in this district.</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
