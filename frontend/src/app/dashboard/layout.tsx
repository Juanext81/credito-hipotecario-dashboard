"use client";

/**
 * Dashboard layout — composes Sidebar + Header + PageWrapper.
 *
 * Grid behaviour:
 *   - Desktop (lg+, ≥1024 px): sidebar is 240 px fixed left; content fills remainder.
 *   - Mobile (<lg): sidebar is hidden; a hamburger button (rendered by Sidebar itself)
 *     slides it in as an overlay drawer.
 *
 * The layout also tracks remaining idle time and passes it to Header so an amber
 * countdown can be shown when < 3 minutes of session remain.
 *
 * Responsive breakpoints: 1024 px (lg), 1440 px (xl), 2560 px (2xl).
 *
 * Requirements: 7.1
 */

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";
import { Header } from "@/components/layout/Header";
import { useAuth } from "@/providers/AuthProvider";
import { ToastProvider } from "@/hooks/useToast";
import { ToastContainer } from "@/components/ui";

// ── Constants ────────────────────────────────────────────────────────────────

const IDLE_TIMEOUT_MS = 15 * 60 * 1000; // 15 minutes

const ACTIVITY_EVENTS: (keyof WindowEventMap)[] = [
  "mousemove",
  "mousedown",
  "keydown",
  "touchstart",
  "scroll",
  "click",
];

// ── Component ────────────────────────────────────────────────────────────────

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, signOut } = useAuth();
  const router = useRouter();

  // Redirect unauthenticated visitors to the login page.
  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  // ── Idle-time tracking ───────────────────────────────────────────────────
  // Track remaining seconds so the Header can display a countdown.
  const [idleSecondsRemaining, setIdleSecondsRemaining] = useState<number>(
    IDLE_TIMEOUT_MS / 1000
  );
  const deadlineRef = useRef<number>(Date.now() + IDLE_TIMEOUT_MS);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const resetIdle = () => {
    deadlineRef.current = Date.now() + IDLE_TIMEOUT_MS;
    setIdleSecondsRemaining(IDLE_TIMEOUT_MS / 1000);

    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => {
      void signOut();
    }, IDLE_TIMEOUT_MS);
  };

  useEffect(() => {
    if (!user) return;

    resetIdle();

    // Update countdown every second.
    countdownRef.current = setInterval(() => {
      const remaining = Math.max(
        0,
        Math.round((deadlineRef.current - Date.now()) / 1000)
      );
      setIdleSecondsRemaining(remaining);
    }, 1000);

    ACTIVITY_EVENTS.forEach((event) => {
      window.addEventListener(event, resetIdle, { passive: true });
    });

    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
      if (countdownRef.current) clearInterval(countdownRef.current);
      ACTIVITY_EVENTS.forEach((event) => {
        window.removeEventListener(event, resetIdle);
      });
    };
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  // Don't render the shell until authentication is confirmed.
  if (!user) return null;

  return (
    <ToastProvider>
      {/*
       * Full-viewport flex container.
       * On lg+ the sidebar occupies w-60 (240 px) on the left; the right side
       * expands to fill the rest via flex-1.
       */}
      <div className="flex h-screen bg-brand-black overflow-hidden">
        {/* Fixed sidebar — renders its own mobile hamburger button internally */}
        <Sidebar />

        {/*
         * Main area: pushed right by 240 px on lg+ screens to avoid being
         * hidden beneath the fixed sidebar.
         */}
        <div className="flex flex-col flex-1 min-w-0 lg:pl-60">
          {/* Sticky top bar */}
          <Header idleSecondsRemaining={idleSecondsRemaining} />

          {/*
           * Scrollable content region.
           * PageWrapper adds p-6 / lg:p-8 internally — no extra padding needed here.
           */}
          <main className="flex-1 overflow-y-auto">
            {children}
          </main>
        </div>
      </div>

      {/* Toast notifications — rendered on top of everything else */}
      <ToastContainer />
    </ToastProvider>
  );
}
