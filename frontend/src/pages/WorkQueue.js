import React, { useState } from "react";
import useFetch from "../lib/useFetch";
import api from "../lib/api";
import { PageHeader, Panel, Loader, LoadError, Badge, DataTable, ExportBtn, TabNav } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { useAuth } from "../context/AuthContext";
import RankedBar from "@/components/viz/RankedBar";
import StackedBar from "@/components/viz/StackedBar";

const TABS = [
  { id: "list", label: "Case list" },
  { id: "kanban", label: "Kanban" },
  { id: "sla", label: "SLA analytics" },
];

export default function WorkQueue() {
  const { user } = useAuth();
  const { data, loading, error, refetch } = useFetch("/cases");
  const { data: board } = useFetch("/wave/kanban");
  const { data: sla } = useFetch("/cases/analytics/sla");
  const [busy, setBusy] = useState(null);
  const [tab, setTab] = useState("list");
  const [selected, setSelected] = useState([]);

  if (loading) return <Loader label="Loading work queue…" />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;

  const toggle = (id) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  const assign = async (row) => {
    setBusy(row.id);
    try {
      await api.post(`/cases/${row.id}/assign`, { assignee: user?.email, note: "Self-assigned" });
      refetch();
    } finally { setBusy(null); }
  };

  const advance = async (row) => {
    setBusy(row.id);
    try {
      const next = { Open: "Assigned", Assigned: "In Review", "In Review": "Confirmed", Confirmed: "Closed", Escalated: "In Review" }[row.status] || "Closed";
      await api.post(`/cases/${row.id}/transition`, { status: next });
      refetch();
    } finally { setBusy(null); }
  };

  const approve = async (row) => {
    setBusy(row.id);
    try {
      await api.post(`/cases/${row.id}/approve`, { decision: "approve" });
      refetch();
    } catch (e) {
      alert(e.response?.data?.detail || e.message);
    } finally { setBusy(null); }
  };

  const bulk = async (action) => {
    if (!selected.length) return;
    await api.post("/cases/bulk", {
      case_ids: selected,
      action,
      assignee: action === "assign" ? user?.email : undefined,
      status: action === "transition" ? "In Review" : undefined,
    });
    setSelected([]);
    refetch();
  };

  return (
    <div>
      <PageHeader testid="work-header" title="My Work & Case Queue"
        subtitle="Maker-checker, bulk actions, SLA analytics and auto-routing."
        actions={<ExportBtn module="executive" />} />
      <InsightPack module="work" data={data} extra={{ sla }} />
      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="work-tabs" />

      {tab === "list" && (
        <Panel title="Active cases" subtitle={`${data.count || 0} in scope · ${selected.length} selected`}>
          <StackedBar
            framed={false}
            testid="cases-status-stack"
            ariaLabel="Cases by status"
            height={180}
            rows={[(() => {
              const counts = {};
              (data.cases || []).forEach((c) => {
                const k = c.status || "Unknown";
                counts[k] = (counts[k] || 0) + 1;
              });
              return { name: "Cases", ...counts };
            })()]}
            categoryKey="name"
          />
          <div className="flex gap-2 mb-3 mt-4 flex-wrap">
            <button className="btn-ghost text-xs px-2 py-1" onClick={() => bulk("assign")}>Bulk assign me</button>
            <button className="btn-ghost text-xs px-2 py-1" onClick={() => bulk("transition")}>Bulk → In Review</button>
            <button className="btn-ghost text-xs px-2 py-1" onClick={() => bulk("escalate")}>Bulk escalate</button>
          </div>
          <DataTable testid="cases-table" rowKey="id" rows={data.cases || []} columns={[
            { key: "sel", label: "", render: (r) => <input type="checkbox" checked={selected.includes(r.id)} onChange={() => toggle(r.id)} /> },
            { key: "title", label: "Title" },
            { key: "module", label: "Module" },
            { key: "severity", label: "Severity", render: (r) => <Badge status={r.severity}>{r.severity}</Badge> },
            { key: "status", label: "Status", render: (r) => <Badge status={r.status}>{r.status}</Badge> },
            { key: "approval_status", label: "Checker", render: (r) => r.needs_checker ? (r.approval_status || "pending") : "—" },
            { key: "assignee", label: "Assignee", render: (r) => r.assignee || "—" },
            { key: "due_at", label: "Due", render: (r) => (r.due_at || "").slice(0, 10) },
            { key: "actions", label: "Actions", render: (r) => (
              <div className="flex gap-2 flex-wrap">
                <button disabled={busy === r.id} className="btn-ghost text-[11px] px-2 py-1" onClick={() => assign(r)}>Assign</button>
                <button disabled={busy === r.id} className="btn-primary text-[11px] px-2 py-1" onClick={() => advance(r)}>Advance</button>
                {r.needs_checker && <button disabled={busy === r.id} className="btn-ghost text-[11px] px-2 py-1" onClick={() => approve(r)}>Approve</button>}
              </div>
            )},
          ]} />
        </Panel>
      )}

      {tab === "kanban" && (
        <div className="grid md:grid-cols-3 lg:grid-cols-4 gap-3 fade-up">
          {Object.entries(board?.columns || {}).map(([status, rows]) => (
            <Panel key={status} title={status} subtitle={`${rows.length} cases`}>
              <div className="space-y-2 max-h-96 overflow-auto">
                {rows.map((r) => (
                  <div key={r.id} className="p-3 rounded-lg bg-[var(--surface)] border border-[var(--border)] text-xs">
                    <div className="font-medium text-[var(--text)]">{r.title}</div>
                    <div className="text-[var(--text-3)] mt-1">{r.module} · {r.severity}</div>
                  </div>
                ))}
              </div>
            </Panel>
          ))}
        </div>
      )}

      {tab === "sla" && (
        <Panel title="Workflow SLA analytics" subtitle={`${sla?.count || 0} cases`}>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            {Object.entries(sla?.by_status || {}).map(([k, v]) => (
              <div key={k} className="panel p-3 text-sm"><div className="label-xs">{k}</div><div className="font-mono font-bold">{v}</div></div>
            ))}
          </div>
          <RankedBar
            testid="sla-stage-hours"
            title="Hours in stage"
            subtitle="Bottleneck view — average hours"
            ariaLabel="Average hours in workflow stage"
            rows={Object.entries(sla?.avg_hours_in_stage || {}).map(([stage, hrs]) => ({
              name: stage, value: hrs, stage, hrs,
            }))}
            table={{
              rowKey: "stage",
              rows: Object.entries(sla?.avg_hours_in_stage || {}).map(([stage, hrs]) => ({ stage, hrs })),
              columns: [
                { key: "stage", label: "Stage" },
                { key: "hrs", label: "Avg hours" },
              ],
            }}
          />
        </Panel>
      )}
    </div>
  );
}
