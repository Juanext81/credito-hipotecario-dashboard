"use client";

/**
 * Credit Answers management page.
 *
 * Provides:
 *  - Sticky filter bar: constructora dropdown, status filter chips
 *    (dismissible yellow/red tags), date-range inputs, "Limpiar Filtros" ghost button
 *  - CreditAnswerTable below the filter bar
 *
 * Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6
 */

import React, { useCallback, useEffect, useState } from "react";
import { PageWrapper } from "@/components/layout/PageWrapper";
import { Button } from "@/components/ui/Button";
import { CreditAnswerTable } from "@/components/CreditAnswerTable";
import { useAuth } from "@/providers/AuthProvider";
import type { BadgeStatus } from "@/components/ui/Badge";
import type { CreditAnswerFilters } from "@/components/CreditAnswerTable";

// ── Types ─────────────────────────────────────────────────────────────────────

interface ConstructoraOption {
  id: string;
  name: string;
}

// ── Status chip configuration ──────────────────────────────────────────────────

interface StatusChip {
  value: BadgeStatus;
  label: string;
  /** Tailwind classes when the chip is ACTIVE (selected). */
  activeClasses: string;
  /** Tailwind classes when the chip is INACTIVE (not selected). */
  inactiveClasses: string;
}

const STATUS_CHIPS: StatusChip[] = [
  {
    value: "approved",
    label: "Aprobado",
    activeClasses: "bg-brand-primary text-brand-black border-brand-primary",
    inactiveClasses:
      "bg-transparent text-brand-primary border-brand-primary hover:bg-brand-primary/10",
  },
  {
    value: "rejected",
    label: "Rechazado",
    activeClasses: "bg-brand-danger text-white border-brand-danger",
    inactiveClasses:
      "bg-transparent text-brand-danger border-brand-danger hover:bg-brand-danger/10",
  },
  {
    value: "pending",
    label: "Pendiente",
    activeClasses: "bg-[#E67E22] text-white border-[#E67E22]",
    inactiveClasses:
      "bg-transparent text-[#E67E22] border-[#E67E22] hover:bg-[#E67E22]/10",
  },
  {
    value: "conditional",
    label: "Condicional",
    activeClasses: "bg-brand-primary-tint text-brand-black border-brand-primary-tint",
    inactiveClasses:
      "bg-transparent text-brand-primary-tint border-brand-primary-tint hover:bg-brand-primary-tint/10",
  },
];

// ── Icons ─────────────────────────────────────────────────────────────────────

function XIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-3 h-3"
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

function FunnelIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-4 h-4 text-brand-primary shrink-0"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M3 3a1 1 0 011-1h12a1 1 0 01.707 1.707L13 8.414V15a1 1 0 01-.553.894l-4 2A1 1 0 017 17v-8.586L3.293 4.707A1 1 0 013 4V3z"
        clipRule="evenodd"
      />
    </svg>
  );
}

// ── Component ─────────────────────────────────────────────────────────────────

export default function CreditAnswersPage() {
  const { accessToken } = useAuth();

  const [constructoras, setConstructoras] = useState<ConstructoraOption[]>([]);
  const [filters, setFilters] = useState<CreditAnswerFilters>({
    constructoraId: "",
    status: "",
    dateFrom: "",
    dateTo: "",
  });

  // Bump to trigger a table refetch independent of filter changes
  const [refreshKey, setRefreshKey] = useState(0);

  // ── Load constructora options for the dropdown ────────────────────────────

  useEffect(() => {
    if (!accessToken) return;
    fetch("/api/v1/constructoras?page=1&page_size=200&status=active", {
      headers: { Authorization: `Bearer ${accessToken}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((json) => {
        if (json?.items) setConstructoras(json.items);
      })
      .catch(() => {});
  }, [accessToken]);

  // ── Filter helpers ────────────────────────────────────────────────────────

  const setStatusFilter = useCallback((value: BadgeStatus | "") => {
    setFilters((f) => ({ ...f, status: value }));
  }, []);

  const clearFilters = useCallback(() => {
    setFilters({ constructoraId: "", status: "", dateFrom: "", dateTo: "" });
  }, []);

  const hasActiveFilters =
    !!filters.constructoraId ||
    !!filters.status ||
    !!filters.dateFrom ||
    !!filters.dateTo;

  // ── Render ─────────────────────────────────────────────────────────────────

  return (
    <PageWrapper
      title="Respuestas de Crédito"
      breadcrumbs={[
        { label: "Dashboard", href: "/dashboard" },
        { label: "Respuestas de Crédito" },
      ]}
    >
      {/* ── Sticky filter bar ────────────────────────────────────────────── */}
      <div className="sticky top-0 z-20 bg-brand-black border-b border-brand-border mb-6 -mx-6 lg:-mx-8 px-6 lg:px-8 py-3">
        <div className="flex flex-wrap items-center gap-3">
          {/* Filter icon label */}
          <span className="flex items-center gap-1.5 text-sm text-brand-border font-medium shrink-0">
            <FunnelIcon />
            Filtros
          </span>

          {/* Constructora dropdown */}
          <select
            value={filters.constructoraId}
            onChange={(e) =>
              setFilters((f) => ({ ...f, constructoraId: e.target.value }))
            }
            aria-label="Filtrar por constructora"
            className={[
              "rounded-md px-3 py-1.5 text-sm",
              "bg-[#1A1A1A] border border-brand-border text-brand-off-white",
              "focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
              "min-w-[12rem]",
            ].join(" ")}
          >
            <option value="">Todas las constructoras</option>
            {constructoras.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>

          {/* Status filter chips */}
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filtrar por estado">
            {STATUS_CHIPS.map((chip) => {
              const isActive = filters.status === chip.value;
              return (
                <button
                  key={chip.value}
                  type="button"
                  onClick={() => setStatusFilter(isActive ? "" : chip.value)}
                  aria-pressed={isActive}
                  aria-label={`${isActive ? "Quitar filtro" : "Filtrar por"} ${chip.label}`}
                  className={[
                    "inline-flex items-center gap-1 rounded-full px-3 py-1",
                    "text-xs font-semibold uppercase tracking-wide border transition-colors",
                    "focus:outline-none focus:ring-2 focus:ring-brand-primary focus:ring-offset-2 focus:ring-offset-brand-black",
                    isActive ? chip.activeClasses : chip.inactiveClasses,
                  ].join(" ")}
                >
                  {chip.label}
                  {isActive && (
                    <span aria-hidden="true">
                      <XIcon />
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          {/* Date range */}
          <div className="flex items-center gap-2">
            <label htmlFor="credit-date-from" className="sr-only">
              Desde
            </label>
            <input
              id="credit-date-from"
              type="date"
              value={filters.dateFrom}
              onChange={(e) =>
                setFilters((f) => ({ ...f, dateFrom: e.target.value }))
              }
              aria-label="Fecha desde"
              placeholder="Desde"
              className={[
                "rounded-md px-3 py-1.5 text-sm",
                "bg-[#1A1A1A] border border-brand-border text-brand-off-white",
                "focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
                "[color-scheme:dark]",
              ].join(" ")}
            />
            <span className="text-brand-border text-xs">–</span>
            <label htmlFor="credit-date-to" className="sr-only">
              Hasta
            </label>
            <input
              id="credit-date-to"
              type="date"
              value={filters.dateTo}
              onChange={(e) =>
                setFilters((f) => ({ ...f, dateTo: e.target.value }))
              }
              aria-label="Fecha hasta"
              placeholder="Hasta"
              className={[
                "rounded-md px-3 py-1.5 text-sm",
                "bg-[#1A1A1A] border border-brand-border text-brand-off-white",
                "focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
                "[color-scheme:dark]",
              ].join(" ")}
            />
          </div>

          {/* Clear filters */}
          {hasActiveFilters && (
            <Button
              variant="ghost"
              size="sm"
              onClick={clearFilters}
              aria-label="Limpiar todos los filtros"
            >
              Limpiar Filtros
            </Button>
          )}
        </div>
      </div>

      {/* ── Credit Answer table ───────────────────────────────────────────── */}
      <CreditAnswerTable filters={filters} refreshKey={refreshKey} />
    </PageWrapper>
  );
}
