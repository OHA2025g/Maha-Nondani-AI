import React, { useMemo, useState } from "react";
import useFetch from "../lib/useFetch";
import { useDrill } from "../lib/drillContext";

function Sel({ label, name, value, onChange, options }) {
  return (
    <label className="text-[11px] text-[var(--text-3)] flex flex-col gap-0.5">
      {label}
      <select
        className="btn-ghost text-xs px-2 py-1 min-w-[7rem]"
        name={name}
        value={value || ""}
        onChange={(e) => onChange(name, e.target.value || null)}
      >
        <option value="">All</option>
        {(options || []).map((o) => (
          <option key={String(o)} value={o}>{o}</option>
        ))}
      </select>
    </label>
  );
}

export function misQueryString(filters, drill) {
  const p = new URLSearchParams();
  const merged = { ...filters };
  if (drill?.fy) merged.fy = merged.fy || drill.fy;
  if (drill?.district) merged.district = drill.district;
  if (drill?.division && drill.geoLevel === "division") merged.division = drill.division;
  if (drill?.geoLevel === "sro" && drill.geoKey) merged.sro = drill.geoKey;
  Object.entries(merged).forEach(([k, v]) => {
    if (v) p.set(k, v);
  });
  return p.toString();
}

export default function MisFilters({ filters, onChange }) {
  const drill = useDrill();
  const { data } = useFetch("/executive/mis/dimensions");
  const dim = React.useMemo(() => data?.dimensions || {}, [data]);
  const [open, setOpen] = useState(false);

  const lockedDistrict = drill.district || "";
  const lockedSro = drill.geoLevel === "sro" ? drill.geoKey : "";

  const compact = useMemo(() => ([
    { name: "district", label: "District", options: dim.districts, value: lockedDistrict || filters.district },
    { name: "sro", label: "SRO", options: dim.sros, value: lockedSro || filters.sro },
    { name: "fy", label: "FY", options: dim.fys, value: filters.fy || drill.fy },
    { name: "month", label: "Month", options: dim.months, value: filters.month },
    { name: "propertyType", label: "Property Type", options: dim.property_types, value: filters.propertyType },
  ]), [dim, filters, lockedDistrict, lockedSro, drill.fy]);

  const extra = [
    { name: "quarter", label: "Quarter", options: dim.quarters },
    { name: "year", label: "Year", options: ["2024", "2025", "2026"] },
    { name: "documentType", label: "Document Type", options: dim.document_types },
    { name: "serviceType", label: "Service Type", options: dim.service_types },
    { name: "landType", label: "Land Type", options: dim.land_types },
    { name: "urbanRural", label: "Urban/Rural", options: dim.urban_rural },
    { name: "officer", label: "Officer", options: dim.officers },
    { name: "gender", label: "Gender", options: dim.genders },
    { name: "ageGroup", label: "Age Group", options: dim.age_groups },
    { name: "ageBucket", label: "Age Bucket", options: dim.age_buckets },
    { name: "slot", label: "Time Slot", options: dim.slots },
    { name: "reason", label: "Reject Reason", options: dim.reasons },
    { name: "block", label: "Block", options: dim.blocks },
    { name: "municipality", label: "Municipality", options: dim.municipalities },
    { name: "valueRange", label: "Value Range", options: dim.value_ranges },
    { name: "defaceStatus", label: "Deface Status", options: dim.deface_statuses },
    { name: "inspectionTeam", label: "Inspection Team", options: dim.inspection_teams },
    { name: "auditYear", label: "Audit Year", options: dim.audit_years },
    { name: "dataField", label: "Data Field", options: dim.data_fields },
  ];

  return (
    <div className="panel p-3 mb-4" data-testid="mis-filters">
      <div className="flex flex-wrap gap-3 items-end">
        {compact.map((c) => (
          <Sel
            key={c.name}
            label={c.label}
            name={c.name}
            value={c.value}
            options={c.options}
            onChange={(name, v) => {
              if (name === "district" && v) drill.setDrill({ geoLevel: "district", geoKey: v });
              if (name === "district" && !v) drill.setDrill({ geoLevel: "state", geoKey: "Maharashtra" });
              if (name === "sro" && v) drill.setDrill({ geoLevel: "sro", geoKey: v, district: drill.district });
              if (name === "fy" && v) drill.setFy(v);
              onChange({ ...filters, [name]: v });
            }}
          />
        ))}
        <button type="button" className="btn-ghost text-xs px-2 py-1" onClick={() => setOpen((o) => !o)}>
          {open ? "Hide screenshot filters" : "All screenshot filters"}
        </button>
      </div>
      {open && (
        <div className="flex flex-wrap gap-3 items-end mt-3 pt-3 border-t border-[var(--line)]">
          {extra.map((c) => (
            <Sel
              key={c.name}
              label={c.label}
              name={c.name}
              value={filters[c.name]}
              options={c.options}
              onChange={(name, v) => onChange({ ...filters, [name]: v })}
            />
          ))}
        </div>
      )}
    </div>
  );
}
