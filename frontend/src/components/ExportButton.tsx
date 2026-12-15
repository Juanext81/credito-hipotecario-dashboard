"use client";

/**
 * ExportButton — triggers a CSV download based on current filter state.
 *
 * Requirements: 3.4
 * Property 12 (front-end): CSV Export Column Consistency
 */

import React, { useState } from "react";

interface Filters {
  statusFilter?: string;
  dateFrom?: string;
  dateTo?: string;
  constructoraId?: string;
}

interface Props {
  filters: Filters;
  accessToken: string;
}

export function ExportButton({ filters, accessToken }: Props) {
  const [exporting, setExporting] = useState(false);

  const handleExport = async () => {
    setExporting(true);
    try {
      const params = new URLSearchParams();
      if (filters.statusFilter) params.set("status", filters.statusFilter);
      if (filters.dateFrom) params.set("date_from", new Date(filters.dateFrom).toISOString());
      if (filters.dateTo) params.set("date_to", new Date(filters.dateTo).toISOString());
      if (filters.constructoraId) params.set("constructora_id", filters.constructoraId);

      const res = await fetch(`/api/v1/credit-answers/export?${params}`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      });

      if (!res.ok) {
        alert("Error al exportar. Por favor intente nuevamente.");
        return;
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `credit_answers_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  };

  return (
    <button
      onClick={handleExport}
      disabled={exporting || !accessToken}
      className="px-3 py-1 bg-blue-600 text-white text-sm rounded hover:bg-blue-700 disabled:opacity-40"
    >
      {exporting ? "Exportando…" : "Exportar CSV"}
    </button>
  );
}
