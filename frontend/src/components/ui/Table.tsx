"use client";

/**
 * Table — dark-themed data table compatible with @tanstack/react-table.
 *
 * Pass a `table` instance built with useReactTable() plus `flexRender`.
 * The host component owns the column/data definitions; this component
 * owns only the visual presentation.
 *
 * Requirements: 7.1, 7.2
 */

import React from "react";
import {
  flexRender,
  type Table as TanstackTable,
  type RowData,
} from "@tanstack/react-table";

interface TableProps<TData extends RowData> {
  table: TanstackTable<TData>;
  /** Optional caption for screen readers. */
  caption?: string;
  className?: string;
}

export function Table<TData extends RowData>({
  table,
  caption,
  className = "",
}: TableProps<TData>) {
  return (
    <div className={`overflow-x-auto rounded-lg border border-brand-border ${className}`}>
      <table className="w-full text-sm text-left">
        {caption && (
          <caption className="sr-only">{caption}</caption>
        )}
        <thead className="sticky top-0 z-10 bg-brand-black">
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <th
                  key={header.id}
                  scope="col"
                  className="px-4 py-3 text-brand-primary font-semibold uppercase text-xs tracking-wider whitespace-nowrap"
                >
                  {header.isPlaceholder
                    ? null
                    : flexRender(header.column.columnDef.header, header.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row, idx) => (
            <tr
              key={row.id}
              className={[
                "transition-colors hover:bg-brand-primary/10",
                idx % 2 === 0 ? "bg-brand-dark-bg" : "bg-brand-surface",
              ].join(" ")}
            >
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-4 py-3 text-brand-off-white">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
          {table.getRowModel().rows.length === 0 && (
            <tr>
              <td
                colSpan={table.getAllColumns().length}
                className="px-4 py-8 text-center text-brand-border text-sm"
              >
                No hay registros para mostrar.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
