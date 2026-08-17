import { useState, useEffect, useCallback } from "react";
import api from "./api";
import { useAuth } from "../context/AuthContext";

export default function useFetch(url, deps = []) {
  const { role } = useAuth() || {};
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const run = useCallback(() => {
    if (!url) {
      setLoading(false);
      return;
    }
    setLoading(true);
    api.get(url)
      .then((r) => { setData(r.data); setError(null); })
      .catch((e) => setError(e.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [url]);

  useEffect(() => { run(); /* eslint-disable-next-line */ }, [url, role, ...deps]);
  return { data, error, loading, refetch: run };
}
