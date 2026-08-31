import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, Loader, LoadError } from "../components/kit";
import { cjKpiPath } from "../lib/cjMetricQuery";
import { cjModulePath, cjModuleHref } from "../lib/cjModuleQuery";
import CjModuleNav from "../components/citizen/CjModuleNav";

export default function CitizenJourneyRegistry() {
  const { data, loading, error, refetch } = useFetch("/citizen-journey/kpis");
  const { data: modulesData } = useFetch("/citizen-journey/modules");
  const [q, setQ] = useState("");
  const [mod, setMod] = useState("");

  const items = useMemo(() => {
    let rows = data?.items || [];
    if (mod) rows = rows.filter((r) => r.module_id === mod);
    if (q.trim()) {
      const hay = q.trim().toLowerCase();
      rows = rows.filter((r) => `${r.id} ${r.name} ${r.family}`.toLowerCase().includes(hay));
    }
    return rows;
  }, [data, q, mod]);

  if (loading) return <Loader label="Loading CJ-KPI registry…" />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;

  const moduleIds = [...new Set((data.items || []).map((r) => r.module_id))].sort();

  return (
    <div data-testid="cj-registry-page">
      <PageHeader
        title="Citizen Journey KPI Registry"
        subtitle={`${data.count} governed CJ-KPI metrics · ${data.version} · dictionary & governance lookup`}
        actions={<Link to="/citizen" className="text-sm text-[var(--primary)]">← Command Centre (visuals)</Link>}
      />

      <CjModuleNav />

      <Panel className="mb-4" testid="cj-registry-notice">
        <p className="text-sm text-[var(--text-2)]">
          This page is the governed KPI dictionary. For charts, funnel, heatmaps, and module dashboards use
          {" "}<Link to="/citizen" className="text-[var(--primary)] hover:underline">Command Centre (M1)</Link>
          {" "}or the module links above.
        </p>
      </Panel>

      {modulesData?.items?.length > 0 && (
        <Panel className="mb-4" testid="cj-module-grid">
          <h2 className="text-sm font-medium mb-3">Functional modules (M1–M15)</h2>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
            {modulesData.items.map((m) => {
              const href = m.route || m.experience_route || cjModuleHref(m.id);
              return (
              <Link
                key={m.id}
                to={href}
                className="rounded-lg border border-[var(--border)] p-3 hover:border-[var(--primary)] hover:bg-[var(--surface-2)] transition-colors"
                data-testid={`cj-module-link-${m.id}`}
              >
                <p className="font-mono text-xs text-[var(--text-3)]">{m.id}</p>
                <p className="text-sm font-medium leading-snug mt-1">{m.name}</p>
                <p className="text-xs text-[var(--text-3)] mt-1">{m.kpi_count} KPIs</p>
                {m.experience_route && (
                  <p className="text-xs text-[var(--primary)] mt-1">Dedicated experience →</p>
                )}
              </Link>
              );
            })}
          </div>
        </Panel>
      )}
      <Panel className="mb-4">
        <div className="flex flex-wrap gap-3 mb-4">
          <input
            className="text-sm border border-[var(--border)] rounded px-3 py-2 min-w-[200px]"
            placeholder="Search KPI…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            data-testid="cj-registry-search"
          />
          <select className="text-sm border border-[var(--border)] rounded px-2 py-2" value={mod} onChange={(e) => setMod(e.target.value)}>
            <option value="">All modules</option>
            {moduleIds.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm" data-testid="cj-registry-table">
            <thead>
              <tr className="text-left text-[var(--text-3)] border-b border-[var(--border)]">
                <th className="py-2 pr-4">ID</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Family</th>
                <th className="py-2 pr-4">Module</th>
                <th className="py-2 pr-4">Unit</th>
                <th className="py-2">Catalog analog</th>
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id} className="border-b border-[var(--border)] hover:bg-[var(--surface-2)]">
                  <td className="py-2 pr-4 font-mono">
                    <Link to={cjKpiPath(r.id)} className="text-[var(--primary)] hover:underline">{r.id}</Link>
                  </td>
                  <td className="py-2 pr-4">{r.name}</td>
                  <td className="py-2 pr-4">{r.family}</td>
                  <td className="py-2 pr-4">{r.module_id}</td>
                  <td className="py-2 pr-4">{r.unit}</td>
                  <td className="py-2">{r.catalog_analog ? <Link to={`/metrics/${r.catalog_analog}`}>{r.catalog_analog}</Link> : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
