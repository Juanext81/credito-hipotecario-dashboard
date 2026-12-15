"use client";

/**
 * Spinner — animated yellow ring loading indicator.
 *
 * Requirements: 7.1, 7.2
 */

import React from "react";

type SpinnerSize = "sm" | "md" | "lg";

const sizeClasses: Record<SpinnerSize, string> = {
  sm: "w-4 h-4 border-2",
  md: "w-6 h-6 border-2",
  lg: "w-10 h-10 border-4",
};

interface SpinnerProps {
  size?: SpinnerSize;
  className?: string;
  label?: string;
}

export function Spinner({ size = "md", className = "", label = "Cargando" }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label={label}
      className={`inline-block rounded-full border-brand-primary border-t-transparent animate-spin ${sizeClasses[size]} ${className}`}
    />
  );
}
