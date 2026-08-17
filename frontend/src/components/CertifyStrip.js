import React, { useEffect, useState } from "react";
import api from "../lib/api";
import { Badge, Panel } from "./kit";

/** Shared certify banner + module reconcile for Phase A3/A4 */
export default function CertifyStrip({ module }) {
  const [rec, setRec] = useState(null);
  const load = () => {
    api.post(`/certify/reconcile${module ? `?module=${module}` : ""}`)
      .then((r) => setRec(r.data))
      .catch(() => {});
  };
  useEffect(() => { load(); }, [module]);
  if (!rec) return null;
  const st = rec.reconcile?.status;
  return (
    <Panel title="Certification" className="mb-4" subtitle={`Control-total reconcile · ${rec.scope_key}`}>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Badge status={st === "match" ? "On Track" : "At Risk"}>{st}</Badge>
        <span>{rec.reconcile?.checked - rec.reconcile?.mismatches}/{rec.reconcile?.checked} KPIs matched</span>
        <span className="text-[10px] text-[var(--text-3)]">tolerance {rec.reconcile?.tolerance}</span>
        <button type="button" className="btn-ghost text-[11px] px-2 py-1" onClick={load}>Re-check</button>
      </div>
    </Panel>
  );
}
