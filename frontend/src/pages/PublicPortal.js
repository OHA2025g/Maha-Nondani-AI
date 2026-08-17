import React, { useEffect, useState } from "react";
import axios from "axios";

const apiBase = process.env.REACT_APP_BACKEND_URL || "http://127.0.0.1:8000";

export default function PublicPortal() {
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

  return (
    <div className="min-h-screen bg-app p-8 max-w-3xl mx-auto">
      <h1 className="font-head text-3xl font-bold text-[var(--text)]">MAHA-NONDANI Public Transparency</h1>
      <p className="text-[var(--text-2)] mt-2 text-sm">Aggregate citizen satisfaction and refund status self-service (sandbox).</p>
      <div className="panel p-5 mt-6">
        <div className="label-xs">Statewide CSAT</div>
        <div className="font-mono text-3xl font-bold mt-1">{sat?.statewide_csat ?? "—"}</div>
        <div className="text-xs text-[var(--text-3)] mt-1">Updated {sat?.updated}</div>
      </div>
      <div className="panel p-5 mt-4">
        <div className="label-xs mb-2">Refund status lookup</div>
        <div className="flex gap-2">
          <input className="input-dark flex-1 px-3 py-2 text-sm" placeholder="Case ID" value={caseId} onChange={(e) => setCaseId(e.target.value)} />
          <button className="btn-primary px-3 py-2 text-sm" onClick={lookup}>Check</button>
        </div>
        {status && <pre className="text-xs mt-3 overflow-auto">{JSON.stringify(status, null, 2)}</pre>}
      </div>
    </div>
  );
}
