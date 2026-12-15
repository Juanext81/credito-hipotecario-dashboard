"use client";

/**
 * Constructoras management page.
 *
 * Provides:
 *  - Search bar (dark, yellow icon, clears on ESC)
 *  - "Agregar Constructora" primary Button (top-right) opening the slide-over form
 *  - ConstructoraTable (restyed with design system components)
 *  - Empty state when no results: yellow building icon + CTA button
 *
 * Requirements: 2.1, 2.2, 2.3, 2.4
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import { PageWrapper } from "@/components/layout/PageWrapper";
import { Button } from "@/components/ui/Button";
import { ConstructoraTable } from "@/components/ConstructoraTable";
import { ConstructoraForm } from "@/components/ConstructoraForm";
import { useAuth } from "@/providers/AuthProvider";

// ── Icons ──────────────────────────────────────────────────────────────────

function SearchIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-4 h-4 text-brand-primary shrink-0"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function PlusIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-4 h-4"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z"
        clipRule="evenodd"
      />
    </svg>
  );
}

/** Yellow 48 px building icon for the empty state. */
function BuildingIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-12 h-12 text-brand-primary"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M4 2a2 2 0 00-2 2v16a2 2 0 002 2h16a2 2 0 002-2V4a2 2 0 00-2-2H4zm0 2h16v16H4V4zm2 2v2h2V6H6zm4 0v2h2V6h-2zm4 0v2h2V6h-2zM6 10v2h2v-2H6zm4 0v2h2v-2h-2zm4 0v2h2v-2h-2zM6 14v2h2v-2H6zm4 0v2h2v-2h-2zm4 0v2h2v-2h-2z"
        clipRule="evenodd"
      />
    </svg>
  );
}

// ── Component ─────────────────────────────────────────────────────────────────

export default function ConstructorasPage() {
  const { accessToken } = useAuth();

  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  // Panel state
  const [panelOpen, setPanelOpen] = useState(false);

  // Trigger table refetch without resetting search/page
  const [refreshKey, setRefreshKey] = useState(0);

  // Track whether there are ANY constructoras (to decide between empty state and table)
  const [hasData, setHasData] = useState<boolean | null>(null); // null = unknown (first load)

  const searchRef = useRef<HTMLInputElement>(null);

  // ── Search debounce ────────────────────────────────────────────────────────

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  // ── Determine empty state on first successful fetch ────────────────────────

  // We use the search being empty + first load to decide the empty state.
  // The ConstructoraTable manages its own data; we probe once at mount via a
  // lightweight fetch (page 1, page_size 1) to know if ANY records exist.

  const checkHasData = useCallback(async () => {
    if (!accessToken) return;
    try {
      const res = await fetch("/api/v1/constructoras?page=1&page_size=1", {
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!res.ok) return;
      const json = await res.json();
      setHasData((json.total ?? 0) > 0);
    } catch {
      setHasData(false);
    }
  }, [accessToken, refreshKey]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    checkHasData();
  }, [checkHasData]);

  // ── Handlers ──────────────────────────────────────────────────────────────

  function handleSearchKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Escape") {
      setSearch("");
      searchRef.current?.blur();
    }
  }

  function handleMutated() {
    setRefreshKey((k) => k + 1);
    // Re-check whether any data exists
    setHasData(null);
  }

  function handleFormSuccess() {
    setPanelOpen(false);
    handleMutated();
  }

  // ── Render ─────────────────────────────────────────────────────────────────

  const showEmptyState = hasData === false && !debouncedSearch;

  return (
    <>
      <PageWrapper
        title="Constructoras"
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Constructoras" },
        ]}
      >
        {/* ── Toolbar ──────────────────────────────────────────────────── */}
        <div className="flex flex-col sm:flex-row gap-3 mb-6">
          {/* Search bar */}
          <div className="relative flex-1 max-w-sm">
            <span className="absolute inset-y-0 left-3 flex items-center pointer-events-none">
              <SearchIcon />
            </span>
            <input
              ref={searchRef}
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={handleSearchKeyDown}
              placeholder="Buscar constructora..."
              aria-label="Buscar constructora"
              className={[
                "w-full rounded-md pl-9 pr-3 py-2 text-sm",
                "bg-[#1A1A1A] text-brand-off-white placeholder:text-brand-border",
                "border border-brand-border outline-none transition-colors",
                "focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
              ].join(" ")}
            />
          </div>

          {/* Add button */}
          <Button
            variant="primary"
            size="md"
            leftIcon={<PlusIcon />}
            onClick={() => setPanelOpen(true)}
            className="sm:ml-auto"
          >
            Agregar Constructora
          </Button>
        </div>

        {/* ── Empty state ──────────────────────────────────────────────── */}
        {showEmptyState ? (
          <div className="flex flex-col items-center justify-center gap-5 py-24 text-center">
            <BuildingIcon />
            <p className="text-brand-off-white font-medium text-base">
              No hay constructoras registradas
            </p>
            <p className="text-brand-border text-sm max-w-xs">
              Agrega la primera constructora para comenzar a gestionar solicitudes de crédito.
            </p>
            <Button
              variant="primary"
              size="md"
              leftIcon={<PlusIcon />}
              onClick={() => setPanelOpen(true)}
            >
              Agregar Constructora
            </Button>
          </div>
        ) : (
          /* ── Table ────────────────────────────────────────────────── */
          <ConstructoraTable
            search={debouncedSearch}
            refreshKey={refreshKey}
            onMutated={handleMutated}
          />
        )}
      </PageWrapper>

      {/* ── Slide-over form ───────────────────────────────────────────── */}
      <ConstructoraForm
        isOpen={panelOpen}
        onSuccess={handleFormSuccess}
        onClose={() => setPanelOpen(false)}
      />
    </>
  );
}
