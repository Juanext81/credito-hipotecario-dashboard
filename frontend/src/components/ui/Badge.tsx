"use client";

/**
 * Badge — status pill for credit answer states.
 *
 * Requirements: 7.1
 */

import React from "react";

export type BadgeStatus = "approved" | "rejected" | "pending" | "conditional";

const statusClasses: Record<BadgeStatus, string> = {
  approved: "bg-brand-primary text-brand-black",
  rejected: "bg-brand-danger text-white",
  pending: "bg-brand-pending text-white",
  conditional: "bg-brand-conditional text-brand-black",
};

const statusLabels: Record<BadgeStatus, string> = {
  approved: "Aprobado",
  rejected: "Rechazado",
  pending: "Pendiente",
  conditional: "Condicional",
};

interface BadgeProps {
  status: BadgeStatus;
  /** Override the default label derived from status. */
  label?: string;
  className?: string;
}

export function Badge({ status, label, className = "" }: BadgeProps) {
  return (
    <span
      className={[
        "inline-flex items-center rounded-full px-2.5 py-0.5",
        "text-xs font-semibold uppercase tracking-wide",
        statusClasses[status],
        className,
      ].join(" ")}
    >
      {label ?? statusLabels[status]}
    </span>
  );
}
