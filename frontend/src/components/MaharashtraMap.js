import React, { useMemo, useState } from "react";
import mhDistricts from "../data/maharashtra_districts.json";

const BUBBLE_W = 760, BUBBLE_H = 560;
const LNG0 = 72.4, LNG1 = 80.9, LAT0 = 15.4, LAT1 = 22.3;
const bubbleX = (lng) => ((lng - LNG0) / (LNG1 - LNG0)) * (BUBBLE_W - 80) + 40;
const bubbleY = (lat) => ((LAT1 - lat) / (LAT1 - LAT0)) * (BUBBLE_H - 80) + 40;

function colorFor(v, scale) {
  for (let i = scale.length - 1; i >= 0; i--) {
    if (v >= scale[i][0]) return scale[i][1];
  }
  return scale[0][1];
}

function walkCoords(geom, fn) {
  if (!geom) return;
  if (geom.type === "Polygon") geom.coordinates.forEach((ring) => ring.forEach(fn));
  if (geom.type === "MultiPolygon") geom.coordinates.forEach((poly) => poly.forEach((ring) => ring.forEach(fn)));
}

function fitChoropleth(features, maxW = 640, maxH = 720) {
  let minLng = Infinity, maxLng = -Infinity, minLat = Infinity, maxLat = -Infinity;
  features.forEach((f) => walkCoords(f.geometry, ([lng, lat]) => {
    if (lng < minLng) minLng = lng;
    if (lng > maxLng) maxLng = lng;
    if (lat < minLat) minLat = lat;
    if (lat > maxLat) maxLat = lat;
  }));
  const pad = 36;
  const meanLat = ((minLat + maxLat) / 2) * (Math.PI / 180);
  const cos = Math.cos(meanLat);
  const xSpan = (maxLng - minLng) * cos;
  const ySpan = maxLat - minLat;
  const scale = Math.min((maxW - pad * 2) / xSpan, (maxH - pad * 2) / ySpan);
  const W = Math.round(xSpan * scale + pad * 2);
  const H = Math.round(ySpan * scale + pad * 2);
  const ox = pad;
  const oy = pad;
  const px = (lng) => ox + (lng - minLng) * cos * scale;
  const py = (lat) => oy + (maxLat - lat) * scale;
  return { W, H, px, py };
}

function ringPath(ring, px, py) {
  return ring.map((c, i) => `${i === 0 ? "M" : "L"}${px(c[0]).toFixed(2)},${py(c[1]).toFixed(2)}`).join(" ") + " Z";
}

function geometryPath(geom, px, py) {
  if (!geom) return "";
  if (geom.type === "Polygon") return (geom.coordinates || []).map((r) => ringPath(r, px, py)).join(" ");
  if (geom.type === "MultiPolygon") {
    return (geom.coordinates || []).map((poly) => (poly || []).map((r) => ringPath(r, px, py)).join(" ")).join(" ");
  }
  return "";
}

function centroidOf(geom) {
  const ring = geom?.type === "Polygon"
    ? geom.coordinates?.[0]
    : geom?.coordinates?.[0]?.[0];
  if (!ring || !ring.length) return null;
  let sx = 0, sy = 0, n = 0;
  ring.forEach(([lng, lat]) => { sx += lng; sy += lat; n += 1; });
  return { lng: sx / n, lat: sy / n };
}

const CHORO = fitChoropleth(mhDistricts.features || []);
const CHORO_PATHS = (mhDistricts.features || []).map((f) => ({
  name: f.properties.name,
  d: geometryPath(f.geometry, CHORO.px, CHORO.py),
  centroid: centroidOf(f.geometry),
}));

const NAME_ALIASES = {
  Aurangabad: "Ch. Sambhajinagar",
  "Chhatrapati Sambhajinagar": "Ch. Sambhajinagar",
  Osmanabad: "Dharashiv",
  "Ahmed Nagar": "Ahmednagar",
  Bombay: "Mumbai City",
};

function canonicalDistrict(name) {
  if (!name) return name;
  return NAME_ALIASES[name] || name;
}

function MapInfoCard({ row, labelKey, valueKey, unit, scale, cardFields, metricId, grain, certifyNote }) {
  if (!row) return null;
  const accent = colorFor(row[valueKey] || 0, scale);
  if (cardFields?.length) {
    return (
      <div className="flex flex-col gap-3 w-full h-full" data-testid="map-info-card">
        {cardFields.map((f) => {
          const raw = row[f.key];
          const display = f.format ? f.format(raw, row) : (raw == null ? "—" : `${raw}${f.suffix || ""}`);
          const isPrimary = f.key === valueKey;
          return (
            <div key={f.key} className="panel panel-hi px-4 py-3 w-full flex-1 flex flex-col justify-center min-h-[4.5rem]">
              <div className="text-[10px] uppercase tracking-wide text-[var(--text-3)]">{f.label}</div>
              <div
                className={`font-mono font-semibold mt-1 break-words ${isPrimary ? "text-2xl" : "text-lg"} text-[var(--text)]`}
                style={isPrimary ? { color: accent } : undefined}
              >
                {display}
              </div>
            </div>
          );
        })}
      </div>
    );
  }
  return (
    <div className="panel panel-hi px-3 py-2 pointer-events-none" style={{ minWidth: 150 }} data-testid="map-tooltip">
      {metricId && <div className="text-[10px] uppercase tracking-wide text-[var(--text-3)] font-mono">{metricId}</div>}
      <div className="font-head text-sm font-semibold text-[var(--text)]">{row[labelKey]}</div>
      {grain && <div className="text-[11px] text-[var(--text-3)]">{grain}</div>}
      {row.division && !grain && <div className="text-[11px] text-[var(--text-3)]">{row.division} Division</div>}
      {row[valueKey] != null && (
        <div className="font-mono text-lg font-bold mt-1" style={{ color: accent }}>
          {row[valueKey]}{unit ? ` ${unit}` : ""}
        </div>
      )}
      {certifyNote && <div className="text-[10px] text-[var(--text-3)] mt-1">{certifyNote}</div>}
    </div>
  );
}

export default function MaharashtraMap({
  points = [],
  valueKey,
  scale,
  unit = "",
  labelKey = "name",
  onSelect,
  active,
  variant = "choropleth",
  cardFields,
  clipToPoints = false,
  mapTitle = "MAHARASHTRA · DISTRICTS",
  metricId,
  grain,
  certifyNote,
}) {
  const [hover, setHover] = useState(null);
  const byName = useMemo(() => {
    const m = {};
    points.forEach((p) => {
      const raw = p[labelKey];
      const key = canonicalDistrict(raw);
      m[key] = p;
      if (raw && raw !== key) m[raw] = p;
    });
    return m;
  }, [points, labelKey]);

  const clippedLayout = useMemo(() => {
    if (!clipToPoints || !points.length) return null;
    const names = new Set();
    points.forEach((p) => {
      const n = canonicalDistrict(p[labelKey]);
      if (n) names.add(n);
    });
    const feats = (mhDistricts.features || []).filter((f) =>
      names.has(f.properties.name) || names.has(canonicalDistrict(f.properties.name)),
    );
    if (!feats.length) return null;
    const fit = fitChoropleth(feats);
    const paths = feats.map((f) => ({
      name: f.properties.name,
      d: geometryPath(f.geometry, fit.px, fit.py),
      centroid: centroidOf(f.geometry),
    }));
    return { fit, paths };
  }, [clipToPoints, points, labelKey]);

  const layout = clippedLayout ? clippedLayout.fit : CHORO;
  const paths = clippedLayout ? clippedLayout.paths : CHORO_PATHS;

  const resolvedScale = scale || [[0, "#94A3B8"], [1, "#3B82F6"]];
  const activeRow = active ? (byName[canonicalDistrict(active)] || byName[active]) : null;
  const cardRow = hover || activeRow;
  const identity = { metricId, grain, certifyNote };

  if (variant === "choropleth") {
    const mapSvg = (
      <svg
        viewBox={`0 0 ${layout.W} ${layout.H}`}
        preserveAspectRatio="xMidYMid meet"
        className="w-full h-auto max-h-[640px]"
        role="img"
        aria-label="Maharashtra district map"
        shapeRendering="geometricPrecision"
      >
        <rect x="1" y="1" width={layout.W - 2} height={layout.H - 2} rx="14" fill="var(--map-fill)" stroke="var(--map-stroke)" />
        <text x="18" y="26" fill="var(--map-label)" fontSize="11" fontFamily="JetBrains Mono" style={{ textRendering: "geometricPrecision" }}>
          {mapTitle}
        </text>
        {paths.map((f) => {
          const row = byName[f.name] || byName[canonicalDistrict(f.name)];
          const v = row ? (row[valueKey] || 0) : null;
          const fill = row ? colorFor(v, resolvedScale) : "#CBD5E1";
          const isActive = active && (active === f.name || canonicalDistrict(active) === f.name);
          const isHover = hover && (hover[labelKey] === f.name || canonicalDistrict(hover[labelKey]) === f.name);
          return (
            <path
              key={f.name}
              d={f.d}
              fill={fill}
              stroke={isActive ? "#0F172A" : "#334155"}
              strokeWidth={isActive || isHover ? 1.6 : 1}
              strokeLinejoin="round"
              strokeLinecap="round"
              vectorEffect="non-scaling-stroke"
              data-testid={`map-district-${f.name}`}
              style={{ cursor: onSelect && row ? "pointer" : "default", outline: "none" }}
              tabIndex={onSelect && row ? 0 : undefined}
              role={onSelect && row ? "button" : undefined}
              aria-label={onSelect && row ? `Select ${f.name} district` : undefined}
              onMouseEnter={() => setHover(row || { [labelKey]: f.name, [valueKey]: v })}
              onMouseLeave={() => setHover(null)}
              onClick={() => row && onSelect && onSelect(row)}
              onKeyDown={(e) => {
                if (!row || !onSelect) return;
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(row);
                }
              }}
            />
          );
        })}
        {active && (() => {
          const key = canonicalDistrict(active);
          const feat = paths.find((f) => f.name === key || f.name === active);
          if (!feat?.centroid || !(byName[key] || byName[active])) return null;
          return (
            <text
              x={layout.px(feat.centroid.lng)}
              y={layout.py(feat.centroid.lat)}
              textAnchor="middle"
              fill="#0f172a"
              fontSize="11"
              fontWeight="700"
              fontFamily="Inter"
              pointerEvents="none"
              style={{ textRendering: "geometricPrecision" }}
            >
              {feat.name}
            </text>
          );
        })()}
      </svg>
    );

    const legend = (
      <div className="flex items-center gap-4 mt-2 flex-wrap self-stretch">
        {resolvedScale.map((s, i) => (
          <div key={i} className="flex items-center gap-1.5 text-[11px] text-[var(--text-3)]">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: s[1] }} />
            ≥ {s[0]}{unit ? ` ${unit}` : ""}
          </div>
        ))}
        <div className="text-[11px] text-[var(--text-3)]">Palghar is listed in tables (carved from Thane, 2014 — no 2011 polygon).</div>
      </div>
    );

    if (cardFields?.length) {
      return (
        <div className="w-full" data-testid="maharashtra-map">
          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(14rem,22%)] gap-4 items-stretch">
            <div className="min-w-0 flex flex-col items-center">{mapSvg}</div>
            <div className="w-full min-w-0">
              {cardRow ? (
                <MapInfoCard
                  row={cardRow}
                  labelKey={labelKey}
                  valueKey={valueKey}
                  unit={unit}
                  scale={resolvedScale}
                  cardFields={cardFields}
                  {...identity}
                />
              ) : (
                <div className="panel p-4 h-full flex items-center justify-center text-sm text-[var(--text-3)] text-center">
                  Hover or select a district to see District, Division, ₹ Cr and Ach %
                </div>
              )}
            </div>
          </div>
          {legend}
        </div>
      );
    }

    return (
      <div className="relative w-full flex flex-col items-center" data-testid="maharashtra-map">
        {mapSvg}
        {cardRow && (
          <div className="absolute top-3 right-3 pointer-events-none">
            <MapInfoCard
              row={cardRow}
              labelKey={labelKey}
              valueKey={valueKey}
              unit={unit}
              scale={resolvedScale}
              {...identity}
            />
          </div>
        )}
        {legend}
      </div>
    );
  }

  const maxV = Math.max(...points.map((p) => p[valueKey] || 0), 1);

  return (
    <div className="relative w-full" data-testid="maharashtra-map">
      <svg viewBox={`0 0 ${BUBBLE_W} ${BUBBLE_H}`} className="w-full h-auto" preserveAspectRatio="xMidYMid meet">
        <defs>
          <radialGradient id="mapGlow" cx="50%" cy="40%" r="70%">
            <stop offset="0%" stopColor="var(--map-fill)" />
            <stop offset="100%" stopColor="var(--map-fill-alt)" />
          </radialGradient>
        </defs>
        <rect x="8" y="8" width={BUBBLE_W - 16} height={BUBBLE_H - 16} rx="16" fill="url(#mapGlow)" stroke="var(--map-stroke)" />
        {[...Array(8)].map((_, i) => (
          <line key={"v" + i} x1={40 + i * 90} y1="20" x2={40 + i * 90} y2={BUBBLE_H - 20} stroke="var(--map-grid)" strokeWidth="1" />
        ))}
        {[...Array(6)].map((_, i) => (
          <line key={"h" + i} x1="20" y1={40 + i * 90} x2={BUBBLE_W - 20} y2={40 + i * 90} stroke="var(--map-grid)" strokeWidth="1" />
        ))}
        <text x="24" y="30" fill="var(--map-label)" fontSize="11" fontFamily="JetBrains Mono">MAHARASHTRA · IGR GRID</text>

        {points.map((p, i) => {
          const v = p[valueKey] || 0;
          const r = 7 + (v / maxV) * 16;
          const c = colorFor(v, resolvedScale);
          const isActive = active && active === p[labelKey];
          return (
            <g key={i} transform={`translate(${bubbleX(p.lng)},${bubbleY(p.lat)})`}
              onMouseEnter={() => setHover(p)} onMouseLeave={() => setHover(null)}
              onClick={() => onSelect && onSelect(p)}
              onKeyDown={(e) => {
                if (!onSelect) return;
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(p);
                }
              }}
              tabIndex={onSelect ? 0 : undefined}
              role={onSelect ? "button" : undefined}
              aria-label={onSelect ? `Select ${p[labelKey] || "district"}` : undefined}
              style={{ cursor: onSelect ? "pointer" : "default", outline: "none" }} data-testid={`map-node-${i}`}>
              <circle r={r + 6} fill={c} opacity="0.14" />
              <circle r={r} fill={c} opacity="0.85" stroke={isActive ? "#fff" : c} strokeWidth={isActive ? 2 : 0} />
            </g>
          );
        })}
      </svg>

      {hover && (
        <div className="absolute top-3 right-3 pointer-events-none">
          <MapInfoCard
            row={hover}
            labelKey={labelKey}
            valueKey={valueKey}
            unit={unit}
            scale={resolvedScale}
            cardFields={cardFields}
            {...identity}
          />
        </div>
      )}

      <div className="flex items-center gap-4 mt-2 flex-wrap">
        {resolvedScale.map((s, i) => (
          <div key={i} className="flex items-center gap-1.5 text-[11px] text-[var(--text-3)]">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: s[1] }} />
            ≥ {s[0]}{unit ? ` ${unit}` : ""}
          </div>
        ))}
      </div>
    </div>
  );
}
