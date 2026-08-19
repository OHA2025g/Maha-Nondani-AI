import { useState, useEffect, useCallback } from "react";
import api from "./api";
import { useAuth } from "../context/AuthContext";
import { formatApiError } from "./metricQuery";

export default function useFetch(url, deps = []) {
  const { role, previewDivision, previewDistrict, previewOffice } = useAuth() || {};
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [errorMeta, setErrorMeta] = useState(null);
  const [loading, setLoading] = useState(true);

  const run = useCallback(() => {
    if (!url) {
      setLoading(false);
      return;
    }
    setLoading(true);
    api.get(url)
      .then((r) => { setData(r.data); setError(null); setErrorMeta(null); })
      .catch((e) => {
        const detail = e.response?.data?.detail;
        setError(formatApiError(detail || e.message));
        setErrorMeta({
          status: e.response?.status,
          code: detail && typeof detail === "object" ? detail.code : undefined,
        });
      })
      .finally(() => setLoading(false));
  }, [url]);

  useEffect(() => { run(); }, [url, role, previewDivision, previewDistrict, previewOffice, run, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
  return { data, error, errorMeta, loading, refetch: run };
}
