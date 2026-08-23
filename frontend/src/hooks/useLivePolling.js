import { useState, useEffect, useCallback, useRef } from "react";

export function useLivePolling(fetchFn, { intervalMs = 8000, deps = [] } = {}) {
  const [data, setData]               = useState(null);
  const [loading, setLoading]         = useState(true);
  const [error, setError]             = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [pulse, setPulse]             = useState(false);
  const firstLoad                     = useRef(true);

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const result = await fetchFn();
      setData(result);
      setError(null);
      setLastUpdated(new Date());
      if (!firstLoad.current) {
        setPulse(true);
        setTimeout(() => setPulse(false), 600);
      }
      firstLoad.current = false;
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, deps); // eslint-disable-line

  useEffect(() => {
    load(false);
    const interval = setInterval(() => load(true), intervalMs);
    return () => clearInterval(interval);
  }, deps); // eslint-disable-line

  return { data, loading, error, lastUpdated, pulse, reload: () => load(true) };
}
