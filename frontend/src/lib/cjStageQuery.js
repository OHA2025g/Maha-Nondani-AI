/** Stage drill URL helpers for 12-stage citizen journey model. */

export function stageSlug(stage) {
  return String(stage || "")
    .toLowerCase()
    .replace(/ \/ /g, "-")
    .replace(/\//g, "-")
    .replace(/ /g, "-");
}

export function cjStagePath(slugOrStage) {
  const slug = slugOrStage.includes(" ") ? stageSlug(slugOrStage) : slugOrStage;
  return `/citizen-journey/stage/${encodeURIComponent(slug)}`;
}

export const CJ_EXPERIENCE_PATHS = {
  digital: "/citizen-journey/digital",
  payment: "/citizen-journey/payment",
  appointment: "/citizen-journey/appointment",
  support: "/citizen-journey/support",
  grievance: "/citizen-journey/grievance",
  satisfaction: "/citizen-journey/satisfaction",
  language: "/citizen-journey/language",
  mining: "/citizen-journey/mining",
  incidents: "/citizen-journey/incidents",
  improvement: "/citizen-journey/improvement",
  dataQuality: "/citizen-journey/data-quality",
  governance: "/citizen-journey/governance",
};
