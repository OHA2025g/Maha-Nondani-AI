/** Citizen Journey module dashboard helpers. */

export function cjModulePath(moduleId) {
  return `/citizen-journey/module/${encodeURIComponent(moduleId)}`;
}

/** Primary visual route per module — command centre / experience / module dashboard. */
export const CJ_MODULE_HREF = {
  M1: "/citizen",
  M2: "/citizen-journey/module/M2",
  M3: "/citizen-journey/module/M3",
  M4: "/citizen-journey/digital",
  M5: "/citizen-journey/payment",
  M6: "/citizen-journey/appointment",
  M7: "/citizen-journey/support",
  M8: "/citizen-journey/grievance",
  M9: "/citizen-journey/satisfaction",
  M10: "/citizen-journey/language",
  M11: "/citizen-journey/mining",
  M12: "/citizen-journey/incidents",
  M13: "/citizen-journey/improvement",
  M14: "/citizen-journey/data-quality",
  M15: "/citizen-journey/governance",
};

export const CJ_MODULE_NAV_ORDER = [
  "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12", "M13", "M14", "M15",
];

export function cjModuleHref(moduleId) {
  return CJ_MODULE_HREF[moduleId] || cjModulePath(moduleId);
}

/** M2/M3 use the module dashboard; others use command centre or dedicated experience pages. */
export function cjModuleUsesDashboard(moduleId) {
  return moduleId === "M2" || moduleId === "M3";
}

export function shouldRedirectModuleRoute(moduleId) {
  if (!moduleId) return false;
  return !cjModuleUsesDashboard(moduleId) && cjModuleHref(moduleId) !== cjModulePath(moduleId);
}

export const CJ_MODULES_META = {
  M1: { short: "Executive", icon: "command" },
  M2: { short: "Funnel", icon: "funnel" },
  M3: { short: "Friction", icon: "heatmap" },
  M4: { short: "Digital", icon: "digital" },
  M5: { short: "Payment", icon: "payment" },
  M6: { short: "Appointment", icon: "office" },
  M7: { short: "Support", icon: "support" },
  M8: { short: "Grievance", icon: "grievance" },
  M9: { short: "Satisfaction", icon: "csat" },
  M10: { short: "Language", icon: "language" },
  M11: { short: "Mining", icon: "paths" },
  M12: { short: "Incidents", icon: "incident" },
  M13: { short: "Improvement", icon: "experiments" },
  M14: { short: "Data Quality", icon: "dq" },
  M15: { short: "Governance", icon: "registry" },
};
