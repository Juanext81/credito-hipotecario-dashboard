"use client";

/**
 * Modal — dark overlay dialog with focus trap.
 *
 * Requirements: 7.1
 */

import React, { useEffect, useRef } from "react";
import { Card } from "./Card";

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
  /** Override Card accent for danger scenarios. */
  accent?: "primary" | "danger" | "none";
}

const FOCUSABLE =
  'a[href], button:not([disabled]), textarea, input, select, [tabindex]:not([tabindex="-1"])';

export function Modal({ isOpen, onClose, title, children, footer, accent = "primary" }: ModalProps) {
  const dialogRef = useRef<HTMLDivElement>(null);

  // Focus trap
  useEffect(() => {
    if (!isOpen) return;

    const dialog = dialogRef.current;
    if (!dialog) return;

    const focusable = Array.from(dialog.querySelectorAll<HTMLElement>(FOCUSABLE));
    const first = focusable[0];
    const last = focusable[focusable.length - 1];

    first?.focus();

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
        return;
      }
      if (e.key !== "Tab") return;
      if (focusable.length === 0) {
        e.preventDefault();
        return;
      }
      if (e.shiftKey) {
        if (document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        }
      } else {
        if (document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      aria-modal="true"
      role="dialog"
      aria-labelledby={title ? "modal-title" : undefined}
    >
      {/* Overlay */}
      <div
        className="absolute inset-0 bg-brand-black/80"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Dialog */}
      <div ref={dialogRef} className="relative z-10 w-full max-w-lg">
        <Card
          accent={accent}
          header={
            title || true ? (
              <div className="flex items-center justify-between">
                {title && (
                  <h2
                    id="modal-title"
                    className="text-base font-semibold text-brand-off-white font-heading"
                  >
                    {title}
                  </h2>
                )}
                <button
                  onClick={onClose}
                  aria-label="Cerrar"
                  className={[
                    "ml-auto p-1 rounded transition-colors text-brand-border",
                    "hover:text-brand-primary focus-visible:outline-none",
                    "focus-visible:ring-2 focus-visible:ring-brand-primary",
                  ].join(" ")}
                >
                  {/* X icon */}
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    className="w-5 h-5"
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
            ) : undefined
          }
        >
          <div className="text-sm text-brand-off-white">{children}</div>
          {footer && (
            <div className="mt-4 flex justify-end gap-3 border-t border-brand-border pt-4">
              {footer}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
