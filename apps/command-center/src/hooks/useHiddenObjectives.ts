import { useCallback, useEffect, useState } from "react";

/** Persisted dismissals from the Command Center sidebar (objectives + projects). */
export const HIDDEN_OBJECTIVES_STORAGE_KEY = "campus-omega-hidden-objectives";

function readHiddenIds(): Set<string> {
  try {
    const raw = localStorage.getItem(HIDDEN_OBJECTIVES_STORAGE_KEY);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw) as unknown;
    if (!Array.isArray(parsed)) return new Set();
    return new Set(parsed.filter((id): id is string => typeof id === "string"));
  } catch {
    return new Set();
  }
}

function writeHiddenIds(ids: Set<string>): void {
  try {
    localStorage.setItem(HIDDEN_OBJECTIVES_STORAGE_KEY, JSON.stringify([...ids]));
  } catch {
    /* localStorage unavailable */
  }
}

export function useHiddenObjectives() {
  const [hiddenIds, setHiddenIds] = useState<Set<string>>(() => readHiddenIds());

  useEffect(() => {
    writeHiddenIds(hiddenIds);
  }, [hiddenIds]);

  const hideItem = useCallback((id: string) => {
    setHiddenIds((prev) => {
      if (prev.has(id)) return prev;
      const next = new Set(prev);
      next.add(id);
      return next;
    });
  }, []);

  const isHidden = useCallback((id: string) => hiddenIds.has(id), [hiddenIds]);

  const restoreAll = useCallback(() => {
    setHiddenIds(new Set());
  }, []);

  return { hiddenIds, hideItem, isHidden, restoreAll };
}
