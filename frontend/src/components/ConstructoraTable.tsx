"use client";

/**
 * ConstructoraTable — paginated, searchable constructora table.
 *
 * Uses @tanstack/react-table for column management + the design-system
 * Table, Badge, Button, Pagination, Modal, and Spinner base components.
 *
 * Deactivation action is visible only when userRole === "admin".
 * Clicking "Desactivar" opens a danger-accented confirmation Modal before
 * the DELETE request is sent.
 *
 * Requirements: 2.1, 2.2, 2.3
 */

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  createColumnHelper,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { useAuth } from "@/providers/AuthProvider";
import { useLoadingIndicator } from "@/hooks/useLoadingIndicator";
import { useToast } from "@/hooks/useToast";

import { Table } from "@/components/ui/Table";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";
import { Spinner } from "@/components/ui/Spinner";

// ── Types ────────────────────────────────────────────────────────────────────

export interface Constructora {
  id: string;
  name: string;
  rut: string;
  status: "active" | "inactive";
  last_activity_at: string | null;
  created_at: string;
  updated_at: string;
}

interface ListResponse {
  items: Constructora[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

interface ConstructoraTableProps {
  /** External search term — controlled by the page component. */
  search: string;
  /** Called after a successful deactivation so the page can react. */
  onMutated?: () => void;
  /** If provided the table will refetch when this value changes. */
  refreshKey?: number;
}

// ── Warning icon ──────────────────────────────────────────────────────────────

function WarningIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-6 h-6 text-brand-danger shrink-0"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M9.401 3.003c1.155-2 4.043-2 5.197 0l7.355 12.748c1.154 2-.29 4.5-2.599 4.5H4.645c-2.309 0-3.752-2.5-2.598-4.5L9.4 3.003zM12 8.25a.75.75 0 01.75.75v3.75a.75.75 0 01-1.5 0V9a.75.75 0 01.75-.75zm0 8.25a.75.75 0 100-1.5.75.75 0 000 1.5z"
        clipRule="evenodd"
      />
    </svg>
  );
}

// ── Column helper ─────────────────────────────────────────────────────────────

const columnHelper = createColumnHelper<Constructora>();

// ── Component ─────────────────────────────────────────────────────────────────

export function ConstructoraTable({
  search,
  onMutated,
  refreshKey,
}: ConstructoraTableProps) {
  const { accessToken, user } = useAuth();
  const { isLoading, withLoading } = useLoadingIndicator();
  const { toast } = useToast();

  const [data, setData] = useState<Constructora[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);

  // Deactivation modal state
  const [pendingDeactivate, setPendingDeactivate] = useState<Constructora | null>(null);
  const [isDeactivating, setIsDeactivating] = useState(false);

  // ── Fetch ──────────────────────────────────────────────────────────────────

  const fetchData = useCallback(async () => {
    if (!accessToken) return;
    const params = new URLSearchParams({
      page: String(page),
      page_size: "25",
      ...(search.trim() ? { search: search.trim() } : {}),
    });
    const res = await fetch(`/api/v1/constructoras?${params}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!res.ok) return;
    const json: ListResponse = await res.json();
    setData(json.items);
    setTotal(json.total);
    setPages(json.pages);
  }, [accessToken, page, search]);

  // Reset to page 1 when search changes
  useEffect(() => {
    setPage(1);
  }, [search]);

  useEffect(() => {
    withLoading(fetchData);
  }, [fetchData, refreshKey]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Deactivation ───────────────────────────────────────────────────────────

  const confirmDeactivate = async () => {
    if (!pendingDeactivate || !accessToken) return;
    setIsDeactivating(true);
    try {
      const res = await fetch(`/api/v1/constructoras/${pendingDeactivate.id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (res.ok) {
        setPendingDeactivate(null);
        await withLoading(fetchData);
        onMutated?.();
        toast.success("Constructora desactivada exitosamente");
      } else {
        toast.error("Error al desactivar la constructora");
      }
    } finally {
      setIsDeactivating(false);
    }
  };

  // ── Columns ────────────────────────────────────────────────────────────────

  const isAdmin = user?.role === "admin";

  const columns = useMemo(
    () => [
      columnHelper.accessor("name", {
        header: "Nombre",
        cell: (info) => (
          <span className="font-medium text-brand-off-white">{info.getValue()}</span>
        ),
      }),
      columnHelper.accessor("rut", {
        header: "RUT",
        cell: (info) => (
          <span className="font-mono text-brand-off-white">{info.getValue()}</span>
        ),
      }),
      columnHelper.accessor("status", {
        header: "Estado",
        cell: (info) => {
          const v = info.getValue();
          return v === "active" ? (
            <Badge status="approved" label="ACTIVO" />
          ) : (
            /* Inactive uses a neutral pill — no built-in status maps to gray,
               so we render a custom inline span matching the design spec. */
            <span className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide bg-brand-border text-brand-off-white">
              INACTIVO
            </span>
          );
        },
      }),
      columnHelper.accessor("last_activity_at", {
        header: "Última Actividad",
        cell: (info) => {
          const v = info.getValue();
          return (
            <span className="text-brand-off-white">
              {v ? new Date(v).toLocaleDateString("es-CL") : "—"}
            </span>
          );
        },
      }),
      ...(isAdmin
        ? [
            columnHelper.display({
              id: "actions",
              header: "Acciones",
              cell: (info) =>
                info.row.original.status === "active" ? (
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => setPendingDeactivate(info.row.original)}
                  >
                    Desactivar
                  </Button>
                ) : (
                  <span className="text-xs text-brand-border italic">Inactiva</span>
                ),
            }),
          ]
        : []),
    ],
    [isAdmin]
  );

  // ── Table instance ─────────────────────────────────────────────────────────

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    manualPagination: true,
    pageCount: pages,
  });

  // ── Render ─────────────────────────────────────────────────────────────────

  return (
    <>
      {/* ── Loading overlay ───────────────────────────────────────────── */}
      {isLoading ? (
        <div className="flex items-center justify-center py-16">
          <Spinner size="lg" label="Cargando constructoras" />
        </div>
      ) : (
        <>
          <Table
            table={table}
            caption="Listado de constructoras"
          />

          {/* ── Footer row ──────────────────────────────────────────── */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 mt-4">
            <p className="text-xs text-brand-border">
              {total === 0
                ? "Sin registros"
                : `${total} ${total === 1 ? "constructora" : "constructoras"} en total`}
            </p>
            {pages > 1 && (
              <Pagination
                currentPage={page}
                totalPages={pages}
                onPageChange={setPage}
              />
            )}
          </div>
        </>
      )}

      {/* ── Deactivation confirmation Modal ───────────────────────────── */}
      <Modal
        isOpen={Boolean(pendingDeactivate)}
        onClose={() => !isDeactivating && setPendingDeactivate(null)}
        accent="danger"
        title="Confirmar desactivación"
        footer={
          <>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setPendingDeactivate(null)}
              disabled={isDeactivating}
            >
              Cancelar
            </Button>
            <Button
              variant="primary"
              size="sm"
              loading={isDeactivating}
              onClick={confirmDeactivate}
            >
              Confirmar
            </Button>
          </>
        }
      >
        <div className="flex items-start gap-3">
          <WarningIcon />
          <p className="text-sm text-brand-off-white leading-relaxed">
            ¿Desactivar{" "}
            <span className="font-semibold text-brand-primary">
              {pendingDeactivate?.name}
            </span>
            ? Esta acción es irreversible y congelará todos los registros de crédito
            asociados a esta constructora.
          </p>
        </div>
      </Modal>
    </>
  );
}
