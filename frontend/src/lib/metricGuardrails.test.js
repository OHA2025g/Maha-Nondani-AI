import {
  emptyStateLabel,
  grainBanners,
  isInventedCatalogId,
  nextDrillAllowed,
  observedSeries,
  omitEmptyBuckets,
} from "./metricGuardrails";

test("invented DIV/DIST/SRO numeric ids are rejected", () => {
  expect(isInventedCatalogId("DIV-01")).toBe(true);
  expect(isInventedCatalogId("DIST-12")).toBe(true);
  expect(isInventedCatalogId("SRO-01")).toBe(true);
  expect(isInventedCatalogId("SRO-REV")).toBe(false);
  expect(isInventedCatalogId("ZONE-01")).toBe(false);
  expect(isInventedCatalogId("PAY-01")).toBe(false);
});

test("empty buckets and null series points are omitted", () => {
  expect(omitEmptyBuckets([{ bucket: "0–15", count: 0 }, { bucket: "15–30", count: 3 }])).toEqual([
    { bucket: "15–30", count: 3 },
  ]);
  expect(observedSeries([{ period: "Apr", value: null }, { period: "May", value: 0 }])).toEqual([
    { period: "May", value: 0 },
  ]);
});

test("SRO empty copy asks to change office", () => {
  expect(emptyStateLabel({ sro: "PUN-019" })).toMatch(/office/);
});

test("SYS and PEAK drill limits; week never allowed", () => {
  expect(nextDrillAllowed("SYS", "district", "Pune")).toBe(false);
  expect(nextDrillAllowed("SYS", "system", "iSarita")).toBe(true);
  expect(nextDrillAllowed("PEAK", "week", "12")).toBe(false);
  expect(nextDrillAllowed("PEAK", "month", "Apr")).toBe(true);
  expect(nextDrillAllowed("ASR", "zone", "DIV-01")).toBe(false);
  expect(nextDrillAllowed("PAY", "defaceStatus", "Pending")).toBe(true);
});

test("collision and grain banners keep PAY-01 as count", () => {
  const banners = grainBanners({
    id: "PAY-01",
    family: "PAY",
    collision: { canonical_decision: "Retain catalog Challans Generated (count) as PAY-01." },
    grain_notes: ["PAY-01 is Challans Generated (count). Do not overlay MIS ₹ Cr."],
  });
  expect(banners.some((b) => b.testid === "metric-collision-banner")).toBe(true);
  expect(banners.some((b) => b.testid === "metric-pay01-banner")).toBe(true);
});
