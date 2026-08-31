import { CHART } from "@/components/kit";

const CAT_N = 6;
const SEQ_N = 5;

/** Deterministic 32-bit hash for stable colour slots. */
function hashKey(key) {
  const s = String(key ?? "");
  let h = 2166136261;
  for (let i = 0; i < s.length; i += 1) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

function rowMagnitude(r) {
  return Number(r?.value ?? r?.count ?? r?.share ?? r?.impact ?? r?.amount ?? 0) || 0;
}

/**
 * Categorical identity colour from CHART.cat (max 6).
 * Prefer domain index when provided; otherwise hash the entity key.
 */
export function seriesColor(entityKey, domain) {
  const palette = CHART.cat;
  if (Array.isArray(domain) && domain.length) {
    const idx = domain.findIndex((d) => String(d) === String(entityKey));
    if (idx >= 0) return palette[Math.min(idx, CAT_N - 1) % CAT_N];
  }
  return palette[hashKey(entityKey) % CAT_N];
}

/** Sequential magnitude colour — buckets value into CHART.seq (5 steps). */
export function seqColor(value, min, max) {
  const palette = CHART.seq;
  const v = Number(value);
  const lo = Number(min);
  const hi = Number(max);
  if (!Number.isFinite(v) || !Number.isFinite(lo) || !Number.isFinite(hi) || hi <= lo) {
    return palette[0];
  }
  const t = Math.min(1, Math.max(0, (v - lo) / (hi - lo)));
  const idx = Math.min(SEQ_N - 1, Math.floor(t * SEQ_N));
  return palette[idx];
}

/** Diverging polarity — below mid → neg, near mid → mid, above → pos. */
export function divergingColor(value, mid = 0) {
  const v = Number(value);
  const m = Number(mid) || 0;
  if (!Number.isFinite(v)) return CHART.diverging.mid;
  if (v < m) return CHART.diverging.neg;
  if (v > m) return CHART.diverging.pos;
  return CHART.diverging.mid;
}

/**
 * Keep top (max-1) rows by magnitude; fold the rest into an "Other" row.
 * keyFn picks the identity field; that field is set to "Other" on the folded row.
 */
export function foldToOther(rows, keyFn, max = 6) {
  const list = Array.isArray(rows) ? [...rows] : [];
  const cap = Math.max(1, Number(max) || CAT_N);
  list.sort((a, b) => rowMagnitude(b) - rowMagnitude(a));
  if (list.length <= cap) return list;

  const head = list.slice(0, cap - 1);
  const rest = list.slice(cap - 1);
  const template = { ...(rest[0] || {}) };
  const priorKey = typeof keyFn === "function" ? keyFn(template) : undefined;

  const other = { ...template };
  if (typeof keyFn === "function" && priorKey != null) {
    let assigned = false;
    Object.keys(other).forEach((k) => {
      if (other[k] === priorKey) {
        other[k] = "Other";
        assigned = true;
      }
    });
    if (!assigned) other.name = "Other";
  } else {
    other.name = "Other";
  }

  other.value = rest.reduce((s, r) => s + rowMagnitude(r), 0);
  if (rest.some((r) => r.count != null)) {
    other.count = rest.reduce((s, r) => s + (Number(r.count) || 0), 0);
  }
  if (rest.some((r) => r.share != null)) {
    other.share = rest.reduce((s, r) => s + (Number(r.share) || 0), 0);
  }
  if (rest.some((r) => r.impact != null)) {
    other.impact = rest.reduce((s, r) => s + (Number(r.impact) || 0), 0);
  }

  return [...head, other];
}

/** Command Centre choropleth ramps — metric maps reuse these hex stops. */
export const MAP_RAMPS = {
  achievement: [[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]],
  risk: [[0, "#10B981"], [35, "#FBBF24"], [55, "#F97316"], [70, "#EF4444"]],
  magnitude: ["#DBEAFE", "#FBBF24", "#F97316", "#EF4444"],
};

export function metricMapScale(kind, values = []) {
  if (kind === "achievement") return MAP_RAMPS.achievement;
  if (kind === "risk") return MAP_RAMPS.risk;
  const nums = (values || []).map(Number).filter((n) => Number.isFinite(n));
  const max = Math.max(0, ...nums);
  if (max <= 0) return [[0, "#94A3B8"], [1, "#3B82F6"]];
  const cols = MAP_RAMPS.magnitude;
  return [0, 0.25, 0.5, 0.85].map((t, i) => [Math.round(max * t * 100) / 100, cols[i]]);
}
