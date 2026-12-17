"use client";

/**
 * Login page — full design-system styling.
 *
 * Layout:  full-screen centered flex column on #0F172A background.
 * Card:    Card component with yellow top-border accent, max-w-sm.
 * Brand:   "CH" monogram (Space Grotesk, yellow, large) + subtitle.
 * Form:    email + password via Input component; submit via Button (primary,
 *          full-width) with loading spinner while in-flight.
 * Errors:  red banner for auth failures (HTTP 401); amber banner for
 *          account lockout (HTTP 403).
 * Wired:   AuthProvider.signIn() → redirect to /dashboard on success.
 *
 * Requirements: 1.1, 1.3
 */

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card } from "@/components/ui/Card";

// The backend returns HTTP 403 for locked accounts. The AuthProvider re-throws
// the `detail` string from the JSON body. We detect lockout by matching that
// string; a plain 401 (wrong credentials) falls through to the generic banner.
const LOCKOUT_PHRASE = "temporarily locked";

export default function LoginPage() {
  const { signIn } = useAuth();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  // null  = no banner
  // "lockout" = account locked (amber banner)
  // string = generic error message (red banner)
  const [banner, setBanner] = useState<"lockout" | string | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setBanner(null);
    setLoading(true);

    try {
      await signIn(email, password);
      router.push("/dashboard");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Error al iniciar sesión";
      if (message.toLowerCase().includes(LOCKOUT_PHRASE)) {
        setBanner("lockout");
      } else {
        setBanner(message);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-brand-bg-base px-4 py-8">
      <div className="w-full max-w-sm">
        {/* ── Brand block ─────────────────────────────────── */}
        <div className="flex flex-col items-center mb-8 select-none">
          {/* Monogram */}
          <span
            className="font-heading text-7xl font-extrabold text-brand-primary leading-none tracking-tight"
            aria-hidden="true"
          >
            CH
          </span>
          {/* Subtitle */}
          <p className="mt-2 text-sm font-medium text-brand-off-white/70 tracking-widest uppercase">
            Crédito Hipotecario Dashboard
          </p>
        </div>

        {/* ── Card ────────────────────────────────────────── */}
        <Card accent="primary" className="w-full">
          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-5">
            {/* ── Lockout banner (amber) ───────────────────── */}
            {banner === "lockout" && (
              <div
                role="alert"
                className="rounded-md bg-brand-pending/20 border border-brand-pending px-4 py-3 text-sm text-brand-off-white"
              >
                <span className="font-semibold text-brand-pending">Cuenta bloqueada. </span>
                Su cuenta ha sido bloqueada temporalmente por múltiples intentos fallidos.
                Por favor intente de nuevo en{" "}
                <span className="font-semibold">30 minutos</span>.
              </div>
            )}

            {/* ── Generic error banner (red) ──────────────── */}
            {banner !== null && banner !== "lockout" && (
              <div
                role="alert"
                className="rounded-md bg-brand-danger px-4 py-3 text-sm text-white"
              >
                <span className="font-semibold">Error: </span>
                {banner}
              </div>
            )}

            {/* ── Fields ──────────────────────────────────── */}
            <Input
              label="Correo electrónico"
              id="login-email"
              type="email"
              name="email"
              autoComplete="email"
              inputMode="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              disabled={loading}
              placeholder="nombre@banco.com"
            />

            <Input
              label="Contraseña"
              id="login-password"
              type="password"
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              disabled={loading}
              placeholder="••••••••"
            />

            {/* ── Submit ──────────────────────────────────── */}
            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={loading}
              disabled={loading}
              className="w-full mt-1"
              aria-label={loading ? "Iniciando sesión, espere" : "Iniciar Sesión"}
            >
              {loading ? "Iniciando sesión…" : "Iniciar Sesión"}
            </Button>
          </form>
        </Card>

        {/* ── Footer note ─────────────────────────────────── */}
        <p className="mt-6 text-center text-xs text-brand-off-white/40">
          © {new Date().getFullYear()} Sistema de Crédito Hipotecario. Uso interno.
        </p>
      </div>
    </main>
  );
}
