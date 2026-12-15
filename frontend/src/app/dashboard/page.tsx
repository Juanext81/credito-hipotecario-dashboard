"use client";

/**
 * Dashboard home page — "Resumen del Sistema".
 *
 * Shows:
 *  - SummaryPanel with mock data (replaced by real API data once wired)
 *  - Placeholder sections for Constructoras and Credit Answers quick-view tables
 *
 * Uses DashboardLayout (via layout.tsx) which composes Sidebar + Header.
 * PageWrapper adds breadcrumbs, page title, and consistent padding.
 *
 * Requirements: 7.3
 */

import React from "react";
import { PageWrapper } from "@/components/layout/PageWrapper";
import { SummaryPanel } from "@/components/SummaryPanel";
import { Card } from "@/components/ui/Card";

// ── Mock data ─────────────────────────────────────────────────────────────────
// Replace with real API calls (SWR / React Query) once the BFF layer is ready.

const MOCK_SUMMARY = {
  approved: 142,
  rejected: 38,
  pending: 61,
  conditional: 25,
  totalConstructoras: 24,
  lastUpdated: new Date().toLocaleString("es-CL"),
  trend: {
    approved:    [18, 22, 19, 25, 20, 23, 15],
    rejected:    [4,  6,  5,  7,  4,  8,  4],
    pending:     [9,  11, 8,  10, 7,  9,  7],
    conditional: [3,  4,  3,  4,  2,  5,  4],
  },
};

// ── Component ─────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  return (
    <PageWrapper
      title="Resumen del Sistema"
      breadcrumbs={[{ label: "Dashboard" }]}
    >
      {/* ── Summary stats ─────────────────────────────────────────────── */}
      <SummaryPanel {...MOCK_SUMMARY} />

      {/* ── Quick-view placeholders ───────────────────────────────────── */}
      <div className="mt-8 grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Constructoras quick-view */}
        <Card
          accent="primary"
          header={
            <h2 className="font-heading font-semibold text-brand-off-white text-sm uppercase tracking-widest">
              Constructoras Recientes
            </h2>
          }
        >
          <p className="text-sm text-brand-border py-6 text-center">
            Vista rápida de constructoras — próximamente disponible.
          </p>
        </Card>

        {/* Credit Answers quick-view */}
        <Card
          accent="danger"
          header={
            <h2 className="font-heading font-semibold text-brand-off-white text-sm uppercase tracking-widest">
              Solicitudes Recientes
            </h2>
          }
        >
          <p className="text-sm text-brand-border py-6 text-center">
            Vista rápida de solicitudes de crédito — próximamente disponible.
          </p>
        </Card>
      </div>
    </PageWrapper>
  );
}
