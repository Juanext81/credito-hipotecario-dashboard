"use client";

/**
 * CreditAnswerTable — filterable, paginated credit answer list.
 *
 * Visual design: dark surface, yellow/red brand palette, design-system UI
 * components. PII fields are pre-masked by the backend and displayed with a
 * lock icon + dimmed italic style to communicate masking to the user.
 *
 * Row-level status changes are restricted to admin role and emit toast
 * notifications on success/error.
 *
 * Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6
 */

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { useAuth } from "@/providers/AuthProvider";
import { useLoadingIndicator } from "@/hooks/useLoadingIndicator";
import { useToast } from "@/hooks/useToast";
import {
  Badge,
  Button,
  Pagination,
  Spinner,
  Table,
} from "@/components/ui";
import type { BadgeStatus } from "@/components/ui";

// ── Types ────────────────────────────────────────────────────────────────────

interface CreditAnswer {
  id: string;
  application_id: string;
  applicant_name_masked: string;
  applicant_rut_masked: string;
  requested_amount: string;
  status: BadgeStatus;
  constructora_name: string;
  constructora_id: string;
  created_at: string;
  updated_at: string;
}

export interface CreditAnswerFilters {
  constructoraId?: string;
  status?: BadgeStatus | "";
  dateFrom?: string;
  dateTo?: string;
}

interface Props {
  /** Filters controlled by the parent page. */
  filters: CreditAnswerFilters;
  /** Bump to trigger a refetch without changing filters. */
  refreshKey?: number;
}

// ── Constants ─────────────────────────────────────────────────────────────────

const PAGE_SIZE_OPTIONS = [25, 50, 100] as const;

const STATUS_OPTIONS: Array<{ value: BadgeStatus; label: string }> = [
  { value: "approved",    label: "Aprobado" },
  { value: "rejected",    label: "Rechazado" },
  { value: "pending",     label: "Pendiente" },
  { value: "conditional", label: "Condicional" },
];

const columnHelper = createColumnHelper<CreditAnswer>();

// ── Icons ─────────────────────────────────────────────────────────────────────

function LockIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="inline w-3 h-3 mr-1 text-brand-border shrink-0"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function DownloadIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-4 h-4"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm3.293-7.707a1 1 0 011.414 0L9 10.586V3a1 1 0 112 0v7.586l1.293-1.293a1 1 0 111.414 1.414l-3 3a1 1 0 01-1.414 0l-3-3a1 1 0 010-1.414z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function WarningIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-10 h-10 text-brand-danger shrink-0"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
        clipRule="evenodd"
      />
    </svg>
  );
}

// ── Masked PII cell ───────────────────────────────────────────────────────────

function MaskedField({ value }: { value: string }) {
  return (
    <span className="italic text-brand-border/70 text-xs" title="Campo enmascarado">
      <LockIcon />
      {value}
    </span>
  );
}

// ── Status change select ──────────────────────────────────────────────────────

interface StatusSelectProps {
  rowId: string;
  current: BadgeStatus;
  isAdmin: boolean;
  onStatusChange: (id: string, next: BadgeStatus) => Promise<void>;
}

function StatusSelect({ rowId, current, isAdmin, onStatusChange }: StatusSelectProps) {
  const [busy, setBusy] = useState(false);

  async function handleChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const next = e.target.value as BadgeStatus;
    if (next === current) return;
    setBusy(true);
    try {
      await onStatusChange(rowId, next);
    } finally {
      setBusy(false);
    }
  }

  if (!isAdmin) {
    // Non-admin: render read-only Badge
    return <Badge status={current} />;
  }

  return (
    <div className="flex items-center gap-2">
      {busy ? (
        <Spinner size="sm" label="Actualizando estado" />
      ) : (
        <select
          value={current}
          onChange={handleChange}
          disabled={busy}
          aria-label="Cambiar estado"
          className={[
            "rounded-md px-2 py-1 text-xs font-medium",
            "bg-[#1E293B] border border-brand-primary text-brand-off-white",
            "focus:outline-none focus:ring-2 focus:ring-brand-primary",
            "disabled:opacity-50 disabled:cursor-not-allowed",
          ].join(" ")}
        >
          {STATUS_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      )}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────

export function CreditAnswerTable({ filters, refreshKey = 0 }: Props) {
  const { accessToken, user } = useAuth();
  const { isLoading, withLoading } = useLoadingIndicator();
  const { toast } = useToast();
  const isAdmin = user?.role === "admin";

  const [data, setData] = useState<CreditAnswer[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [pageSize, setPageSize] = useState<25 | 50 | 100>(25);
  const [exporting, setExporting] = useState(false);

  // ── Reset page when filters change ────────────────────────────────────────

  useEffect(() => {
    setPage(1);
  }, [filters, refreshKey]);

  // ── Fetch ──────────────────────────────────────────────────────────────────

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (filters.constructoraId) params.set("constructora_id", filters.constructoraId);
    if (filters.status)         params.set("status", filters.status);
    if (filters.dateFrom)       params.set("date_from", new Date(filters.dateFrom).toISOString());
    if (filters.dateTo)         params.set("date_to", new Date(filters.dateTo).toISOString());

    const res = await fetch(`/api/v1/credit-answers?${params}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!res.ok) return;
    const json = await res.json();
    setData(json.items ?? []);
    setTotal(json.total ?? 0);
    setTotalPages(json.pages ?? 1);
  }, [accessToken, page, pageSize, filters]);

  useEffect(() => {
    withLoading(fetchData);
  }, [fetchData]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Status change ──────────────────────────────────────────────────────────

  const handleStatusChange = useCallback(
    async (id: string, next: BadgeStatus) => {
      if (!accessToken) return;
      const res = await fetch(`/api/v1/credit-answers/${id}/status`, {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status: next }),
      });
      if (res.ok) {
        setData((prev) =>
          prev.map((row) => (row.id === id ? { ...row, status: next } : row))
        );
        toast.success("Estado actualizado");
      } else {
        const err = await res.json().catch(() => ({}));
        toast.error(err.detail ?? "Error al actualizar el estado");
      }
    },
    [accessToken, toast]
  );

  // ── Export ─────────────────────────────────────────────────────────────────
  const handleExport = useCallback(async () => {
    if (!accessToken || exporting) return;
    setExporting(true);
    try {
      const params = new URLSearchParams();
      if (filters.constructoraId) params.set("constructora_id", filters.constructoraId);
      if (filters.status)         params.set("status", filters.status);
      if (filters.dateFrom)       params.set("date_from", new Date(filters.dateFrom).toISOString());
      if (filters.dateTo)         params.set("date_to", new Date(filters.dateTo).toISOString());

      const res = await fetch(`/api/v1/credit-answers/export?${params}`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!res.ok) {
        toast.error("No se pudo generar la exportación");
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `respuestas_credito_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      toast.success("Exportación descargada");
    } finally {
      setExporting(false);
    }
  }, [accessToken, exporting, filters, toast]);

  // ── Columns ────────────────────────────────────────────────────────────────

  const columns = useMemo(
    () => [
      columnHelper.accessor("application_id", {
        header: "ID Solicitud",
        cell: (info) => (
          <span className="font-mono text-xs text-brand-off-white">
            {info.getValue()}
          </span>
        ),
      }),
      columnHelper.accessor("applicant_name_masked", {
        header: "Nombre",
        cell: (info) => <MaskedField value={info.getValue()} />,
      }),
      columnHelper.accessor("applicant_rut_masked", {
        header: "RUT",
        cell: (info) => <MaskedField value={info.getValue()} />,
      }),
      columnHelper.accessor("requested_amount", {
        header: "Monto",
        cell: (info) =>
          new Intl.NumberFormat("es-CL", {
            style: "currency",
            currency: "CLP",
            maximumFractionDigits: 0,
          }).format(Number(info.getValue())),
      }),
      columnHelper.accessor("status", {
        header: "Estado",
        cell: (info) => {
          const row = info.row.original;
          return (
            <StatusSelect
              rowId={row.id}
              current={info.getValue()}
              isAdmin={isAdmin}
              onStatusChange={handleStatusChange}
            />
          );
        },
      }),
      columnHelper.accessor("constructora_name", {
        header: "Constructora",
        cell: (info) => (
          <span className="text-brand-off-white">{info.getValue()}</span>
        ),
      }),
      columnHelper.accessor("created_at", {
        header: "Acciones",
        id: "actions",
        cell: (info) => (
          <span className="text-brand-border text-xs">
            {new Date(info.getValue()).toLocaleDateString("es-CL")}
          </span>
        ),
      }),
    ],
    [isAdmin, handleStatusChange]
  );

  // ── Table instance ─────────────────────────────────────────────────────────

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    manualPagination: true,
    pageCount: totalPages,
  });

  // ── Render: loading skeleton ───────────────────────────────────────────────

  if (isLoading && data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center gap-4 py-24 text-brand-border">
        <Spinner size="lg" label="Cargando respuestas de crédito" />
        <p className="text-sm">Cargando registros…</p>
      </div>
    );
  }

  // ── Render: empty state ────────────────────────────────────────────────────

  const showEmpty = !isLoading && data.length === 0;

  return (
    <>
      {/* ── Export toolbar ─────────────────────────────────────────────── */}
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm text-brand-border">
          {total > 0 ? (
            <>
              <span className="text-brand-off-white font-medium">{total}</span>{" "}
              {total === 1 ? "registro" : "registros"}
            </>
          ) : null}
        </p>
        <Button
          variant="ghost"
          size="sm"
          loading={exporting}
          leftIcon={<DownloadIcon />}
          onClick={handleExport}
          disabled={exporting || !accessToken}
          aria-label="Exportar a CSV"
        >
          Exportar CSV
        </Button>
      </div>

      {/* ── Empty state ────────────────────────────────────────────────── */}
      {showEmpty ? (
        <div className="flex flex-col items-center justify-center gap-4 py-24 text-center rounded-lg border border-brand-border bg-brand-dark-bg">
          <WarningIcon />
          <p className="text-brand-off-white font-medium">
            No se encontraron registros que coincidan con los filtros
          </p>
          <p className="text-brand-border text-sm max-w-xs">
            Ajusta o limpia los filtros para ver resultados.
          </p>
        </div>
      ) : (
        /* ── Table ───────────────────────────────────────────────────── */
        <>
          <div className="relative">
            {/* Loading overlay while data refreshes */}
            {isLoading && (
              <div className="absolute inset-0 z-10 flex items-center justify-center bg-brand-bg-base/60 rounded-lg">
                <Spinner size="md" label="Actualizando" />
              </div>
            )}
            <Table
              table={table}
              caption="Tabla de respuestas de crédito"
            />
          </div>

          {/* ── Pagination footer ────────────────────────────────────── */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 mt-4">
            {/* Page-size selector */}
            <div className="flex items-center gap-2 text-sm text-brand-border">
              <label htmlFor="credit-page-size" className="text-xs">
                Por página:
              </label>
              <select
                id="credit-page-size"
                value={pageSize}
                onChange={(e) => {
                  setPageSize(Number(e.target.value) as 25 | 50 | 100);
                  setPage(1);
                }}
                className={[
                  "rounded-md px-2 py-1 text-xs",
                  "bg-[#1E293B] border border-brand-border text-brand-off-white",
                  "focus:outline-none focus:ring-2 focus:ring-brand-primary",
                ].join(" ")}
              >
                {PAGE_SIZE_OPTIONS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <Pagination
              currentPage={page}
              totalPages={totalPages}
              onPageChange={setPage}
            />
          </div>
        </>
      )}

    </>
  );
}
