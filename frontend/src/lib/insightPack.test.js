import { buildInsightPack, catalogMetricId, num } from "./insightPack";

test("num unwraps stamped KPI objects", () => {
  expect(num({ value: 82, meta: { id: "REV-08" } })).toBe(82);
  expect(num("12.5")).toBe(12.5);
  expect(num(null)).toBe(null);
});

test("executive pack uses existing achievement and league", () => {
  const pack = buildInsightPack("executive", {
    kpis: { achievement: 88, pendency: 1200, sla_compliance: 91, risk_index: 40 },
    league: [{ name: "Satara", achievement: 71, division: "Pune" }],
    run_rate: { gap_to_target_cr: 12 },
    priority_actions: [{ title: "Review Satara", district: "Satara", severity: "High", metric: "Revenue Gap" }],
  }, { grain: "statewide" });
  expect(pack.insights.some((i) => /88%/.test(i.title))).toBe(true);
  expect(pack.actions[0].title).toMatch(/Satara/);
  expect(pack.actions[0].module).toBe("executive");
  expect(pack.actions[0].metric).toBe("REV-08");
  expect(pack.insights.find((i) => i.id === "ex-worst")?.district).toBe("Satara");
  expect(pack.insights.find((i) => i.id === "ex-ach")?.metric).toBe("REV-08");
});

test("catalogMetricId maps legacy labels", () => {
  expect(catalogMetricId("Revenue Gap")).toBe("REV-08");
  expect(catalogMetricId("REV-09")).toBe("REV-09");
  expect(catalogMetricId("unknown")).toBe(null);
});

test("forecast pack surfaces alerts recommendation", () => {
  const pack = buildInsightPack("forecast", {
    kpis: { revenue_ytd: 100, fy_forecast: 140, expected_gap: 8, target_probability: 62, risk_level: "Amber" },
    alerts: [{ title: "Q4 shortfall", recommendation: "Hold weekly JDR huddle", lead_days: 21, severity: "High" }],
    district_forecast: [{ district: "Pune", target_prob: 31, forecast_cr: 40, division: "Pune" }],
  });
  expect(pack.recommendations[0].title).toMatch(/JDR huddle/);
  expect(pack.actions.some((a) => a.district === "Pune")).toBe(true);
});

test("workspace pack uses catalog tile ids", () => {
  const pack = buildInsightPack("workspace", {
    tiles: [{ id: "REV-08", value: 91, meta: { label: "Achievement", certify_match: false } }],
    certify: { matched: 0, total: 1, status: "drift" },
    extras: { geo_breakdown: [{ name: "Satara", achievement: 70, division: "Pune" }] },
  });
  expect(pack.insights.some((i) => i.detail?.includes("REV-08"))).toBe(true);
  expect(pack.actions[0].metric).toBe("REV-08");
});

test("risk pack does not invent DIV catalog ids", () => {
  const pack = buildInsightPack("risk", {
    kpis: { high_risk_cases: 14, confirmed_cases: 3, reviewable_exposure_cr: 2.1, false_positive_rate: 15 },
    pareto: [{ reason: "Undervaluation", count: 9 }],
    heat: [{ name: "Pune", risk_index: 72, cases: 5, division: "Pune" }],
  }, { cases: [{ district: "Pune" }] });
  const blob = JSON.stringify(pack);
  expect(blob).not.toMatch(/DIV-/);
  expect(pack.actions[0].metric).toBe("RSK-04");
});
