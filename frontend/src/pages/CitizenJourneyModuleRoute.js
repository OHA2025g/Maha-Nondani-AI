import { Navigate, useParams } from "react-router-dom";
import CitizenJourneyExperience from "./CitizenJourneyExperience";

const EXPERIENCES = new Set([
  "digital",
  "payment",
  "appointment",
  "support",
  "grievance",
  "satisfaction",
  "language",
  "mining",
  "incidents",
  "improvement",
  "data-quality",
  "governance",
]);

/** Validates /citizen-journey/:experience without RR v5 regex path syntax (unsupported in RR7). */
export default function CitizenJourneyModuleRoute() {
  const { experience } = useParams();
  if (!EXPERIENCES.has(experience)) {
    return <Navigate to="/citizen" replace />;
  }
  return <CitizenJourneyExperience />;
}
