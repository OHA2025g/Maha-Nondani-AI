import {
  LayoutDashboard, TrendingUp, ShieldAlert, Share2,
  Building2, Receipt, Users, Map, ClipboardList, User, Settings, FlaskConical,
} from "lucide-react";

/** PDF §8 Executive workspaces — sidebar submenu under Command Centre */
export const EXECUTIVE_WORKSPACES = [
  { id: 1, short: "State Overview", name: "State Executive Overview" },
  { id: 2, short: "Revenue & Target", name: "Revenue and Target Performance" },
  { id: 3, short: "Registration & Market", name: "Registration and Market Activity" },
  { id: 4, short: "District & SRO", name: "District and SRO Performance" },
  { id: 5, short: "Pendency & SLA", name: "Pendency and SLA Command" },
  { id: 6, short: "Citizen Service", name: "Citizen Service and Appointments" },
  { id: 7, short: "Workforce & Capacity", name: "Workforce and Capacity Optimisation" },
  { id: 8, short: "Risk Assurance", name: "Risk and Revenue Assurance" },
  { id: 9, short: "ASR & Geospatial", name: "ASR and Geospatial Intelligence" },
  { id: 10, short: "Refund & Grievance", name: "Refund, Adjudication and Grievance" },
  { id: 11, short: "Inspection & Recovery", name: "Inspection, Audit and Recovery" },
  { id: 12, short: "Payments & Challan", name: "Payments, Challan and Defacement" },
  { id: 13, short: "System Health", name: "System Health and Service Continuity" },
  { id: 14, short: "Data Quality", name: "Data Quality and Certification" },
  { id: 15, short: "Action Centre", name: "Action Centre and Management Packs" },
];

export function workspacePath(id) {
  return `/executive/workspaces/${id}`;
}

/** DIG Command Centre packs — analogue HQ workspace IDs, same catalog KPI ids. */
export const DIVISION_WORKSPACES = [
  { id: 1, short: "Division Overview", name: "Division Overview", hqIds: [1] },
  { id: 2, short: "District league", name: "District league", hqIds: [4] },
  { id: 3, short: "SRO command", name: "SRO command", hqIds: [7] },
  { id: 4, short: "Pendency & SLA", name: "Pendency and SLA", hqIds: [5] },
  { id: 5, short: "Risk & refund", name: "Risk and refund", hqIds: [8, 10] },
  { id: 6, short: "Citizen", name: "Citizen and appointments", hqIds: [6] },
  { id: 7, short: "Action pack", name: "Action pack", hqIds: [15] },
];

export const IGR_DIVISIONS = ["Konkan", "Pune", "Nashik", "Ch. Sambhajinagar", "Amravati", "Nagpur"];

/** Same district names as backend/seed.py DIVISIONS. */
export const IGR_DIVISION_DISTRICTS = {
  Konkan: ["Mumbai City", "Mumbai Suburban", "Thane", "Palghar", "Raigad", "Ratnagiri", "Sindhudurg"],
  Pune: ["Pune", "Satara", "Sangli", "Solapur", "Kolhapur"],
  Nashik: ["Nashik", "Dhule", "Nandurbar", "Jalgaon", "Ahmednagar"],
  "Ch. Sambhajinagar": ["Ch. Sambhajinagar", "Jalna", "Beed", "Latur", "Dharashiv", "Nanded", "Parbhani", "Hingoli"],
  Amravati: ["Amravati", "Akola", "Yavatmal", "Buldhana", "Washim"],
  Nagpur: ["Nagpur", "Wardha", "Bhandara", "Gondia", "Chandrapur", "Gadchiroli"],
};

export const IGR_DISTRICTS = IGR_DIVISIONS.flatMap((d) => IGR_DIVISION_DISTRICTS[d]);

export const IGR_DISTRICT_DIVISION = Object.fromEntries(
  IGR_DIVISIONS.flatMap((div) => (IGR_DIVISION_DISTRICTS[div] || []).map((name) => [name, div])),
);

export function defaultSroOffice(district) {
  return district === "Pune" ? "Haveli No. 1, Pune" : `${district} SRO 1`;
}

export function districtCommandPath(district) {
  if (!district) return "/district";
  return `/district?district=${encodeURIComponent(district)}`;
}

export function sroCommandPath(district, office) {
  const qs = new URLSearchParams();
  if (district) qs.set("district", district);
  if (office) qs.set("office", office);
  const q = qs.toString();
  return q ? `/sro?${q}` : "/sro";
}

/** Map demo Haveli office (JWT) onto seed "{district} SRO {i}" rows. */
export function matchSroOffice(rows, office, district) {
  const list = Array.isArray(rows) ? rows : [];
  if (!list.length) return null;
  const exact = list.find((s) => s.name === office || s.code === office);
  if (exact) return exact;
  if (office === "Haveli No. 1, Pune") {
    const haveli = list.find((s) => s.name === "Pune SRO 1" || s.district === "Pune");
    if (haveli) {
      return list.find((s) => s.name === "Pune SRO 1") || haveli;
    }
  }
  const inDist = district ? list.filter((s) => s.district === district) : list;
  return inDist.find((s) => s.name === `${district} SRO 1`) || inDist[0] || null;
}

/** JDR Command Centre packs — analogue HQ workspace IDs, same catalog KPI ids. */
export const DISTRICT_WORKSPACES = [
  { id: 1, short: "District Overview", name: "District Overview", hqIds: [1] },
  { id: 2, short: "SRO league", name: "SRO league", hqIds: [4] },
  { id: 3, short: "SRO command", name: "SRO command", hqIds: [7] },
  { id: 4, short: "Pendency & SLA", name: "Pendency and SLA", hqIds: [5] },
  { id: 5, short: "Risk & refund", name: "Risk and refund", hqIds: [8, 10] },
  { id: 6, short: "Citizen", name: "Citizen and appointments", hqIds: [6] },
  { id: 7, short: "Action pack", name: "Action pack", hqIds: [15] },
];

export function divisionWorkspacePath(id, division) {
  const base = `/division/workspaces/${id}`;
  if (!division) return base;
  const qs = new URLSearchParams({ division });
  return `${base}?${qs.toString()}`;
}

export function districtWorkspacePath(id, district) {
  const base = `/district/workspaces/${id}`;
  if (!district) return base;
  const qs = new URLSearchParams({ district });
  return `${base}?${qs.toString()}`;
}

/** SRO Command Centre packs — analogue HQ workspace IDs, same catalog KPI ids. */
export const SRO_WORKSPACES = [
  { id: 1, short: "Office Overview", name: "Office Overview", hqIds: [1] },
  { id: 2, short: "Capacity", name: "Capacity snapshot", hqIds: [4] },
  { id: 3, short: "Queue & wait", name: "Queue and wait", hqIds: [7] },
  { id: 4, short: "Pendency & SLA", name: "Pendency and SLA", hqIds: [5] },
  { id: 5, short: "Risk & refund", name: "Risk and refund", hqIds: [8, 10] },
  { id: 6, short: "Citizen", name: "Citizen and appointments", hqIds: [6] },
  { id: 7, short: "Action pack", name: "Action pack", hqIds: [15] },
];

export function sroWorkspacePath(id, district, office) {
  const base = `/sro/workspaces/${id}`;
  if (!district && !office) return base;
  const qs = new URLSearchParams();
  if (district) qs.set("district", district);
  if (office) qs.set("office", office);
  const q = qs.toString();
  return q ? `${base}?${q}` : base;
}

export function isExecutivePath(pathname) {
  return pathname === "/" || pathname.startsWith("/executive/")
    || pathname === "/division" || (pathname || "").startsWith("/division/")
    || pathname === "/district" || (pathname || "").startsWith("/district/")
    || pathname === "/sro" || (pathname || "").startsWith("/sro/");
}

const DRILL_EXACT = new Set(["/forecast", "/risk", "/fraud", "/office", "/refund", "/citizen", "/asr"]);

export function isDrillPath(pathname) {
  if (isExecutivePath(pathname)) return true;
  if (pathname.startsWith("/metrics/")) return true;
  return DRILL_EXACT.has(pathname);
}

export const MODULES = [
  { key: "executive", num: 1, path: "/", label: "Executive Command Centre", short: "Command Centre", icon: LayoutDashboard, hasChildren: true },
  { key: "forecast", num: 2, path: "/forecast", label: "Revenue Forecasting", short: "Forecasting", icon: TrendingUp },
  { key: "risk", num: 3, path: "/risk", label: "Undervaluation & Leakage Risk", short: "Risk Engine", icon: ShieldAlert },
  { key: "fraud", num: 4, path: "/fraud", label: "Fraud & Collusion Networks", short: "Fraud Networks", icon: Share2 },
  { key: "office", num: 5, path: "/office", label: "Office Performance & Capacity", short: "Office Performance", icon: Building2 },
  { key: "refund", num: 6, path: "/refund", label: "Refund & Adjudication", short: "Refund & Adjudication", icon: Receipt },
  { key: "citizen", num: 7, path: "/citizen", label: "Citizen Journey & Experience", short: "Citizen Journey", icon: Users },
  { key: "asr", num: 8, path: "/asr", label: "Property Market & ASR", short: "ASR Decision-Support", icon: Map },
  { key: "work", num: 9, path: "/work", label: "Work Queue", short: "Work Queue", icon: ClipboardList },
  { key: "labs", num: 10, path: "/labs", label: "Capability Labs", short: "Capability Labs", icon: FlaskConical },
  { key: "profile", num: 11, path: "/profile", label: "My Profile", short: "Profile", icon: User },
  { key: "admin", num: 12, path: "/admin", label: "Administration", short: "Admin", icon: Settings, hqOnly: true },
];

export const ROLES = ["IGR-HQ", "DIG", "JDR", "SRO"];
