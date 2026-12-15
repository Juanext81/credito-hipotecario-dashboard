"use client";

import { SummaryPanel } from "@/components/SummaryPanel";
import { ConstructoraTable } from "@/components/ConstructoraTable";
import { CreditAnswerTable } from "@/components/CreditAnswerTable";
import { AIAgentPanel } from "@/components/AIAgentPanel";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-gray-50">
      <div className="max-w-screen-2xl mx-auto px-4 py-8 space-y-8">
        <h1 className="text-2xl font-bold text-gray-900">
          Dashboard — Crédito Hipotecario
        </h1>
        <SummaryPanel
          approved={0}
          rejected={0}
          pending={0}
          conditional={0}
          totalConstructoras={0}
          lastUpdated={new Date().toLocaleString("es-CL")}
        />
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
          <div className="xl:col-span-2 space-y-8">
            <ConstructoraTable search="" />
            <CreditAnswerTable filters={{}} />
          </div>
          <div>
            <AIAgentPanel />
          </div>
        </div>
      </div>
    </main>
  );
}
