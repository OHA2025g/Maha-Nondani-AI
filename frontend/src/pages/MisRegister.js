import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { Panel, Loader, LoadError } from "../components/kit";
import Donut from "@/components/viz/Donut";
import SparkCell from "@/components/viz/SparkCell";
import { useDrill } from "../lib/drillContext";
import { workspacePath } from "../lib/modules";
import { useMetricHref } from "../lib/metricLinks";
import MisFilters, { misQueryString } from "../components/MisFilters";

function fmtVal(v, unit) {
  if (v == null) return "—";
  if (typeof v !== "number") return String(v);
  if (unit === "%") return `${v}%`;
  if (unit === "₹ Cr" || unit === "₹ L") return v.toLocaleString(undefined, { maximumFractionDigits: 2 });
  if (unit === "per 1k") return v.toFixed(3);
  return Number.isInteger(v) ? v.toLocaleString() : v.toLocaleString(undefined, { maximumFractionDigits: 1 });
}

export default function MisRegister() {
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [params] = useSearchParams();
  const [filters, setFilters] = useState({});
  const qs = misQueryString(filters, drill);
  const { data, loading, error, refetch } = useFetch(`/executive/mis?${qs}`);
  const highlight = params.get("metric") || drill.metricId;

  if (loading && !data) return <Loader label="Loading KPI register…" />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;

  const sectionRollup = (data.sections || []).map((sec) => ({
    name: sec.title, value: (sec.items || []).length,
  }));

  return (
    <div className="fade-up" data-testid="mis-register">
      <p className="text-xs text-[var(--text-3)] mb-3">
        Certified-sandbox registration facts (not live i-SARITA/GRAS). Click a value to drill; open the workspace for related charts.
      </p>
      <div data-testid="mis-filters-host">
        <MisFilters filters={filters} onChange={setFilters} />
      </div>
      <Donut
        testid="mis-section-donut"
        title="Register mix"
        ariaLabel="KPI count by register section"
        rows={sectionRollup}
      />
      {(data.sections || []).map((sec) => (
        <Panel key={sec.id} title={sec.title} className="mb-4" testid={`mis-section-${sec.id}`}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] text-[var(--text-3)]">
                  <th className="py-2 pr-3">Objective</th>
                  <th className="py-2 pr-3">KPI</th>
                  <th className="py-2 pr-3">Value</th>
                  <th className="py-2 pr-3">Trend</th>
                  <th className="py-2">Workspace</th>
                </tr>
              </thead>
              <tbody>
                {(sec.items || []).map((it) => (
                  <tr
                    key={it.id}
                    className={`border-t border-[var(--line)] ${highlight === it.id ? "bg-[var(--primary)]/10" : ""}`}
                    data-testid={`mis-kpi-${it.id}`}
                  >
                    <td className="py-2 pr-3">{it.objective}</td>
                    <td className="py-2 pr-3">
                      {it.kpi}{" "}
                      <span className="text-[10px] text-[var(--text-3)]">{it.id}</span>
                      {it.collision_status && (
                        <span className="ml-1 text-[10px] text-[var(--text-3)]" data-testid={`mis-kpi-${it.id}-collision`}>
                          {String(it.collision_status).replace(/_/g, " ")} · catalog ID kept
                        </span>
                      )}
                    </td>
                    <td className="py-2 pr-3">
                      <button
                        type="button"
                        className="font-mono font-semibold text-[var(--primary)]"
                        onClick={() => drill.setMetricId(it.id)}
                      >
                        {fmtVal(it.value, it.unit)} {it.unit !== "count" ? it.unit : ""}
                      </button>
                      <Link className="ml-2 text-[10px] text-[var(--primary)]" to={toMetric(it.id)}>Open</Link>
                    </td>
                    <td className="py-2 pr-3 w-28">
                      <SparkCell
                        framed={false}
                        testid={`mis-spark-${it.id}`}
                        ariaLabel={`${it.id} related values`}
                        height={28}
                        rows={Object.entries(it.related || {}).map(([name, value]) => ({
                          name, value: typeof value === "number" ? value : 0,
                        }))}
                      />
                    </td>
                    <td className="py-2">
                      <Link className="text-xs text-[var(--primary)]" to={workspacePath(it.workspace_id)}>
                        WS {it.workspace_id}
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      ))}
    </div>
  );
}
