import React, { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { DataTable } from "../components/kit";
import RankedBar from "@/components/viz/RankedBar";
import Bullet from "@/components/viz/Bullet";
import SparkCell from "@/components/viz/SparkCell";
import { metricHref } from "../lib/metricLinks";

const apiBase = process.env.REACT_APP_BACKEND_URL || "http://127.0.0.1:8000";

export default function PublicPortal() {
  const navigate = useNavigate();
  const csatHref = metricHref("CIT-03");
  const [sat, setSat] = useState(null);
  const [caseId, setCaseId] = useState("");
  const [status, setStatus] = useState(null);

  useEffect(() => {
    axios.get(`${apiBase}/api/mods/citizen/public-satisfaction`).then((r) => setSat(r.data)).catch(() => {});
  }, []);

  const lookup = async () => {
    const { data } = await axios.get(`${apiBase}/api/mods/refund/citizen-status/${encodeURIComponent(caseId || "demo")}`);
    setStatus(data);
  };

  const statusRows = status && typeof status === "object"
    ? Object.entries(status).map(([k, v]) => ({
      key: k,
      value: Array.isArray(v) ? `${v.length} items` : (v && typeof v === "object" ? Object.keys(v).join(", ") : String(v ?? "—")),
    }))
    : [];

  return (
    <div className="min-h-screen bg-app p-8 max-w-3xl mx-auto">
      <h1 className="font-head text-3xl font-bold text-[var(--text)]">MAHA-NONDANI Public Transparency</h1>
      <p className="text-[var(--text-2)] mt-2 text-sm">Aggregate citizen satisfaction and refund status self-service (sandbox).</p>
      <div className="panel p-5 mt-6">
        <Bullet
          framed={false}
          testid="public-csat"
          title="Statewide CSAT"
          ariaLabel="Statewide CSAT bullet"
          onSelect={() => navigate(csatHref)}
          rows={[{
            name: "CSAT",
            value: Number(sat?.statewide_csat) || 0,
            target: 5,
          }]}
        />
        <button
          type="button"
          className="btn-ghost text-xs mt-2"
          data-testid="public-csat-metric"
          onClick={() => navigate(csatHref)}
        >
          Open CIT-03 metric
        </button>
        <div className="text-xs text-[var(--text-3)] mt-2">Updated {sat?.updated}</div>
      </div>
      <div className="panel p-5 mt-4">
        <div className="label-xs mb-2">Statewide revenue trend</div>
        <SparkCell
          framed={false}
          testid="public-revenue-trend"
          ariaLabel="Statewide revenue trend"
          height={72}
          rows={(sat?.revenue_trend || []).map((r) => ({
            name: r.period, value: r.revenue, period: r.period,
          }))}
        />
      </div>
      <div className="panel p-5 mt-4">
        <RankedBar
          framed={false}
          testid="public-district-rev"
          title="District revenue (₹ Cr)"
          ariaLabel="District revenue ranked bars"
          rows={(sat?.districts || []).map((d) => ({ name: d.name, value: d.revenue_cr }))}
        />
      </div>
      <div className="panel p-5 mt-4">
        <div className="label-xs mb-2">Refund status lookup</div>
        <div className="flex gap-2">
          <input className="input-dark flex-1 px-3 py-2 text-sm" placeholder="Case ID" value={caseId} onChange={(e) => setCaseId(e.target.value)} />
          <button className="btn-primary px-3 py-2 text-sm" onClick={lookup}>Check</button>
        </div>
        {status && (
          <div className="mt-3">
            <DataTable rowKey="key" rows={statusRows} columns={[
              { key: "key", label: "Field" },
              { key: "value", label: "Value" },
            ]} />
          </div>
        )}
      </div>
    </div>
  );
}
