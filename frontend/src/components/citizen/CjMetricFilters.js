import React from "react";
import { useSearchParams } from "react-router-dom";
import { Panel } from "../kit";
import { applyCjFilter, CJ_FILTER_KEYS } from "../../lib/cjMetricQuery";

const SELECT_FILTERS = [
  { key: "fy", label: "FY", options: ["2024-25", "2025-26"] },
  { key: "division", label: "Division", options: ["", "Pune", "Nagpur", "Konkan", "Nashik", "Aurangabad", "Amravati"] },
  { key: "district", label: "District", options: ["", "Pune", "Thane", "Nagpur", "Mumbai City", "Nashik"] },
  { key: "journeyStage", label: "Journey stage", options: ["", "Search", "Data Entry", "Payment", "Appointment", "Office Visit"] },
  { key: "channel", label: "Channel", options: ["", "online", "counter", "assisted"] },
  { key: "language", label: "Language", options: ["", "Marathi", "Hindi", "English"] },
  { key: "device", label: "Device", options: ["", "mobile", "desktop", "tablet"] },
  { key: "dimension", label: "Breakdown by", options: ["journeyStage", "language", "district", "issueCategory", "service"] },
];

export default function CjMetricFilters({ onChange }) {
  const [params, setParams] = useSearchParams();

  const setFilter = (key, value) => {
    const next = applyCjFilter(params, key, value);
    setParams(next, { replace: true });
    onChange?.(next);
  };

  const clearAll = () => {
    const p = new URLSearchParams();
    const fy = params.get("fy");
    const ret = params.get("returnTo");
    if (fy) p.set("fy", fy);
    if (ret) p.set("returnTo", ret);
    setParams(p, { replace: true });
    onChange?.(p);
  };

  const active = CJ_FILTER_KEYS.filter((k) => params.get(k) && !["returnTo", "dimension"].includes(k)).length;

  return (
    <Panel testid="cj-metric-filters" title="Filters" subtitle={`${active} active · URL-synced`} className="mb-4">
      <div className="flex flex-wrap gap-3 items-end">
        {SELECT_FILTERS.map((f) => (
          <label key={f.key} className="text-xs flex flex-col gap-1 min-w-[120px]">
            <span className="text-[var(--text-3)] uppercase tracking-wide">{f.label}</span>
            <select
              className="cj-filter-select text-sm rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1.5"
              value={params.get(f.key) || ""}
              onChange={(e) => setFilter(f.key, e.target.value)}
              data-testid={`cj-filter-${f.key}`}
            >
              {f.options.map((opt) => (
                <option key={opt || "_all"} value={opt}>{opt || "All"}</option>
              ))}
            </select>
          </label>
        ))}
        <button type="button" className="text-xs text-[var(--primary)] underline mb-1" onClick={clearAll} data-testid="cj-filter-clear">
          Clear filters
        </button>
      </div>
    </Panel>
  );
}
