// Small React hooks shared by every screen.

import { useCallback, useEffect, useRef, useState } from "react";

const WAITING_MS = 15_000;
const REFRESH_MS = 10 * 60_000;

/** Run an async action and track its result, error and busy state. Run it again before it has finished,
 *  and only the newest answer counts. */
export function useAction<T, Args extends unknown[]>(action: (...args: Args) => Promise<T>) {
  const [result, setResult] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const newest = useRef(0);

  const run = useCallback(
    async (...args: Args) => {
      const turn = ++newest.current;
      const isNewest = () => turn === newest.current;
      setBusy(true);
      setError("");
      try {
        const value = await action(...args);
        if (isNewest()) setResult(value);
        return value;
      } catch (problem) {
        if (isNewest()) setError(problem instanceof Error ? problem.message : String(problem));
      } finally {
        if (isNewest()) setBusy(false);
      }
    },
    [action],
  );

  return { result, error, busy, run, setResult };
}

/** Load data once when the screen opens (and again when `reload` is called). */
export function useLoad<T>(load: () => Promise<T>) {
  const action = useAction(load);
  const { run } = action;
  useEffect(() => {
    run();
  }, [run]);
  return { ...action, reload: run };
}

const isEmpty = (result: unknown) => result === null || (Array.isArray(result) && result.length === 0);

/** Load data that changes: again every few minutes while the screen is open or, while there is none yet
 *  (a server that has just woken up is still collecting it), every few seconds. */
export function useLive<T>(load: () => Promise<T>, isMissing: (result: T | null) => boolean = isEmpty) {
  const { reload, ...loaded } = useLoad(load);
  const missing = isMissing(loaded.result);
  useEffect(() => {
    const timer = setInterval(reload, missing ? WAITING_MS : REFRESH_MS);
    return () => clearInterval(timer);
  }, [missing, reload]);
  return loaded;
}
