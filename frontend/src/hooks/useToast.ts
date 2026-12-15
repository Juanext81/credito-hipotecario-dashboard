"use client";

/**
 * useToast — context-based toast notification system.
 *
 * Usage:
 *   1. Wrap the app (or layout) with <ToastProvider>.
 *   2. Inside any child component call:
 *        const { toast } = useToast();
 *        toast.success("Guardado exitosamente");
 *        toast.error("No se pudo guardar");
 *        toast.info("Recuerda completar todos los campos");
 *
 * Toasts auto-dismiss after 4 000 ms.  Up to 3 toasts are kept in state;
 * adding a 4th silently drops the oldest.
 *
 * Requirements: 7.2
 */

import React, {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
} from "react";

// ── Types ────────────────────────────────────────────────────────────────────

export type ToastVariant = "success" | "error" | "info";

export interface ToastItem {
  id: string;
  variant: ToastVariant;
  message: string;
  createdAt: number;
}

interface ToastAPI {
  /** Display a yellow success toast. */
  success: (message: string) => void;
  /** Display a red error toast. */
  error: (message: string) => void;
  /** Display a dark-gray informational toast. */
  info: (message: string) => void;
}

interface ToastContextValue {
  toasts: ToastItem[];
  toast: ToastAPI;
  dismiss: (id: string) => void;
}

// ── Context ───────────────────────────────────────────────────────────────────

const ToastContext = createContext<ToastContextValue | null>(null);
ToastContext.displayName = "ToastContext";

// ── Provider ──────────────────────────────────────────────────────────────────

const AUTO_DISMISS_MS = 4_000;
const MAX_TOASTS = 3;

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const counterRef = useRef(0);
  const timerMap = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  const dismiss = useCallback((id: string) => {
    // Cancel the auto-dismiss timer if the user closes manually.
    const timer = timerMap.current.get(id);
    if (timer !== undefined) {
      clearTimeout(timer);
      timerMap.current.delete(id);
    }
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const add = useCallback(
    (variant: ToastVariant, message: string) => {
      const id = `toast-${++counterRef.current}`;
      const item: ToastItem = { id, variant, message, createdAt: Date.now() };

      setToasts((prev) => {
        // Drop the oldest if already at capacity, then append the new one.
        const trimmed = prev.length >= MAX_TOASTS ? prev.slice(1) : prev;
        return [...trimmed, item];
      });

      // Schedule auto-dismiss.
      const timer = setTimeout(() => dismiss(id), AUTO_DISMISS_MS);
      timerMap.current.set(id, timer);
    },
    [dismiss]
  );

  const toast = useMemo<ToastAPI>(
    () => ({
      success: (message) => add("success", message),
      error:   (message) => add("error",   message),
      info:    (message) => add("info",    message),
    }),
    [add]
  );

  const value = useMemo<ToastContextValue>(
    () => ({ toasts, toast, dismiss }),
    [toasts, toast, dismiss]
  );

  return React.createElement(ToastContext.Provider, { value }, children);
}

// ── Hook ──────────────────────────────────────────────────────────────────────

export function useToast(): Pick<ToastContextValue, "toast"> {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used inside <ToastProvider>.");
  }
  return { toast: ctx.toast };
}

/**
 * Internal hook used only by <ToastContainer> to read the full context
 * (toasts array + dismiss).  Not exported from the public barrel.
 */
export function useToastContext(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToastContext must be used inside <ToastProvider>.");
  }
  return ctx;
}
