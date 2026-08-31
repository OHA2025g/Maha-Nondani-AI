import { Navigate, useLocation } from "react-router-dom";

/** Preserve query params when sending /citizen-journey to the M1 command centre. */
export default function CitizenJourneyRootRedirect() {
  const { search } = useLocation();
  return <Navigate to={`/citizen${search}`} replace />;
}
