import React, { createContext, useCallback, useContext, useMemo, useState } from "react";

const DrillContext = createContext(null);

const INITIAL = {
  metricId: null,
  geoLevel: "state",
  geoKey: "Maharashtra",
  division: null,
  district: null,
  slices: {},
  fy: "2025-26",
};

export function DrillProvider({ children }) {
  const [metricId, setMetricIdState] = useState(INITIAL.metricId);
  const [geoLevel, setGeoLevel] = useState(INITIAL.geoLevel);
  const [geoKey, setGeoKey] = useState(INITIAL.geoKey);
  const [division, setDivision] = useState(INITIAL.division);
  const [district, setDistrict] = useState(INITIAL.district);
  const [slices, setSlices] = useState(INITIAL.slices);
  const [fy, setFy] = useState(INITIAL.fy);
  const [requestedTab, setRequestedTab] = useState(null);

  const setMetricId = useCallback((id) => {
    setMetricIdState((cur) => (cur === id ? null : id));
  }, []);

  const setSlice = useCallback((key, value) => {
    setSlices((s) => {
      const next = { ...s };
      if (value == null || s[key] === value) delete next[key];
      else next[key] = value;
      return next;
    });
  }, []);

  const setDrill = useCallback((patch) => {
    if (!patch) return;
    if (Object.prototype.hasOwnProperty.call(patch, "metricId")) {
      setMetricIdState(patch.metricId);
    }
    if (patch.fy) setFy(patch.fy);
    if (patch.slices) {
      setSlices((s) => ({ ...s, ...patch.slices }));
    }
    if (patch.geoLevel) {
      setGeoLevel(patch.geoLevel);
      if (patch.geoKey != null) setGeoKey(patch.geoKey);
      if (patch.geoLevel === "state") {
        setDivision(null);
        setDistrict(null);
        setGeoKey(patch.geoKey || "Maharashtra");
      } else if (patch.geoLevel === "division") {
        setDivision(patch.geoKey);
        setDistrict(null);
      } else if (patch.geoLevel === "district") {
        setDistrict(patch.geoKey);
        if (patch.division) setDivision(patch.division);
      } else if (patch.geoLevel === "sro") {
        if (patch.district) setDistrict(patch.district);
        if (patch.division) setDivision(patch.division);
      }
    }
  }, []);

  const requestTab = useCallback((id) => setRequestedTab(id), []);
  const consumeTab = useCallback(() => setRequestedTab(null), []);

  const clear = useCallback(() => {
    setMetricIdState(INITIAL.metricId);
    setGeoLevel(INITIAL.geoLevel);
    setGeoKey(INITIAL.geoKey);
    setDivision(INITIAL.division);
    setDistrict(INITIAL.district);
    setSlices(INITIAL.slices);
    setRequestedTab(null);
  }, []);

  const breadcrumb = useMemo(() => {
    const items = [{ level: "state", key: "Maharashtra" }];
    if (division) items.push({ level: "division", key: division });
    if (district) items.push({ level: "district", key: district });
    if (geoLevel === "sro") items.push({ level: "sro", key: geoKey });
    return items;
  }, [division, district, geoLevel, geoKey]);

  const active = Boolean(
    metricId || geoLevel !== "state" || Object.keys(slices).length > 0,
  );

  const value = useMemo(() => ({
    metricId, geoLevel, geoKey, division, district, slices, fy, requestedTab,
    setMetricId, setSlice, setDrill, setFy, requestTab, consumeTab, clear, breadcrumb, active,
  }), [
    metricId, geoLevel, geoKey, division, district, slices, fy, requestedTab,
    setMetricId, setSlice, setDrill, requestTab, consumeTab, clear, breadcrumb, active,
  ]);

  return <DrillContext.Provider value={value}>{children}</DrillContext.Provider>;
}

export function useDrill() {
  const ctx = useContext(DrillContext);
  if (!ctx) throw new Error("useDrill requires DrillProvider");
  return ctx;
}

export function useDrillOptional() {
  return useContext(DrillContext);
}
