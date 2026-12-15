/**
 * useLoadingIndicator — sets a loading flag for any operation exceeding 500 ms.
 *
 * Requirements: 7.2
 */

import { useCallback, useRef, useState } from "react";

const THRESHOLD_MS = 500;

export function useLoadingIndicator() {
  const [isLoading, setIsLoading] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const startLoading = useCallback(() => {
    timerRef.current = setTimeout(() => {
      setIsLoading(true);
    }, THRESHOLD_MS);
  }, []);

  const stopLoading = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    setIsLoading(false);
  }, []);

  /**
   * Wraps an async operation and shows a loading indicator if it takes
   * longer than 500 ms.
   */
  const withLoading = useCallback(
    async <T>(fn: () => Promise<T>): Promise<T> => {
      startLoading();
      try {
        return await fn();
      } finally {
        stopLoading();
      }
    },
    [startLoading, stopLoading]
  );

  return { isLoading, withLoading };
}
