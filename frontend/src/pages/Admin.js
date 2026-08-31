import React, { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import api from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader, Panel, Loader, Badge, TabNav, DataTable } from "../components/kit";
import InsightPack from "../components/InsightPack";
import StackedBar from "@/components/viz/StackedBar";
import Donut from "@/components/viz/Donut";

const TABS = [
  { id: "flags", label: "Flags & Maintenance" },
  { id: "users", label: "Users & Roles" },
  { id: "security", label: "Security" },
  { id: "governance", label: "Governance" },
  { id: "reports", label: "Reports & Integrations" },
];

export default function Admin() {
  const { user } = useAuth();
  const [tab, setTab] = useState("flags");
  const [flags, setFlags] = useState(null);
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [findings, setFindings] = useState([]);
  const [keys, setKeys] = useState([]);
  const [ip, setIp] = useState({ allowlist: [], enabled: false });
  const [msg, setMsg] = useState("");
  const [q, setQ] = useState("");
  const [integrations, setIntegrations] = useState(null);
  const [reports, setReports] = useState([]);
  const [phaseB, setPhaseB] = useState(null);

  const load = async () => {
    const [f, u, r, sec, k, ipp, integ, reps, pb] = await Promise.all([
      api.get("/admin/flags"),
      api.get("/admin/users"),
      api.get("/admin/roles"),
      api.get("/admin/security/findings"),
      api.get("/admin/api-keys"),
      api.get("/admin/ip-policy"),
      api.get("/pending/integrations/health"),
      api.get("/pending/reports"),
      api.get("/phase-b/readiness"),
    ]);
    setFlags(f.data.flags);
    setUsers(u.data.users || []);
    setRoles(r.data.roles || []);
    setFindings(sec.data.findings || []);
    setKeys(k.data.keys || []);
    setIp(ipp.data);
    setIntegrations(integ.data.integrations || {});
    setReports(reps.data.reports || []);
    setPhaseB(pb.data);
  };

  useEffect(() => {
    if (user?.role !== "IGR-HQ") return;
    load().catch(() => {});
  }, [user?.role]);

  if (user && user.role !== "IGR-HQ") return <Navigate to="/" replace />;
  if (!flags) return <Loader label="Loading admin…" />;

  const toggle = async (key) => {
    const next = { ...flags, [key]: !flags[key] };
    await api.post("/admin/flags", { flags: next });
    setFlags(next);
    setMsg(`Updated ${key}`);
  };

  const createKey = async () => {
    const { data } = await api.post("/admin/api-keys", { name: `key-${Date.now()}`, scopes: ["read"] });
    setMsg(`API key created (copy now): ${data.key}`);
    load();
  };

  const sso = async () => {
    const { data } = await api.post("/admin/sso/start");
    if (data.url) {
      const cb = await api.get(data.url.replace(/^\/api/, ""));
      if (cb.data.token) {
        localStorage.setItem("mn_token", cb.data.token);
        setMsg("SSO sandbox session refreshed");
      }
    } else setMsg(data.message || "SSO disabled");
  };

  const backup = async () => {
    const { data } = await api.post("/admin/backup/run");
    setMsg(`Backup job ${data.id} · ${data.status}`);
  };

  const searchUsers = async () => {
    const { data } = await api.get(`/admin/users${q ? `?q=${encodeURIComponent(q)}` : ""}`);
    setUsers(data.users || []);
  };

  return (
    <div>
      <PageHeader testid="admin-header" title="Platform Administration"
        subtitle="HQ controls — flags, identity, security and governance (sandbox)."
        actions={<Link className="btn-ghost text-xs px-3 py-1.5" to="/admin/data">Data & Connectors →</Link>} />
      {msg && <div className="text-sm text-[var(--primary)] mb-3">{msg}</div>}
      <InsightPack module="admin" extra={{ flags, users, findings, ip }} />
      <TabNav tabs={TABS} active={tab} onChange={setTab} />

      {tab === "flags" && (
        <Panel title="Feature flags">
          <div className="grid sm:grid-cols-2 gap-2">
            {Object.entries(flags).map(([k, v]) => (
              <button key={k} className="flex justify-between panel p-3 text-sm" onClick={() => toggle(k)}>
                <span>{k}</span>
                <Badge status={v ? "On Track" : "Pending"}>{v ? "ON" : "OFF"}</Badge>
              </button>
            ))}
          </div>
        </Panel>
      )}

      {tab === "users" && (
        <div className="grid gap-4">
          <Panel title="User directory">
            <Donut
              framed={false}
              testid="users-role-donut"
              ariaLabel="Users by role"
              rows={Object.entries((users || []).reduce((acc, u) => {
                const k = u.role || "Unknown";
                acc[k] = (acc[k] || 0) + 1;
                return acc;
              }, {})).map(([name, value]) => ({ name, value }))}
            />
            <div className="flex gap-2 mb-3 mt-4">
              <input className="input-dark flex-1 px-3 py-2 text-sm" placeholder="Search name/email" value={q} onChange={(e) => setQ(e.target.value)} />
              <button className="btn-primary px-3 py-2 text-sm" onClick={searchUsers}>Search</button>
            </div>
            <DataTable rowKey="email" rows={users} columns={[
              { key: "name", label: "Name" },
              { key: "email", label: "Email" },
              { key: "role", label: "Role" },
              { key: "tenant_id", label: "Tenant" },
            ]} />
          </Panel>
          <Panel title="Custom roles">
            <DataTable rowKey="id" rows={roles} columns={[
              { key: "id", label: "ID" },
              { key: "name", label: "Name" },
              { key: "inherits", label: "Inherits" },
            ]} />
          </Panel>
        </div>
      )}

      {tab === "security" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <Panel title="SSO" subtitle="Live OIDC when SSO_CLIENT_ID + SSO_AUTHORIZE_URL set">
            <button className="btn-primary text-sm px-3 py-2" onClick={sso}>Start SSO</button>
          </Panel>
          <Panel title="API keys">
            <button className="btn-ghost text-sm px-3 py-2 mb-2" onClick={createKey}>Create API key</button>
            <DataTable rowKey="id" rows={keys} columns={[
              { key: "name", label: "Name" },
              { key: "prefix", label: "Prefix" },
              { key: "created_at", label: "Created", render: (r) => (r.created_at || "").slice(0, 10) },
            ]} />
          </Panel>
          <Panel title="HQ IP allow-list">
            <label className="text-xs flex items-center gap-2 mb-2">
              <input type="checkbox" checked={!!ip.enabled} onChange={async (e) => {
                const next = { ...ip, enabled: e.target.checked };
                await api.post("/admin/ip-policy", next);
                setIp(next);
              }} /> Enabled
            </label>
            <textarea className="input-dark w-full px-3 py-2 text-sm h-24"
              value={(ip.allowlist || []).join("\n")}
              onChange={(e) => setIp({ ...ip, allowlist: e.target.value.split("\n").map((s) => s.trim()).filter(Boolean) })}
              placeholder="One IP per line" />
            <button className="btn-primary text-xs px-3 py-1.5 mt-2" onClick={async () => { await api.post("/admin/ip-policy", ip); setMsg("IP policy saved"); }}>Save IP policy</button>
          </Panel>
          <Panel title="Backup / DR">
            <button className="btn-primary text-sm px-3 py-2" onClick={backup}>Run sandbox backup</button>
          </Panel>
        </div>
      )}

      {tab === "governance" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <Panel title="Pen-test / vulnerability tracker">
            <button className="btn-ghost text-xs px-2 py-1 mb-2" onClick={async () => {
              await api.post("/admin/security/findings", { title: "Sandbox finding", severity: "Low" });
              load();
            }}>Add finding</button>
            <StackedBar
              framed={false}
              testid="findings-severity"
              ariaLabel="Findings by severity"
              height={180}
              rows={[(() => {
                const counts = {};
                (findings || []).forEach((f) => {
                  const k = f.severity || "Unknown";
                  counts[k] = (counts[k] || 0) + 1;
                });
                return { name: "Findings", ...counts };
              })()]}
            />
            <div className="mt-4">
            <DataTable rowKey="id" rows={findings} columns={[
              { key: "title", label: "Title" },
              { key: "severity", label: "Sev" },
              { key: "status", label: "Status" },
            ]} />
            </div>
          </Panel>
          <Panel title="Model change board">
            <button className="btn-primary text-xs px-3 py-1.5" onClick={async () => {
              await api.post("/admin/models/board/decide", { change_id: "chg-1", decision: "approve" });
              setMsg("Model change approved");
            }}>Approve pending model change</button>
          </Panel>
        </div>
      )}

      {tab === "reports" && (
        <div className="grid lg:grid-cols-2 gap-4">
          <Panel title="Phase B — Live cutover" subtitle={phaseB?.simulate_live ? "PHASE_B_SIMULATE_LIVE on" : "Set env URLs for real cutover"}>
            <div className="text-xs text-[var(--text-3)] mb-2">
              Live connectors: {phaseB?.live_count ?? 0} · dual-run then promote (never auto-live)
            </div>
            <div className="flex flex-wrap gap-2 mb-3">
              <button className="btn-primary text-xs px-3 py-1.5" onClick={async () => {
                const { data } = await api.post("/phase-b/dual-run-all");
                setMsg(`Dual-run: ${data.matched}/${data.ran} matched`);
                load();
              }}>Dual-run all ready</button>
              <button className="btn-ghost text-xs px-3 py-1.5" onClick={async () => {
                const { data } = await api.post("/phase-b/kafka/poll");
                setMsg(`Kafka poll: ${data.status} · ${data.messages} msgs`);
              }}>Kafka poll</button>
              <button className="btn-ghost text-xs px-3 py-1.5" onClick={async () => {
                const { data } = await api.post("/certify/freeze-live");
                setMsg(`Freeze-live: ${data.mode} → ${data.path}`);
              }}>Freeze live totals</button>
            </div>
            <div className="space-y-1 max-h-64 overflow-auto">
              {(phaseB?.connectors || []).map((c) => (
                <div key={c.id} className="flex items-center justify-between panel p-2 text-xs gap-2">
                  <div>
                    <span className="font-medium">{c.id}</span>
                    <span className="text-[var(--text-3)] ml-2">{c.url_env}{c.url_set ? " ✓" : ""}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge status={c.status === "live" ? "On Track" : "Pending"}>{c.status}</Badge>
                    <button className="btn-ghost text-[10px] px-1.5 py-0.5" disabled={!c.ready}
                      onClick={async () => {
                        const { data } = await api.post(`/phase-b/dual-run/${c.id}`);
                        setMsg(`${c.id} dual-run: ${data.compare?.status}`);
                        load();
                      }}>Dual-run</button>
                    <button className="btn-primary text-[10px] px-1.5 py-0.5" disabled={!c.can_promote}
                      onClick={async () => {
                        const { data } = await api.post(`/phase-b/promote/${c.id}`);
                        setMsg(`${c.id} → ${data.status}`);
                        load();
                      }}>Promote</button>
                  </div>
                </div>
              ))}
            </div>
          </Panel>
          <Panel title="Integration health">
            <div className="grid grid-cols-2 gap-2 text-sm">
              {Object.entries(integrations || {}).map(([k, v]) => (
                <div key={k} className="flex justify-between panel p-2"><span>{k}</span><Badge status={v === "live" ? "On Track" : "Pending"}>{v}</Badge></div>
              ))}
            </div>
          </Panel>
          <Panel title="Report builder">
            <button className="btn-primary text-xs px-3 py-1.5 mb-2" onClick={async () => {
              const { data } = await api.post("/pending/reports", {
                title: `Executive pack ${new Date().toISOString().slice(0, 10)}`,
                kpis: ["REV-YTD", "SLA"], charts: ["trend"], bilingual: true,
              });
              await api.post(`/pending/reports/${data.id}/generate`);
              setMsg(`Report ${data.id} generated (bilingual HTML)`);
              load();
            }}>Create & generate board summary</button>
            <button className="btn-ghost text-xs px-3 py-1.5 mb-2 ml-2" onClick={async () => {
              const { data } = await api.post("/pending/service-accounts", { name: `svc-${Date.now()}` });
              setMsg(`Service account key: ${data.key}`);
            }}>Create service account</button>
            <button className="btn-ghost text-xs px-3 py-1.5 mb-2 ml-2" onClick={async () => {
              const { data } = await api.post("/pending/snapshots", { path: "/", hours: 24 });
              setMsg(`Snapshot ${data.url}`);
            }}>Shareable snapshot link</button>
            <DataTable rowKey="id" rows={reports} columns={[
              { key: "title", label: "Title" },
              { key: "owner", label: "Owner" },
            ]} />
          </Panel>
        </div>
      )}
    </div>
  );
}
