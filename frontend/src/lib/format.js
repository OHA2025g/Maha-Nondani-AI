/** Shared unit tokens — keep in sync with backend/semantic/format_engine.py */

const UNIT_TOKEN = {
  "₹ Cr": "inr_crore",
  "₹ L": "inr_lakh",
  "₹": "inr",
  "₹ Cr/day": "inr_crore_per_day",
  "%": "percentage",
  count: "count",
  ratio: "ratio",
  index: "ratio",
  min: "minutes",
  hours: "hours",
  days: "days",
  score: "score",
  "per 1k": "rate_per_1000",
  "per hr": "rate_per_hour",
  FTE: "count",
  ms: "milliseconds",
  milliseconds: "milliseconds",
};

export function tokenFor(unit) {
  return UNIT_TOKEN[unit] || "count";
}

function groupEnIn(n) {
  if (n == null || Number.isNaN(Number(n))) return "—";
  return Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

export function formatValue(value, unit) {
  if (value == null || value === "") return "—";
  const n = Number(value);
  if (Number.isNaN(n)) return String(value);
  const tok = tokenFor(unit);
  const core = groupEnIn(n);
  if (tok === "inr_crore") return `₹${core} Cr`;
  if (tok === "inr_lakh") return `₹${core} L`;
  if (tok === "inr") return `₹${core}`;
  if (tok === "inr_crore_per_day") return `₹${core} Cr/day`;
  if (tok === "percentage") return `${n.toFixed(1)}%`;
  if (tok === "ratio") return n.toFixed(2);
  if (tok === "minutes") return `${core} min`;
  if (tok === "hours") return `${core} h`;
  if (tok === "days") return `${core} d`;
  if (tok === "rate_per_1000") return `${n.toFixed(2)} /1k`;
  if (tok === "rate_per_hour") return `${core} /hr`;
  if (tok === "milliseconds") return `${core} ms`;
  return core;
}
