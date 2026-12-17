"use client";

/**
 * AIAgentPanel — natural-language query interface for the AI analysis agent.
 *
 * Layout:
 *   - Two columns on lg+: left 40% (query input), right 60% (results)
 *   - Single column stacked on mobile
 *
 * Left column:
 *   - Dark Card with yellow border accent
 *   - Large dark textarea with yellow focus ring
 *   - "Consultar" primary yellow Button (Spinner when loading)
 *   - Quick-prompt chips in yellow-outline pill style
 *
 * Right column:
 *   - Idle placeholder with SVG icon
 *   - Streaming: animated yellow progress bar + status text + Spinner
 *   - Results: rankings table, anomaly cards, LLM answer
 *   - Error: red Card with retry + support buttons
 *
 * Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
 */

import React, { useCallback, useRef, useState } from "react";
import {
  createColumnHelper,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { useAuth } from "@/providers/AuthProvider";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { Table } from "@/components/ui/Table";

// ── Types ──────────────────────────────────────────────────────────────────

interface AnomalyEntry {
  constructora_id: string;
  name: string;
  approval_rate: number;
  z_score: number;
  is_anomalous: boolean;
}

interface RankingEntry {
  name: string;
  approval_rate: number;
  rejection_rate?: number;
  pending_volume?: number;
}

interface AnalysisResult {
  answer?: string;
  rankings?: RankingEntry[];
  anomalies?: AnomalyEntry[];
}

type PanelState = "idle" | "streaming" | "done" | "error";

// ── Suggested prompts ──────────────────────────────────────────────────────

const SUGGESTED_PROMPTS = [
  "Top 5 por aprobación",
  "Anomalías detectadas",
  "Resumen del mes",
  "Constructoras pendientes",
] as const;

// ── Rankings table helpers ─────────────────────────────────────────────────

interface RankingRow {
  rank: number;
  name: string;
  approval_rate: number;
  rejection_rate: number;
  pending_volume: number;
}

const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

const colHelper = createColumnHelper<RankingRow>();

const rankingColumns = [
  colHelper.accessor("rank", {
    header: "Rank",
    cell: (info) => {
      const r = info.getValue();
      return (
        <span className="font-semibold">
          {MEDAL[r] ?? <span className="text-brand-border">{r}</span>}
        </span>
      );
    },
  }),
  colHelper.accessor("name", {
    header: "Constructora",
    cell: (info) => (
      <span className="text-brand-off-white font-medium">{info.getValue()}</span>
    ),
  }),
  colHelper.accessor("approval_rate", {
    header: "Tasa Aprobación",
    cell: (info) => (
      <span className="text-brand-primary font-semibold">
        {info.getValue().toFixed(1)}%
      </span>
    ),
  }),
  colHelper.accessor("rejection_rate", {
    header: "Tasa Rechazo",
    cell: (info) => (
      <span className="text-brand-danger-medium">
        {info.getValue().toFixed(1)}%
      </span>
    ),
  }),
  colHelper.accessor("pending_volume", {
    header: "Pendientes",
    cell: (info) => (
      <span className="text-brand-pending">{info.getValue()}</span>
    ),
  }),
];

// ── Sub-components ─────────────────────────────────────────────────────────

function IdlePlaceholder() {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[320px] gap-4 py-12">
      {/* Sparkle / robot SVG icon */}
      <svg
        aria-hidden="true"
        className="w-20 h-20 text-brand-primary/40"
        fill="none"
        viewBox="0 0 64 64"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Robot head */}
        <rect x="12" y="18" width="40" height="28" rx="6" stroke="currentColor" strokeWidth="2.5" />
        {/* Eyes */}
        <circle cx="23" cy="30" r="3.5" fill="currentColor" />
        <circle cx="41" cy="30" r="3.5" fill="currentColor" />
        {/* Mouth */}
        <path d="M22 38h20" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
        {/* Antenna */}
        <line x1="32" y1="8" x2="32" y2="18" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
        <circle cx="32" cy="6" r="3" fill="currentColor" />
        {/* Ears */}
        <rect x="6" y="26" width="6" height="8" rx="2" stroke="currentColor" strokeWidth="2" />
        <rect x="52" y="26" width="6" height="8" rx="2" stroke="currentColor" strokeWidth="2" />
        {/* Sparkle top-right */}
        <path
          d="M54 10l1.2 2.4L58 13.6l-2.8 1.2L54 17.2l-1.2-2.4L50 13.6l2.8-1.2z"
          fill="currentColor"
          opacity="0.7"
        />
      </svg>
      <p className="text-brand-border text-sm text-center max-w-xs">
        Haz una consulta para ver los resultados
      </p>
    </div>
  );
}

function StreamingProgress({ status }: { status: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[320px] gap-6 py-12 px-4">
      <Spinner size="lg" label="Analizando" />
      {/* Animated progress bar — CSS animation over 60 s */}
      <div className="w-full max-w-sm">
        <div className="w-full h-2 rounded-full bg-brand-primary/20 overflow-hidden">
          <div
            className="h-full bg-brand-primary rounded-full"
            style={{ animation: "progress-fill 60s linear forwards" }}
          />
        </div>
        <style jsx>{`
          @keyframes progress-fill {
            from { width: 0%; }
            to   { width: 95%; }
          }
        `}</style>
      </div>
      <p className="text-amber-400 text-sm font-medium animate-pulse">
        {status || "Analizando datos…"}
      </p>
    </div>
  );
}

function RankingsTable({ rankings }: { rankings: RankingEntry[] }) {
  const rows: RankingRow[] = rankings.slice(0, 5).map((r, i) => ({
    rank: i + 1,
    name: r.name,
    approval_rate: r.approval_rate,
    rejection_rate: r.rejection_rate ?? 0,
    pending_volume: r.pending_volume ?? 0,
  }));

  const table = useReactTable({
    data: rows,
    columns: rankingColumns,
    getCoreRowModel: getCoreRowModel(),
  });

  return (
    <div>
      <h3 className="font-heading font-semibold text-brand-off-white text-sm uppercase tracking-widest mb-3">
        🏆 Ranking de Constructoras
      </h3>
      <Table table={table} caption="Ranking de constructoras por tasa de aprobación" />
    </div>
  );
}

function AnomalyCards({ anomalies }: { anomalies: AnomalyEntry[] }) {
  const flagged = anomalies.filter((a) => a.is_anomalous);
  if (flagged.length === 0) return null;

  return (
    <div>
      <h3 className="font-heading font-semibold text-brand-off-white text-sm uppercase tracking-widest mb-3">
        ⚠ Anomalías Detectadas
      </h3>
      <div className="flex flex-col gap-3">
        {flagged.map((a) => (
          <Card
            key={a.constructora_id}
            accent="danger"
            header={
              <div className="flex items-center gap-2">
                <span className="text-brand-danger text-lg" aria-hidden="true">⚠</span>
                <span className="font-heading font-semibold text-brand-danger text-sm">
                  {a.name}
                </span>
              </div>
            }
          >
            <div className="text-sm text-brand-off-white space-y-1">
              <p>
                <span className="text-brand-border">Tasa de aprobación:</span>{" "}
                <span className="font-semibold text-brand-primary">
                  {a.approval_rate.toFixed(1)}%
                </span>
              </p>
              <p>
                <span className="text-brand-border">Desviación (z-score):</span>{" "}
                <span className="font-semibold text-brand-danger-medium">
                  {a.z_score.toFixed(2)}σ
                </span>
              </p>
              <p className="text-brand-border text-xs pt-1">
                Esta constructora presenta una tasa de aprobación que se aleja
                significativamente del promedio del sistema (|z| {">"} 2σ), lo que puede
                indicar una anomalía operacional que requiere revisión.
              </p>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

function AnswerCard({ answer }: { answer: string }) {
  return (
    <Card
      accent="primary"
      header={
        <h3 className="font-heading font-semibold text-brand-off-white text-sm uppercase tracking-widest">
          💬 Respuesta del Agente
        </h3>
      }
    >
      <p className="text-brand-off-white text-sm leading-relaxed whitespace-pre-wrap">
        {answer}
      </p>
    </Card>
  );
}

function ErrorCard({
  message,
  onRetry,
}: {
  message: string;
  onRetry: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[320px] py-12 px-4">
      <Card
        accent="danger"
        className="w-full max-w-md"
        header={
          <div className="flex items-center gap-2">
            <span className="text-brand-danger text-xl" aria-hidden="true">⚠</span>
            <span className="font-heading font-semibold text-brand-danger text-sm uppercase tracking-widest">
              Error en el análisis
            </span>
          </div>
        }
      >
        <p className="text-brand-off-white text-sm mb-5">{message}</p>
        <div className="flex flex-wrap gap-3">
          <Button variant="primary" onClick={onRetry} size="sm">
            Reintentar
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => window.open("mailto:soporte@das.cl")}
          >
            Contactar soporte
          </Button>
        </div>
      </Card>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────────────────

export function AIAgentPanel() {
  const { accessToken } = useAuth();
  const [query, setQuery] = useState("");
  const [panelState, setPanelState] = useState<PanelState>("idle");
  const [streamStatus, setStreamStatus] = useState("");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [errorMsg, setErrorMsg] = useState("");
  const eventSourceRef = useRef<EventSource | null>(null);

  // Close any open SSE connection.
  const closeSSE = useCallback(() => {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;
  }, []);

  const runQuery = useCallback(async () => {
    if (!query.trim()) return;

    closeSSE();
    setPanelState("streaming");
    setStreamStatus("Enviando consulta…");
    setResult(null);
    setErrorMsg("");

    try {
      const submitRes = await fetch("/api/v1/ai/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        },
        body: JSON.stringify({ query }),
      });

      if (!submitRes.ok) {
        const errData = await submitRes.json().catch(() => ({}));
        throw new Error(errData.detail ?? "Error al enviar la consulta");
      }

      const { task_id } = (await submitRes.json()) as { task_id: string };

      const sse = new EventSource(`/api/v1/ai/analyze/${task_id}/status`);
      eventSourceRef.current = sse;

      sse.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data as string) as {
            state: string;
            message?: string;
            error?: string;
            result?: AnalysisResult;
          };

          setStreamStatus(data.message ?? data.state);

          if (data.state === "SUCCESS") {
            setResult(data.result ?? {});
            setPanelState("done");
            closeSSE();
          } else if (data.state === "FAILED") {
            setErrorMsg(data.error ?? "El análisis falló");
            setPanelState("error");
            closeSSE();
          }
        } catch {
          // Ignore malformed SSE frames.
        }
      };

      sse.onerror = () => {
        setErrorMsg("Se perdió la conexión con el servidor. Por favor, intenta de nuevo.");
        setPanelState("error");
        closeSSE();
      };
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error desconocido");
      setPanelState("error");
    }
  }, [query, accessToken, closeSSE]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runQuery();
  };

  const handleChip = (prompt: string) => {
    setQuery(prompt);
  };

  const handleRetry = () => {
    runQuery();
  };

  const isLoading = panelState === "streaming";

  return (
    <div className="flex flex-col lg:flex-row gap-6 h-full min-h-[600px]">
      {/* ── Left column — Query input (40%) ─────────────────────────── */}
      <div className="w-full lg:w-2/5 flex-shrink-0">
        <Card
          accent="primary"
          header={
            <h2 className="font-heading font-semibold text-brand-off-white text-base">
              Consulta al Agente
            </h2>
          }
          className="h-full"
        >
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {/* Textarea */}
            <div>
              <label htmlFor="ai-query" className="sr-only">
                Consulta en lenguaje natural
              </label>
              <textarea
                id="ai-query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={isLoading}
                rows={4}
                placeholder="Escribe tu consulta en lenguaje natural... Ej: ¿Cuáles son las constructoras con mayor tasa de aprobación?"
                className={[
                  "w-full rounded-md px-4 py-3 text-sm resize-none",
                  "bg-brand-dark-bg text-brand-off-white placeholder-brand-border",
                  "border border-brand-border",
                  "focus:outline-none focus:border-brand-primary focus:ring-2 focus:ring-brand-primary/40",
                  "disabled:opacity-50 disabled:cursor-not-allowed",
                  "transition-colors",
                ].join(" ")}
              />
            </div>

            {/* Submit button */}
            <Button
              type="submit"
              variant="primary"
              className="w-full"
              loading={isLoading}
              disabled={isLoading || !query.trim()}
            >
              Consultar
            </Button>

            {/* Quick-prompt chips */}
            <div>
              <p className="text-xs text-brand-border mb-2 uppercase tracking-widest">
                Consultas sugeridas
              </p>
              <div className="flex flex-wrap gap-2">
                {SUGGESTED_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => handleChip(prompt)}
                    disabled={isLoading}
                    className={[
                      "border border-brand-primary text-brand-primary",
                      "rounded-full text-sm px-3 py-1",
                      "hover:bg-brand-primary hover:text-brand-bg-base",
                      "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary",
                      "disabled:opacity-40 disabled:cursor-not-allowed",
                      "transition-colors",
                    ].join(" ")}
                    aria-label={`Usar sugerencia: ${prompt}`}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          </form>
        </Card>
      </div>

      {/* ── Right column — Results (60%) ─────────────────────────────── */}
      <div className="w-full lg:w-3/5 flex flex-col">
        <div className="bg-brand-surface rounded-lg border border-brand-border flex-1 overflow-y-auto">
          {panelState === "idle" && <IdlePlaceholder />}

          {panelState === "streaming" && (
            <StreamingProgress status={streamStatus} />
          )}

          {panelState === "error" && (
            <ErrorCard message={errorMsg} onRetry={handleRetry} />
          )}

          {panelState === "done" && result && (
            <div className="p-5 flex flex-col gap-6">
              {/* Rankings */}
              {result.rankings && result.rankings.length > 0 && (
                <RankingsTable rankings={result.rankings} />
              )}

              {/* Anomaly cards */}
              {result.anomalies && result.anomalies.some((a) => a.is_anomalous) && (
                <AnomalyCards anomalies={result.anomalies} />
              )}

              {/* Natural language answer */}
              {result.answer && <AnswerCard answer={result.answer} />}

              {/* Empty result fallback */}
              {!result.answer &&
                (!result.rankings || result.rankings.length === 0) &&
                (!result.anomalies || !result.anomalies.some((a) => a.is_anomalous)) && (
                  <p className="text-brand-border text-sm text-center py-8">
                    El agente no devolvió resultados para esta consulta.
                  </p>
                )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
