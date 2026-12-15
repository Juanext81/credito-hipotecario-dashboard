"use client";

/**
 * PageWrapper — main content area scaffold.
 *
 * - Consistent padding: p-6 on mobile, p-8 on lg+
 * - Breadcrumb bar with yellow chevron (›) separators
 * - Page title in Space Grotesk font, text-xl
 *
 * Requirements: 7.1
 */

import React from "react";
import Link from "next/link";

// ── Types ────────────────────────────────────────────────────────────────────

export interface Breadcrumb {
  label: string;
  /** If provided, renders the crumb as a link. Omit for the current (last) crumb. */
  href?: string;
}

interface PageWrapperProps {
  /** Page title shown in Space Grotesk below the breadcrumbs. */
  title: string;
  /** Ordered list of breadcrumb segments. The last one is the current page. */
  breadcrumbs?: Breadcrumb[];
  children: React.ReactNode;
  /** Optional extra class names on the outer wrapper. */
  className?: string;
}

// ── Component ────────────────────────────────────────────────────────────────

export function PageWrapper({
  title,
  breadcrumbs = [],
  children,
  className = "",
}: PageWrapperProps) {
  return (
    <div className={["flex-1 min-w-0 p-6 lg:p-8 overflow-y-auto", className].join(" ")}>
      {/* Breadcrumb bar */}
      {breadcrumbs.length > 0 && (
        <nav aria-label="Ruta de navegación" className="flex items-center gap-1 mb-2">
          {breadcrumbs.map((crumb, index) => {
            const isLast = index === breadcrumbs.length - 1;

            return (
              <React.Fragment key={crumb.href ?? crumb.label}>
                {/* Chevron separator (not before the first item) */}
                {index > 0 && (
                  <span
                    className="text-brand-primary font-bold select-none text-sm"
                    aria-hidden="true"
                  >
                    ›
                  </span>
                )}

                {isLast || !crumb.href ? (
                  /* Current page — plain text, aria-current */
                  <span
                    className={[
                      "text-sm",
                      isLast
                        ? "text-brand-off-white font-medium"
                        : "text-brand-border",
                    ].join(" ")}
                    aria-current={isLast ? "page" : undefined}
                  >
                    {crumb.label}
                  </span>
                ) : (
                  /* Ancestor — clickable link */
                  <Link
                    href={crumb.href}
                    className="text-sm text-brand-border hover:text-brand-primary transition-colors"
                  >
                    {crumb.label}
                  </Link>
                )}
              </React.Fragment>
            );
          })}
        </nav>
      )}

      {/* Page title */}
      <h1 className="font-heading font-bold text-xl text-brand-off-white mb-6">
        {title}
      </h1>

      {/* Page content */}
      {children}
    </div>
  );
}
