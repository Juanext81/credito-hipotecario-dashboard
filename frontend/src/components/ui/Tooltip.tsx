"use client";

/**
 * Tooltip — dark background with yellow text, appears above children.
 *
 * Uses CSS-only absolute positioning (no JS positioning library).
 * Shows on hover and on focus of the wrapped child.
 *
 * Requirements: 7.1
 */

import React from "react";

interface TooltipProps {
  content: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export function Tooltip({ content, children, className = "" }: TooltipProps) {
  return (
    <span className={`relative inline-flex group ${className}`}>
      {children}
      <span
        role="tooltip"
        className={[
          // Visibility controlled by group-hover / group-focus-within
          "pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-2",
          "z-50 whitespace-nowrap rounded-md px-2.5 py-1.5",
          "bg-brand-surface text-brand-primary text-xs font-medium shadow-lg",
          // Arrow
          "after:content-[''] after:absolute after:top-full after:left-1/2 after:-translate-x-1/2",
          "after:border-4 after:border-transparent after:border-t-brand-surface",
          // Transitions
          "opacity-0 scale-95 transition-all duration-150 origin-bottom",
          "group-hover:opacity-100 group-hover:scale-100",
          "group-focus-within:opacity-100 group-focus-within:scale-100",
        ].join(" ")}
      >
        {content}
      </span>
    </span>
  );
}
