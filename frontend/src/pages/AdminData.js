import React, { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import api from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader, Panel, Loader, Badge, TabNav, DataTable } from "../components/kit";
import InsightPack from "../components/InsightPack";
import RankedBar from "@/components/viz/RankedBar";
import NodeLink from "@/components/viz/NodeLink";
import Pareto from "@/components/viz/Pareto";

const TABS = [
  { id: "connectors", label: "Connectors" },
  { id: "csv", label: "CSV Wizard" },
  { id: "dq", label: "Data Quality" },
  { id: "catalog", label: "Catalog & Rules" },
];

export default function AdminData() {
  const { user } = useAuth();
  const [tab, setTab] = useState("connectors");
  const [connectors, setConnectors] = useState([]);
  const [dq, setDq] = useState(null);
  const [catalog, setCatalog] = useState(null);
  const [rules, setRules] = useState([]);
  const [preview, setPreview] = useState(null);
  const [mapping, setMapping] = useState({});
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(null);

  const load = async () => {
    const [c, d, cat, r] = await Promise.all([
      api.get("/ingest/connectors"),
      api.get("/ingest/data-quality"),
      api.get("/ingest/catalog"),
      api.get("/ingest/validation-rules"),
    ]);
    setConnectors(c.data.connectors || []);
    setDq(d.data);
    setCatalog(cat.data);
    setRules(r.data.rules || []);
  };

  useEffect(() => {
    if (user?.role !== "IGR-HQ") return;
    load().catch(() => {});
  }, [user?.role]);

  if (user && user.role !== "IGR-HQ") return <Navigate to="/" replace />;

  const sync = async (id) => {
    setBusy(id);
    try {
      const { data } = await api.post(`/ingest/connectors/${id}/sync`);
      setMsg(`${id}: ${data.status} · ${data.rows} rows`);
      load();
    } finally { setBusy(null); }
  };

  const onFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    const { data } = await api.post("/ingest/csv/preview", fd, { headers: { "Content-Type": "multipart/form-data" } });
    setPreview(data);
    const map = {};
    (data.columns || []).forEach((c) => { map[c] = c; });
    setMapping(map);
  };

  const confirm = async () => {
    const { data } = await api.post("/ingest/csv/confirm", {
      preview_id: preview.preview_id,
      mapping,
      target: "districts",
    });
    setMsg(`Wrote ${data.written} rows · errors ${data.errors?.length || 0}`);
  };

  if (!dq) return <Loader label="Loading data admin…" />;

  return (
    <div>
      <PageHeader testid="admin-data-header" title="Data & Connectors"
        subtitle="ETL fixtures + Phase B dual-run → promote live. Sync alone never marks live." />
      {msg && <div className="text-sm text-[var(--primary)] mb-3">{msg}</div>}
      <InsightPack module="admin-data" extra={{ connectors, dq }} />
      <TabNav tabs={TABS} active={tab} onChange={setTab} />

      {tab === "connectors" && (
        <Panel title="Connectors" subtitle={`${connectors.filter((c) => c.status === "live").length} live · ${connectors.filter((c) => c.status === "live-candidate").length} candidates`}>
          <div className="space-y-2">
            {connectors.map((c) => (
              <div key={c.id} className="flex items-center justify-between panel p-3 text-sm">
                <div>
                  <div className="font-medium">{c.name}</div>
                  <div className="text-[10px] text-[var(--text-3)]">
                    {c.refresh} · {c.last_sync || "never synced"}
                    {c.dual_run_status ? ` · dual-run ${c.dual_run_status}` : ""}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge status={c.status === "live" ? "On Track" : "Pending"}>{c.status}</Badge>
                  <button disabled={busy === c.id} className="btn-ghost text-[11px] px-2 py-1"
                    onClick={async () => {
                      setBusy(c.id);
                      try {
                        const { data } = await api.post(`/phase-b/dual-run/${c.id}`);
                        setMsg(`${c.id} dual-run: ${data.compare?.status}`);
                        load();
                      } catch (e) {
                        setMsg(e.response?.data?.detail || e.message);
                      } finally { setBusy(null); }
                    }}>Dual-run</button>
                  <button disabled={busy === c.id || c.dual_run_status !== "match" || c.status === "live"}
                    className="btn-ghost text-[11px] px-2 py-1"
                    onClick={async () => {
                      setBusy(c.id);
                      try {
                        const { data } = await api.post(`/phase-b/promote/${c.id}`);
                        setMsg(`${c.id} → ${data.status}`);
                        load();
                      } catch (e) {
                        setMsg(e.response?.data?.detail || e.message);
                      } finally { setBusy(null); }
                    }}>Promote</button>
                  <button disabled={busy === c.id} className="btn-primary text-[11px] px-2 py-1" onClick={() => sync(c.id)}>
                    {busy === c.id ? "…" : "Sync"}
                  </button>
                </div>
              </div>
            ))}
          </div>
          <button className="btn-ghost text-xs px-3 py-1.5 mt-3" onClick={async () => {
            const { data } = await api.post("/ingest/etl/run");
            setMsg(`ETL job ${data.id} · ${data.steps?.length} steps`);
            load();
          }}>Run ETL batch</button>
        </Panel>
      )}

      {tab === "csv" && (
        <Panel title="Column-mapping wizard">
          <input type="file" accept=".csv" onChange={onFile} className="text-sm mb-3" />
          {preview && (
            <div>
              <div className="text-xs text-[var(--text-3)] mb-2">Map CSV columns → target fields</div>
              {(preview.columns || []).map((c) => (
                <div key={c} className="flex gap-2 items-center mb-2 text-sm">
                  <span className="w-40 font-mono">{c}</span>
                  <span>→</span>
                  <input className="input-dark flex-1 px-2 py-1" value={mapping[c] || ""} onChange={(e) => setMapping({ ...mapping, [c]: e.target.value })} />
                </div>
              ))}
              <button className="btn-primary text-sm px-3 py-2 mt-2" onClick={confirm}>Confirm & write</button>
            </div>
          )}
        </Panel>
      )}

      {tab === "dq" && dq && (
        <div className="grid gap-4">
          <div className="grid md:grid-cols-2 gap-4">
            <RankedBar
              testid="dq-completeness"
              title="Completeness"
              ariaLabel="Collection completeness"
              rows={Object.entries(dq.completeness || {}).map(([name, value]) => ({ name, value }))}
            />
            <RankedBar
              testid="dq-freshness"
              title="Freshness (hours)"
              ariaLabel="Collection freshness hours"
              rows={Object.entries(dq.freshness_hours || {}).map(([name, value]) => ({ name, value }))}
            />
          </div>
          <NodeLink
            testid="dq-lineage"
            title="Lineage"
            ariaLabel="Ingest lineage chain"
            chain={(dq.lineage || []).slice(0, 6).map((r) => ({
              step: r.entity || r.source, value: r.rows,
            }))}
            table={{
              rowKey: "entity",
              rows: dq.lineage || [],
              columns: [
                { key: "entity", label: "Entity" },
                { key: "source", label: "Source" },
                { key: "rows", label: "Rows" },
                { key: "ts", label: "When", render: (r) => (r.ts || "").slice(0, 19) },
              ],
            }}
          />
        </div>
      )}

      {tab === "catalog" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <Panel title="Data catalog">
            <Pareto
              framed={false}
              testid="catalog-completeness"
              ariaLabel="Catalog completeness Pareto"
              rows={Object.entries(dq?.completeness || {}).map(([name, value]) => ({ name, value }))}
            />
            <div className="mt-4">
            <DataTable rowKey="field" rows={catalog?.fields || []} columns={[
              { key: "collection", label: "Collection" },
              { key: "field", label: "Field" },
              { key: "type", label: "Type" },
            ]} />
            </div>
          </Panel>
          <Panel title="Validation rules">
            <button className="btn-ghost text-xs px-2 py-1 mb-2" onClick={async () => {
              await api.post("/ingest/validation-rules", { field: "name", rule: "required", active: true });
              load();
            }}>Add required(name)</button>
            <DataTable rowKey="id" rows={rules} columns={[
              { key: "field", label: "Field" },
              { key: "rule", label: "Rule" },
              { key: "active", label: "Active", render: (r) => String(r.active) },
            ]} />
          </Panel>
        </div>
      )}
    </div>
  );
}
