"use client";

/**
 * Card — slate surface container with accent top-border.
 * Updated to use the lighter slate-700 surface for better visual depth.
 * Requirements: 7.1
 */

import React from "react";

type AccentColor = "primary" | "danger" | "accent" | "none";

const accentClasses: Record<AccentColor, string> = {
  primary: "border-t-4 border-t-brand-primary",
  danger:  "border-t-4 border-t-brand-danger",
  accent:  "border-t-4 border-t-brand-accent",
  none:    "",
};

interface CardProps {
  header?: React.ReactNode;
  children: React.ReactNode;
  accent?: AccentColor;
  className?: string;
  /** Extra padding variant */
  compact?: boolean;
}

export function Card({ header, children, accent = "primary", className = "", compact = false }: CardProps) {
  return (
    <div
      className={[
        // slate-700 surface — noticeably lighter than the page background (slate-900)
        "bg-brand-bg-card rounded-xl shadow-md overflow-hidden",
        "border border-brand-border-subtle",
        accentClasses[accent],
        className,
      ].join(" ")}
    >
      {header && (
        <div className="px-5 py-3 border-b border-brand-border-subtle">
          {header}
        </div>
      )}
      <div className={compact ? "px-4 py-3" : "px-5 py-4"}>{children}</div>
    </div>
  );
}
