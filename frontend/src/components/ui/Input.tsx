"use client";

/**
 * Input — labeled text input with yellow focus ring and red error state.
 *
 * Requirements: 7.1
 */

import React, { useId } from "react";

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export function Input({ label, error, id: idProp, className = "", ...props }: InputProps) {
  const generatedId = useId();
  const inputId = idProp ?? generatedId;
  const errorId = `${inputId}-error`;

  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label
          htmlFor={inputId}
          className="text-xs font-medium text-brand-off-white uppercase tracking-wide"
        >
          {label}
        </label>
      )}
      <input
        id={inputId}
        aria-describedby={error ? errorId : undefined}
        aria-invalid={error ? true : undefined}
        className={[
          "rounded-md px-3 py-2 text-sm text-brand-off-white bg-brand-dark-bg",
          "border outline-none transition-colors",
          error
            ? "border-brand-danger focus:ring-2 focus:ring-brand-danger"
            : "border-brand-border focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
          "placeholder:text-brand-border",
          "disabled:opacity-50 disabled:cursor-not-allowed",
          className,
        ].join(" ")}
        {...props}
      />
      {error && (
        <p id={errorId} role="alert" className="text-xs text-brand-danger mt-0.5">
          {error}
        </p>
      )}
    </div>
  );
}
