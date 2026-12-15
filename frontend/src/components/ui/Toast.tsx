"use client";

/**
 * Toast — visual toast notification component.
 *
 * Three variants:
 *   success — yellow bg (#F5C500), black text, ✓ icon
 *   error   — red bg (#C0392B), white text, ✗ icon
 *   info    — dark gray bg (#2C2C2C), yellow icon, off-white text
 *
 * Each toast auto-dismisses after 4 s; a progress bar drains left-to-right
 * in a slightly darker shade to show the remaining time.
 *
 * Up to 3 toasts stack at the bottom-right of the viewport (fixed).
 * Newer toasts appear above older ones (flex-col-reverse).
 *
 * Animate in: translate-y + opacity transition (Tailwind CSS).
 * Animate out: same in reverse (driven by the exiting class set by the hook).
 *
 * Accessibility:
 *   success/info → role="status"  aria-live="polite"
 *   error        → role="alert"   aria-live="assertive"
 *
 * Requirements: 7.2
 */

import React, { useEffect, useRef, useState } from "react";
import { useToastContext } from "@/hooks/useToast";
import type { ToastItem, ToastVariant } from "@/hooks/useToast";

// ── Auto-dismiss duration must match the hook constant ────────────────────────
const DURATION_MS = 4_000;

// ── Variant style maps ────────────────────────────────────────────────────────

const bgColor: Record<ToastVariant, string> = {
  success: "bg-brand-primary",         // #F5C500
  error:   "bg-brand-danger",          // #C0392B
  info:    "bg-brand-surface",         // #2C2C2C
};

const textColor: Record<ToastVariant, string> = {
  success: "text-brand-black",         // #0D0D0D
  error:   "text-brand-off-white",     // #F5F5F5
  info:    "text-brand-off-white",     // #F5F5F5
};

const progressColor: Record<ToastVariant, string> = {
  success: "bg-[#D4A900]",   // slightly darker than #F5C500
  error:   "bg-[#962D22]",   // slightly darker than #C0392B
  info:    "bg-brand-border", // #4A4A4A
};

const closeHoverColor: Record<ToastVariant, string> = {
  success: "hover:text-brand-surface",
  error:   "hover:text-brand-off-white",
  info:    "hover:text-brand-primary",
};

// ── Icons ─────────────────────────────────────────────────────────────────────

function CheckIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-5 h-5 shrink-0"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function ErrorIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-5 h-5 shrink-0"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function InfoIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-5 h-5 shrink-0 text-brand-primary"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function variantIcon(variant: ToastVariant) {
  if (variant === "success") return <CheckIcon />;
  if (variant === "error")   return <ErrorIcon />;
  return <InfoIcon />;
}

// ── Single Toast item ─────────────────────────────────────────────────────────

interface ToastCardProps {
  item: ToastItem;
  onDismiss: (id: string) => void;
}

function ToastCard({ item, onDismiss }: ToastCardProps) {
  const { variant, message, id } = item;

  // Controls enter/exit animation.
  const [visible, setVisible] = useState(false);

  // Trigger the enter animation after mount so the transition runs.
  useEffect(() => {
    const raf = requestAnimationFrame(() => setVisible(true));
    return () => cancelAnimationFrame(raf);
  }, []);

  // Animate out shortly before the toast is removed by the context.
  useEffect(() => {
    const timer = setTimeout(() => {
      setVisible(false);
    }, DURATION_MS - 300); // start exit 300 ms before removal
    return () => clearTimeout(timer);
  }, []);

  // Progress bar: drains from 100 % to 0 % over DURATION_MS.
  const progressRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = progressRef.current;
    if (!el) return;
    // Start at full width, animate to 0 over the duration.
    el.style.transition = "none";
    el.style.width = "100%";
    // Allow the browser to paint the full bar before starting the animation.
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        if (!progressRef.current) return;
        progressRef.current.style.transition = `width ${DURATION_MS}ms linear`;
        progressRef.current.style.width = "0%";
      });
    });
  }, []);

  const ariaRole    = variant === "error" ? "alert" : "status";
  const ariaLive    = variant === "error" ? "assertive" : "polite";

  return (
    <div
      role={ariaRole}
      aria-live={ariaLive}
      aria-atomic="true"
      className={[
        // Shape
        "relative overflow-hidden rounded-lg shadow-lg",
        "min-w-[280px] max-w-[400px] px-4 py-3",
        // Colour
        bgColor[variant],
        textColor[variant],
        // Enter/exit animation
        "transition-all duration-300 ease-out",
        visible
          ? "opacity-100 translate-y-0"
          : "opacity-0 translate-y-4",
      ].join(" ")}
    >
      {/* ── Main row ────────────────────────────────────────────────────── */}
      <div className="flex items-start gap-3">
        {/* Icon */}
        <span className="mt-0.5">{variantIcon(variant)}</span>

        {/* Message */}
        <p className="flex-1 text-sm font-medium leading-snug">{message}</p>

        {/* Close button */}
        <button
          type="button"
          onClick={() => onDismiss(id)}
          aria-label="Cerrar notificación"
          className={[
            "shrink-0 mt-0.5 opacity-70 transition-opacity",
            "hover:opacity-100",
            closeHoverColor[variant],
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-current rounded",
          ].join(" ")}
        >
          {/* × glyph */}
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="w-4 h-4"
            viewBox="0 0 20 20"
            fill="currentColor"
            aria-hidden="true"
          >
            <path
              fillRule="evenodd"
              d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
              clipRule="evenodd"
            />
          </svg>
        </button>
      </div>

      {/* ── Progress bar ────────────────────────────────────────────────── */}
      <div
        className={[
          "absolute bottom-0 left-0 h-[3px]",
          progressColor[variant],
        ].join(" ")}
        ref={progressRef}
        aria-hidden="true"
      />
    </div>
  );
}

// ── ToastContainer ────────────────────────────────────────────────────────────

/**
 * Renders all active toasts from the nearest <ToastProvider>.
 * Place this once inside the provider — the dashboard layout is the right spot.
 *
 * Toasts stack at the bottom-right; newest appears on top (flex-col-reverse).
 */
export function ToastContainer() {
  const { toasts, dismiss } = useToastContext();

  if (toasts.length === 0) return null;

  return (
    <div
      className={[
        "fixed bottom-6 right-6 z-50",
        "flex flex-col-reverse gap-3",
        "pointer-events-none",
      ].join(" ")}
      aria-label="Notificaciones"
    >
      {toasts.map((item) => (
        <div key={item.id} className="pointer-events-auto">
          <ToastCard item={item} onDismiss={dismiss} />
        </div>
      ))}
    </div>
  );
}
