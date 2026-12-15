"use client";

/**
 * AI Agent page — full-width AI analysis panel.
 *
 * Uses DashboardLayout (via layout.tsx) which composes Sidebar + Header.
 * PageWrapper adds breadcrumbs, page title, and consistent padding.
 *
 * Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
 */

import React from "react";
import { PageWrapper } from "@/components/layout/PageWrapper";
import { AIAgentPanel } from "@/components/AIAgentPanel";

export default function AIAgentPage() {
  return (
    <PageWrapper
      title="Agente IA"
      breadcrumbs={[
        { label: "Dashboard", href: "/dashboard" },
        { label: "Agente IA" },
      ]}
    >
      <AIAgentPanel />
    </PageWrapper>
  );
}
