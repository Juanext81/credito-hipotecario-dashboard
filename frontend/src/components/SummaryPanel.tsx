"use client";

/**
 * SummaryPanel — displays aggregate dashboard statistics.
 *
 * Four stat cards (one per credit-answer status) built with the Card design
 * system component. Each card shows: status label, count, percentage of total,
 * and a 7-bar SVG sparkline trend. A "Total Constructoras Activas" headline
 * sits above the grid. Last-updated timestamp appears bottom-right in muted gray.
 *
 * Props accept pre-fetched data so the component is easy to test and compose.
 * The parent (dashboard page) is responsible for data fetching / polling.
 *
 * Requirements: 7.3
 * Property 22: Summary Panel Accuracy
 */

import React from "react";
import { Card } from "@/components/ui/Card";

// ── Types ────────────────────────────────────────────────────────────────────

export interface SummaryPanelProps {
  approved: number;
  rejected: number;
  pending: number;
  conditional: number;
  totalConstructoras: number;
  lastUpdated: string;
  /** Optional 7-day trend data per status (last index = most recent day). */
  trend?: {
    approved: number[];
    rejected: number[];
    pending: number[];
    conditional: number[];
  };
}

// ── Sparkline ────────────────────────────────────────────────────────────────

interface SparklineProps {
  data: number[];
  barColor: string;
}

function Sparkline({ data, barColor }: SparklineProps) {
  const WIDTH = 112; // px — fits comfortably inside a card
  const HEIGHT = 32;
  const BAR_COUNT = 7;
  const values = data.slice(-BAR_COUNT);
  const max = Math.max(...values, 1); // avoid divide-by-zero
  const barWidth = Math.floor(WIDTH / BAR_COUNT) - 2; // 2 px gap

  return (
    <svg
      width={WIDTH}
      height={HEIGHT}
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      aria-hidden="true"
      className="mt-3"
    >
      {values.map((v, i) => {
        const barHeight = Math.max(2, Math.round((v / max) * HEIGHT));
        const x = i * (barWidth + 2);
        const y = HEIGHT - barHeight;
        return (
          <rect
            key={i}
            x={x}
            y={y}
            width={barWidth}
            height={barHeight}
            rx={2}
            fill={barColor}
            opacity={0.85}
          />
        );
      })}
    </svg>
  );
}

// ── Stat card config ─────────────────────────────────────────────────────────

interface StatCardConfig {
  key: "approved" | "rejected" | "pending" | "conditional";
  label: string;
  /** Tailwind text-color class for the count value. */
  countClass: string;
  /** HEX color used for the sparkline bars and the top-border. */
  accentHex: string;
  /** Inline style for top-border (Card only supports 'primary'/'danger' variants). */
  topBorderStyle: React.CSSProperties;
}

const STAT_CARDS: StatCardConfig[] = [
  {
    key: "approved",
    label: "Aprobadas",
    countClass: "text-brand-primary",
    accentHex: "#F5C500",
    topBorderStyle: { borderTop: "4px solid #F5C500" },
  },
  {
    key: "rejected",
    label: "Rechazadas",
    countClass: "text-brand-danger",
    accentHex: "#C0392B",
    topBorderStyle: { borderTop: "4px solid #C0392B" },
  },
  {
    key: "pending",
    label: "Pendientes",
    countClass: "text-[#E67E22]",
    accentHex: "#E67E22",
    topBorderStyle: { borderTop: "4px solid #E67E22" },
  },
  {
    key: "conditional",
    label: "Condicionales",
    countClass: "text-[#FFF3B0]",
    accentHex: "#FFF3B0",
    topBorderStyle: { borderTop: "4px solid #FFF3B0" },
  },
];

const DEFAULT_TREND = [0, 0, 0, 0, 0, 0, 0];

// ── Component ────────────────────────────────────────────────────────────────

export function SummaryPanel({
  approved,
  rejected,
  pending,
  conditional,
  totalConstructoras,
  lastUpdated,
  trend,
}: SummaryPanelProps) {
  const counts: Record<string, number> = { approved, rejected, pending, conditional };
  const total = approved + rejected + pending + conditional;

  const pct = (n: number) =>
    total === 0 ? "0%" : `${Math.round((n / total) * 100)}%`;

  const trendData: Record<string, number[]> = {
    approved: trend?.approved ?? DEFAULT_TREND,
    rejected: trend?.rejected ?? DEFAULT_TREND,
    pending: trend?.pending ?? DEFAULT_TREND,
    conditional: trend?.conditional ?? DEFAULT_TREND,
  };

  return (
    <section aria-label="Resumen del sistema">
      {/* ── Top headline ───────────────────────────────────────────────── */}
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-3">
          <span className="text-sm text-brand-border uppercase tracking-widest font-medium">
            Constructoras activas
          </span>
          <span className="text-3xl font-heading font-bold text-brand-primary">
            {totalConstructoras.toLocaleString("es-CL")}
          </span>
        </div>
      </div>

      {/* ── Stat cards grid ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {STAT_CARDS.map(({ key, label, countClass, accentHex, topBorderStyle }) => {
          const count = counts[key] ?? 0;

          return (
            /*
             * Card accepts accent="primary" | "danger" | "none".
             * For pending (#E67E22) and conditional (#FFF3B0) we pass accent="none"
             * and apply the border via inline style directly on the wrapper.
             */
            <div key={key} style={topBorderStyle} className="rounded-lg overflow-hidden">
              <Card accent="none" className="rounded-tl-none rounded-tr-none">
                <p className="text-xs text-brand-border uppercase tracking-widest font-medium">
                  {label}
                </p>

                <p className={`text-4xl font-heading font-bold mt-2 ${countClass}`}>
                  {count.toLocaleString("es-CL")}
                </p>

                <p className="text-sm text-brand-border mt-1">
                  {pct(count)}{" "}
                  <span className="text-xs text-brand-border/70">del total</span>
                </p>

                <Sparkline
                  data={trendData[key]}
                  barColor={accentHex}
                />
              </Card>
            </div>
          );
        })}
      </div>

      {/* ── Last updated ───────────────────────────────────────────────── */}
      <p className="text-xs mt-4 text-right" style={{ color: "#4A4A4A" }}>
        Actualizado: {lastUpdated}
      </p>
    </section>
  );
}
