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

export function isExecutivePath(pathname) {
  return pathname === "/" || pathname.startsWith("/executive/");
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
