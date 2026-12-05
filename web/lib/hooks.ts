// Small React hooks shared by every screen.

import { useCallback, useEffect, useState } from "react";

/** Run an async action and track its result, error and busy state. */
export function useAction<T, Args extends unknown[]>(action: (...args: Args) => Promise<T>) {
  const [result, setResult] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const run = useCallback(
    async (...args: Args) => {
      setBusy(true);
      setError("");
      try {
        const value = await action(...args);
        setResult(value);
        return value;
      } catch (problem) {
        setError(problem instanceof Error ? problem.message : String(problem));
      } finally {
        setBusy(false);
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
