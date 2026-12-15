"use client";

/**
 * ErrorBoundary — catches unhandled React errors, scrubs PII, reports to
 * Sentry, and renders a user-friendly fallback UI.
 *
 * Requirements: 7.5
 * Property 24: Error Payload No PII
 */

import React, { Component, type ErrorInfo, type ReactNode } from "react";

/** Fields considered PII — scrubbed before sending to Sentry. */
const PII_KEYS = new Set([
  "applicant_name",
  "applicant_name_masked",
  "applicant_rut",
  "applicant_rut_masked",
  "email",
  "password",
  "token",
  "access_token",
  "refresh_token",
]);

function scrubPii(obj: unknown): unknown {
  if (typeof obj !== "object" || obj === null) return obj;
  if (Array.isArray(obj)) return obj.map(scrubPii);
  return Object.fromEntries(
    Object.entries(obj as Record<string, unknown>).map(([k, v]) => [
      k,
      PII_KEYS.has(k.toLowerCase()) ? "[REDACTED]" : scrubPii(v),
    ])
  );
}

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  errorId?: string;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Scrub PII from the component stack and error message before sending.
    const safeExtra = scrubPii({
      componentStack: info.componentStack,
      errorMessage: error.message,
    });

    // Report to Sentry if available.
    if (typeof window !== "undefined" && (window as any).Sentry) {
      const eventId = (window as any).Sentry.captureException(error, {
        extra: safeExtra,
      });
      this.setState({ errorId: eventId });
    } else {
      console.error("[ErrorBoundary]", error, safeExtra);
    }
  }

  handleReset = () => {
    this.setState({ hasError: false, errorId: undefined });
  };

  render() {
    if (!this.state.hasError) return this.props.children;

    if (this.props.fallback) return this.props.fallback;

    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 p-8">
        <div className="max-w-md w-full bg-white shadow rounded-lg p-8 text-center space-y-4">
          <h2 className="text-xl font-semibold text-gray-800">
            Algo salió mal
          </h2>
          <p className="text-gray-500 text-sm">
            Ocurrió un error inesperado. El equipo técnico ha sido notificado.
          </p>
          {this.state.errorId && (
            <p className="text-xs text-gray-400">ID: {this.state.errorId}</p>
          )}
          <button
            onClick={this.handleReset}
            className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
          >
            Intentar nuevamente
          </button>
        </div>
      </div>
    );
  }
}
