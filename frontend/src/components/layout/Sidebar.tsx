"use client";

/**
 * Sidebar — fixed left navigation drawer.
 *
 * - Black background (#0D0D0D / brand-black)
 * - Yellow active nav item highlight
 * - Collapsible on mobile via hamburger toggle
 * - Active state detected with usePathname()
 * - User role badge at the bottom
 *
 * Requirements: 7.1
 */

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { Badge } from "@/components/ui/Badge";

// ── Inline SVG icons ────────────────────────────────────────────────────────

function IconHome({ className }: { className?: string }) {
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
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <polyline points="9 22 9 12 15 12 15 22" />
    </svg>
  );
}

function IconBuilding({ className }: { className?: string }) {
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
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
      <line x1="9" y1="3" x2="9" y2="21" />
      <line x1="15" y1="3" x2="15" y2="21" />
      <line x1="3" y1="9" x2="21" y2="9" />
      <line x1="3" y1="15" x2="21" y2="15" />
    </svg>
  );
}

function IconDocument({ className }: { className?: string }) {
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
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
      <line x1="16" y1="17" x2="8" y2="17" />
      <polyline points="10 9 9 9 8 9" />
    </svg>
  );
}

function IconSparkle({ className }: { className?: string }) {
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
      <path d="M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4L12 17l-6.2 4.3 2.4-7.4L2 9.4h7.6z" />
    </svg>
  );
}

function IconSettings({ className }: { className?: string }) {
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
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
    </svg>
  );
}

function IconMenu({ className }: { className?: string }) {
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
      <line x1="3" y1="6" x2="21" y2="6" />
      <line x1="3" y1="12" x2="21" y2="12" />
      <line x1="3" y1="18" x2="21" y2="18" />
    </svg>
  );
}

function IconX({ className }: { className?: string }) {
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
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}

// ── Nav items ────────────────────────────────────────────────────────────────

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: IconHome },
  { label: "Constructoras", href: "/dashboard/constructoras", icon: IconBuilding },
  { label: "Credit Answers", href: "/dashboard/credit-answers", icon: IconDocument },
  { label: "AI Agent", href: "/dashboard/ai-agent", icon: IconSparkle },
  { label: "Settings", href: "/dashboard/settings", icon: IconSettings },
];

// ── Component ────────────────────────────────────────────────────────────────

interface SidebarProps {
  /** Controlled open state for mobile drawer (optional — component manages its own state if omitted). */
  mobileOpen?: boolean;
  onMobileOpenChange?: (open: boolean) => void;
}

export function Sidebar({ mobileOpen, onMobileOpenChange }: SidebarProps) {
  const pathname = usePathname();
  const { user } = useAuth();

  // Internal mobile state used when the parent does not control it.
  const [internalOpen, setInternalOpen] = useState(false);
  const isOpen = mobileOpen !== undefined ? mobileOpen : internalOpen;

  const handleToggle = () => {
    if (onMobileOpenChange) {
      onMobileOpenChange(!isOpen);
    } else {
      setInternalOpen((v) => !v);
    }
  };

  const handleClose = () => {
    if (onMobileOpenChange) {
      onMobileOpenChange(false);
    } else {
      setInternalOpen(false);
    }
  };

  const roleBadgeStatus =
    user?.role === "admin" ? ("rejected" as const) : ("approved" as const);
  const roleLabel = user?.role === "admin" ? "Admin" : "Usuario";

  return (
    <>
      {/* ── Mobile hamburger button (visible only on <lg screens) ────────── */}
      <button
        type="button"
        onClick={handleToggle}
        aria-label={isOpen ? "Cerrar menú" : "Abrir menú"}
        className="lg:hidden fixed top-4 left-4 z-50 p-2 rounded-md bg-brand-dark-bg text-brand-off-white hover:text-brand-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary"
      >
        {isOpen ? <IconX className="w-5 h-5" /> : <IconMenu className="w-5 h-5" />}
      </button>

      {/* ── Mobile backdrop ───────────────────────────────────────────────── */}
      {isOpen && (
        <div
          className="lg:hidden fixed inset-0 z-30 bg-brand-black/80 backdrop-blur-sm"
          aria-hidden="true"
          onClick={handleClose}
        />
      )}

      {/* ── Sidebar panel ─────────────────────────────────────────────────── */}
      <aside
        aria-label="Navigation"
        className={[
          // Base styles
          "fixed left-0 top-0 h-full z-40 flex flex-col",
          "w-60 bg-brand-black border-r border-brand-surface",
          // Desktop: always visible; mobile: slide-in transition
          "transition-transform duration-300 ease-in-out",
          "lg:translate-x-0",
          isOpen ? "translate-x-0" : "-translate-x-full",
        ].join(" ")}
      >
        {/* Logo / wordmark */}
        <div className="h-16 flex items-center px-5 border-b border-brand-surface shrink-0">
          <span className="font-heading font-bold text-lg text-brand-primary tracking-tight">
            CH Dashboard
          </span>
        </div>

        {/* Nav items */}
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {NAV_ITEMS.map(({ label, href, icon: Icon }) => {
            // Exact match for dashboard root; prefix match for sub-routes.
            const isActive =
              href === "/dashboard"
                ? pathname === "/dashboard"
                : pathname.startsWith(href);

            return (
              <Link
                key={href}
                href={href}
                onClick={handleClose}
                aria-current={isActive ? "page" : undefined}
                className={[
                  "flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors",
                  isActive
                    ? "bg-brand-primary text-brand-black"
                    : "text-brand-off-white hover:bg-brand-surface hover:text-brand-primary",
                ].join(" ")}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        {/* User info at bottom */}
        {user && (
          <div className="shrink-0 px-4 py-4 border-t border-brand-surface flex items-center gap-3">
            {/* Avatar circle */}
            <div
              className="w-8 h-8 rounded-full bg-brand-primary flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <span className="text-xs font-bold text-brand-black uppercase">
                {user.sub.slice(0, 2)}
              </span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs text-brand-off-white truncate">{user.sub}</p>
              <Badge
                status={roleBadgeStatus}
                label={roleLabel}
                className="mt-0.5 text-[10px]"
              />
            </div>
          </div>
        )}
      </aside>
    </>
  );
}
