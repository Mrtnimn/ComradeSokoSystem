import { useCallback, useEffect, useRef, useState } from 'react';
import { getFirstErrorMessage } from '../api/errors';
import { fetchListings } from '../api/listings';

export function useListings(paramsKey, params, fetcher = fetchListings) {
  const [state, setState] = useState({
    items: [],
    count: 0,
    hasNext: false,
    hasPrev: false,
    loading: true,
    error: '',
  });
  const [reloadTick, setReloadTick] = useState(0);
  const requestIdRef = useRef(0);

  const reload = useCallback(() => {
    setReloadTick((tick) => tick + 1);
  }, []);

  useEffect(() => {
    const requestId = requestIdRef.current + 1;
    requestIdRef.current = requestId;
    const controller = new AbortController();

    Promise.resolve().then(() => {
      if (requestIdRef.current === requestId) {
        setState((prev) => ({ ...prev, loading: true, error: '' }));
      }
    });

    fetcher(params, { signal: controller.signal })
      .then((data) => {
        if (requestIdRef.current !== requestId) {
          return;
        }
        const results = Array.isArray(data) ? data : data?.results || [];
        setState({
          items: results,
          count: typeof data?.count === 'number' ? data.count : results.length,
          hasNext: Boolean(data?.next),
          hasPrev: Boolean(data?.previous),
          loading: false,
          error: '',
        });
      })
      .catch((err) => {
        if (controller.signal.aborted || err?.code === 'ERR_CANCELED') {
          return;
        }
        if (requestIdRef.current !== requestId) {
          return;
        }
        setState((prev) => ({
          ...prev,
          loading: false,
          error: getFirstErrorMessage(err, 'Could not load listings.'),
        }));
      });

    return () => {
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paramsKey, reloadTick, fetcher]);

  return { ...state, reload };
}
