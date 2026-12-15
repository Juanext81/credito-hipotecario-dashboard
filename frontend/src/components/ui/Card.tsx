"use client";

/**
 * Card — dark surface container with a yellow top-border accent.
 *
 * Requirements: 7.1
 */

import React from "react";

type AccentColor = "primary" | "danger" | "none";

const accentClasses: Record<AccentColor, string> = {
  primary: "border-t-4 border-t-brand-primary",
  danger: "border-t-4 border-t-brand-danger",
  none: "",
};

interface CardProps {
  header?: React.ReactNode;
  children: React.ReactNode;
  accent?: AccentColor;
  className?: string;
}

export function Card({ header, children, accent = "primary", className = "" }: CardProps) {
  return (
    <div
      className={[
        "bg-brand-surface rounded-lg shadow-lg overflow-hidden",
        accentClasses[accent],
        className,
      ].join(" ")}
    >
      {header && (
        <div className="px-5 py-4 border-b border-brand-border">
          {header}
        </div>
      )}
      <div className="px-5 py-4">{children}</div>
    </div>
  );
}
