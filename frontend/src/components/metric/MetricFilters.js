import React, { useState } from "react";
import { FILTER_LABELS, filterOptions, visibleFilterKeys } from "../../lib/metricQuery";

const CHIP_KEYS = new Set(["urbanRural", "channel"]);
const CHIP_TESTIDS = { urbanRural: "metric-filter-urbanRural", channel: "metric-filter-channel" };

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

function FilterChips({ name, label, value, options, onChange, testid }) {
  return (
    <div className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5" data-testid={testid}>
      <span>{label}</span>
      <div className="flex flex-wrap gap-1">
        {(options || []).map((o) => {
          const opt = o && typeof o === "object" ? (o.value ?? o.code ?? "") : o;
          const labelText = o && typeof o === "object" ? (o.label ?? o.name ?? o.value ?? o.code) : o;
          const on = String(value) === String(opt);
          return (
            <button
              key={String(opt)}
              type="button"
              className={`text-xs px-2 py-1.5 ${on ? "btn-primary" : "btn-ghost"}`}
              aria-pressed={on}
              onClick={() => onChange(name, on ? "" : opt)}
            >
              {labelText}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default function MetricFilters({
  metric, params, dimensions, onChange, onBack, onClear, testid = "metric-filters",
}) {
  const keys = visibleFilterKeys(metric);
  const get = (k) => params?.get?.(k) || "";
  const [copied, setCopied] = useState(false);

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="panel p-3 mb-4" data-testid={testid}>
      <div className="flex flex-wrap gap-3 items-end">
        {keys.map((key) => (
          CHIP_KEYS.has(key) ? (
            <FilterChips
              key={key}
              name={key}
              label={FILTER_LABELS[key] || key}
              value={get(key)}
              options={filterOptions(key, dimensions)}
              onChange={onChange}
              testid={CHIP_TESTIDS[key] || `metric-filter-${key}`}
            />
          ) : (
            <FilterSelect
              key={key}
              name={key}
              label={FILTER_LABELS[key] || key}
              value={get(key)}
              options={filterOptions(key, dimensions)}
              onChange={onChange}
              testid={key === "fy" ? "metric-fy" : `metric-filter-${key}`}
            />
          )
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
        {onClear && (
          <button type="button" className="btn-ghost text-xs px-3 py-1.5" onClick={onClear} data-testid="metric-filter-clear">
            Clear filters
          </button>
        )}
        <button type="button" className="btn-ghost text-xs px-3 py-1.5" onClick={copyLink} data-testid="metric-copy-link">
          {copied ? "Copied" : "Copy link"}
        </button>
        {onBack && (
          <button type="button" className="btn-ghost text-xs px-3 py-1.5" onClick={onBack} data-testid="metric-filter-back">
            Back
          </button>
        )}
      </div>
    </div>
  );
}
