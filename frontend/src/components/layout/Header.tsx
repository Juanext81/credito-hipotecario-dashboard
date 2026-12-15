"use client";

/**
 * Header — top application bar.
 *
 * - Dark background (#1A1A1A / brand-dark-bg)
 * - Border-bottom in #2C2C2C / brand-surface
 * - Left: app logo text "CH Dashboard" in Space Grotesk, yellow
 * - Right: user avatar (yellow bg, initials), role Badge, sign-out ghost Button
 * - Shows idle countdown in amber when idleSecondsRemaining < 180 (3 min)
 *
 * Requirements: 7.1
 */

import React from "react";
import { useAuth } from "@/providers/AuthProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

// ── Inline SVG icon ──────────────────────────────────────────────────────────

function IconLogOut({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  );
}

// ── Helpers ──────────────────────────────────────────────────────────────────

/** Format seconds as "mm:ss". */
function formatCountdown(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

/** Derive two uppercase initials from a user identifier (email or UUID). */
function getInitials(identifier: string): string {
  if (identifier.includes("@")) {
    // Email: first letter of local part.
    return identifier.slice(0, 2).toUpperCase();
  }
  // UUID or other: first two characters.
  return identifier.slice(0, 2).toUpperCase();
}

// ── Props ────────────────────────────────────────────────────────────────────

interface HeaderProps {
  /**
   * Seconds of idle time remaining in the current session.
   * When this drops below 180 (3 minutes), an amber countdown warning is shown.
   * Pass `null` or omit to hide the countdown.
   */
  idleSecondsRemaining?: number | null;
}

// ── Component ────────────────────────────────────────────────────────────────

export function Header({ idleSecondsRemaining = null }: HeaderProps) {
  const { user, signOut } = useAuth();

  const showCountdown =
    idleSecondsRemaining !== null && idleSecondsRemaining < 180;

  const roleBadgeStatus =
    user?.role === "admin" ? ("rejected" as const) : ("approved" as const);
  const roleLabel = user?.role === "admin" ? "Admin" : "Usuario";
  const initials = user ? getInitials(user.sub) : "??";

  const handleSignOut = () => {
    void signOut();
  };

  return (
    <header className="h-16 flex items-center justify-between px-6 bg-brand-dark-bg border-b border-brand-surface shrink-0">
      {/* ── Left: logo ───────────────────────────────────────────────────── */}
      <div className="flex items-center gap-3">
        {/*
         * On mobile the sidebar hamburger sits at top-left (position: fixed),
         * so we add left padding to avoid overlap.
         */}
        <span className="font-heading font-bold text-xl text-brand-primary tracking-tight pl-10 lg:pl-0">
          CH Dashboard
        </span>
      </div>

      {/* ── Right: idle countdown + user info + sign-out ─────────────────── */}
      <div className="flex items-center gap-4">
        {/* Idle countdown warning */}
        {showCountdown && (
          <span
            role="status"
            aria-live="polite"
            aria-label={`Sesión expira en ${formatCountdown(idleSecondsRemaining!)}`}
            className="text-sm font-medium text-amber-400"
          >
            Sesión expira en{" "}
            <span className="font-mono font-bold">
              {formatCountdown(idleSecondsRemaining!)}
            </span>
          </span>
        )}

        {/* User avatar */}
        {user && (
          <div
            className="w-8 h-8 rounded-full bg-brand-primary flex items-center justify-center shrink-0"
            aria-label={`Usuario: ${user.sub}`}
          >
            <span className="text-xs font-bold text-brand-black">{initials}</span>
          </div>
        )}

        {/* Role badge */}
        {user && (
          <Badge status={roleBadgeStatus} label={roleLabel} />
        )}

        {/* Sign-out */}
        <Button
          variant="ghost"
          size="sm"
          leftIcon={<IconLogOut className="w-4 h-4" />}
          onClick={handleSignOut}
          aria-label="Cerrar sesión"
        >
          Salir
        </Button>
      </div>
    </header>
  );
}
