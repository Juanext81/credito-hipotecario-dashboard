"use client";

/**
 * SessionWatcher — idle timeout enforcement.
 *
 * Detects user activity events; starts a 15-minute idle timer on mount.
 * Calls signOut() and clears the in-memory token when the timer expires.
 *
 * Requirements: 6.5
 * Property 20: Session Idle Timeout
 */

import { useEffect, useRef } from "react";
import { useAuth } from "@/providers/AuthProvider";

const IDLE_TIMEOUT_MS = 15 * 60 * 1000; // 15 minutes

const ACTIVITY_EVENTS: (keyof WindowEventMap)[] = [
  "mousemove",
  "mousedown",
  "keydown",
  "touchstart",
  "scroll",
  "click",
];

export function SessionWatcher() {
  const { user, signOut } = useAuth();
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const resetTimer = () => {
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => {
      signOut();
    }, IDLE_TIMEOUT_MS);
  };

  useEffect(() => {
    // Only run the watcher when a user is authenticated.
    if (!user) return;

    resetTimer();

    ACTIVITY_EVENTS.forEach((event) => {
      window.addEventListener(event, resetTimer, { passive: true });
    });

    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
      ACTIVITY_EVENTS.forEach((event) => {
        window.removeEventListener(event, resetTimer);
      });
    };
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  return null; // No UI — purely behavioural component.
}
