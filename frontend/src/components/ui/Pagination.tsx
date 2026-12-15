"use client";

/**
 * Pagination — prev/next controls with page indicator.
 *
 * Requirements: 7.1, 7.2
 */

import React from "react";

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  className?: string;
}

export function Pagination({ currentPage, totalPages, onPageChange, className = "" }: PaginationProps) {
  const isFirst = currentPage <= 1;
  const isLast = currentPage >= totalPages;

  return (
    <nav
      aria-label="Paginación"
      className={`flex items-center gap-2 text-sm ${className}`}
    >
      <button
        onClick={() => onPageChange(currentPage - 1)}
        disabled={isFirst}
        aria-label="Página anterior"
        className={[
          "flex items-center justify-center rounded-md px-3 py-1.5 font-medium transition-colors",
          "bg-brand-black border border-brand-border text-brand-off-white",
          "hover:border-brand-primary hover:text-brand-primary",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary",
          isFirst ? "opacity-30 cursor-not-allowed pointer-events-none" : "cursor-pointer",
        ].join(" ")}
      >
        {/* Left chevron */}
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className="w-4 h-4"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z"
            clipRule="evenodd"
          />
        </svg>
      </button>

      <span className="px-3 py-1.5 text-brand-off-white select-none">
        Página{" "}
        <span className="font-semibold text-brand-primary">{currentPage}</span>{" "}
        de{" "}
        <span className="font-semibold">{totalPages}</span>
      </span>

      <button
        onClick={() => onPageChange(currentPage + 1)}
        disabled={isLast}
        aria-label="Página siguiente"
        className={[
          "flex items-center justify-center rounded-md px-3 py-1.5 font-medium transition-colors",
          "bg-brand-black border border-brand-border text-brand-off-white",
          "hover:border-brand-primary hover:text-brand-primary",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary",
          isLast ? "opacity-30 cursor-not-allowed pointer-events-none" : "cursor-pointer",
        ].join(" ")}
      >
        {/* Right chevron */}
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className="w-4 h-4"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
            clipRule="evenodd"
          />
        </svg>
      </button>
    </nav>
  );
}
