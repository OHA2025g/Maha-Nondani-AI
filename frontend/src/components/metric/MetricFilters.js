import React from "react";
import { FILTER_LABELS, filterOptions, visibleFilterKeys } from "../../lib/metricQuery";

function FilterSelect({ name, label, value, options, onChange, testid }) {
  return (
    <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5 min-w-[7rem]">
      {label}
      <select
        className="btn-ghost text-xs px-2 py-1.5"
        name={name}
        value={value || ""}
        onChange={(e) => onChange(name, e.target.value)}
        data-testid={testid}
        aria-label={label}
      >
        <option value="">All</option>
        {(options || []).map((o) => {
          const value = o && typeof o === "object" ? (o.value ?? o.code ?? "") : o;
          const labelText = o && typeof o === "object" ? (o.label ?? o.name ?? o.value ?? o.code) : o;
          return (
            <option key={String(value)} value={value}>{labelText}</option>
          );
        })}
      </select>
    </label>
  );
}

export default function MetricFilters({ metric, params, dimensions, onChange, onBack, testid = "metric-filters" }) {
  const keys = visibleFilterKeys(metric);
  const get = (k) => params?.get?.(k) || "";

  return (
    <div className="panel p-3 mb-4" data-testid={testid}>
      <div className="flex flex-wrap gap-3 items-end">
        {keys.map((key) => (
          <FilterSelect
            key={key}
            name={key}
            label={FILTER_LABELS[key] || key}
            value={get(key)}
            options={filterOptions(key, dimensions)}
            onChange={onChange}
            testid={key === "fy" ? "metric-fy" : `metric-filter-${key}`}
          />
        ))}
        {(metric?.family === "REV" || metric?.family === "REG" || metric?.family === "SRV" || metric?.family === "PEN" || metric?.family === "CAP" || metric?.family === "RSK" || metric?.family === "NW" || metric?.family === "CIT" || metric?.family === "PAY" || metric?.family === "ASR") && (
          <FilterSelect
            name="compare_to"
            label={FILTER_LABELS.compare_to}
            value={get("compare_to")}
            options={[...(filterOptions("district", dimensions) || []), "2024-25"]}
            onChange={onChange}
            testid="metric-filter-compare_to"
          />
        )}
        {onBack && (
          <button type="button" className="btn-ghost text-xs px-3 py-1.5" onClick={onBack} data-testid="metric-filter-back">
            Back
          </button>
        )}
      </div>
    </div>
  );
}
