"use client";

/**
 * ConstructoraForm — slide-over panel for creating or editing a Constructora.
 *
 * Slides in from the right as a fixed overlay over the page.
 * Uses the Input and Button design-system components.
 * Validation matches Zod rules: nombre ≥ 2 chars (required), RUT required.
 *
 * Requirements: 2.1, 2.4
 */

import React, { useEffect, useId, useState } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { useToast } from "@/hooks/useToast";

// ── Types ────────────────────────────────────────────────────────────────────

interface FormData {
  name: string;
  rut: string;
  status: "active" | "inactive";
}

interface FormErrors {
  name?: string;
  rut?: string;
  status?: string;
  general?: string;
}

interface ConstructoraFormProps {
  /** Whether the panel is visible. */
  isOpen: boolean;
  /** If provided, the form pre-fills and operates in edit mode. */
  initial?: { id: string; name: string; rut: string; status: "active" | "inactive" };
  /** Called after a successful save. */
  onSuccess: () => void;
  /** Called when the user dismisses the panel without saving. */
  onClose: () => void;
}

// ── Validation ────────────────────────────────────────────────────────────────

function validate(data: FormData, isEdit: boolean): FormErrors {
  const errors: FormErrors = {};

  if (!data.name.trim()) {
    errors.name = "El nombre es requerido";
  } else if (data.name.trim().length < 2) {
    errors.name = "El nombre debe tener al menos 2 caracteres";
  } else if (data.name.trim().length > 255) {
    errors.name = "Máximo 255 caracteres";
  }

  if (!isEdit) {
    if (!data.rut.trim()) {
      errors.rut = "El RUT es requerido";
    } else if (data.rut.trim().length < 3) {
      errors.rut = "RUT demasiado corto";
    } else if (data.rut.trim().length > 20) {
      errors.rut = "RUT demasiado largo";
    }
  }

  return errors;
}

// ── Close (X) icon ────────────────────────────────────────────────────────────

function CloseIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="w-5 h-5"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
    >
      <path
        fillRule="evenodd"
        d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
        clipRule="evenodd"
      />
    </svg>
  );
}

// ── Component ─────────────────────────────────────────────────────────────────

export function ConstructoraForm({
  isOpen,
  initial,
  onSuccess,
  onClose,
}: ConstructoraFormProps) {
  const { accessToken } = useAuth();
  const { toast } = useToast();
  const isEdit = Boolean(initial?.id);
  const statusSelectId = useId();

  const defaultForm: FormData = {
    name: initial?.name ?? "",
    rut: initial?.rut ?? "",
    status: initial?.status ?? "active",
  };

  const [form, setForm] = useState<FormData>(defaultForm);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState(false);

  // Reset form whenever the panel opens with new data
  useEffect(() => {
    if (isOpen) {
      setForm({
        name: initial?.name ?? "",
        rut: initial?.rut ?? "",
        status: initial?.status ?? "active",
      });
      setErrors({});
    }
  }, [isOpen, initial]);

  // Close on ESC key
  useEffect(() => {
    if (!isOpen) return;
    function handleKey(e: KeyboardEvent) {
      if (e.key === "Escape" && !submitting) onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [isOpen, submitting, onClose]);

  // ── Handlers ──────────────────────────────────────────────────────────────

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name as keyof FormErrors]) {
      setErrors((prev) => ({ ...prev, [name]: undefined }));
    }
  }

  function handleSelectChange(e: React.ChangeEvent<HTMLSelectElement>) {
    setForm((prev) => ({ ...prev, status: e.target.value as "active" | "inactive" }));
    if (errors.status) setErrors((prev) => ({ ...prev, status: undefined }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const validationErrors = validate(form, isEdit);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setSubmitting(true);
    setErrors({});

    try {
      const url = isEdit
        ? `/api/v1/constructoras/${initial!.id}`
        : "/api/v1/constructoras";
      const method = isEdit ? "PATCH" : "POST";
      const body = isEdit
        ? { name: form.name.trim(), status: form.status }
        : { name: form.name.trim(), rut: form.rut.trim() };

      const res = await fetch(url, {
        method,
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify(body),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        if (res.status === 409) {
          setErrors({ rut: "Ya existe una constructora con este RUT" });
        } else {
          setErrors({ general: err.detail ?? "Error al guardar. Por favor, intenta de nuevo." });
        }
        return;
      }

      toast.success("Constructora guardada exitosamente");
      onSuccess();
    } catch {
      setErrors({ general: "Error de red. Por favor, intenta de nuevo." });
    } finally {
      setSubmitting(false);
    }
  }

  // ── Render ─────────────────────────────────────────────────────────────────

  if (!isOpen) return null;

  return (
    <>
      {/* ── Dark overlay ──────────────────────────────────────────────── */}
      <div
        className="fixed inset-0 z-40 bg-brand-bg-base/80"
        aria-hidden="true"
        onClick={() => !submitting && onClose()}
      />

      {/* ── Slide-over panel ──────────────────────────────────────────── */}
      <aside
        role="dialog"
        aria-modal="true"
        aria-label={isEdit ? "Editar Constructora" : "Nueva Constructora"}
        className={[
          "fixed right-0 top-0 z-50 h-full w-full max-w-[400px]",
          "bg-[#1E293B] shadow-2xl flex flex-col",
          "border-l border-brand-border",
          /* Slide-in animation via Tailwind translate */
          "transition-transform duration-300 ease-out translate-x-0",
        ].join(" ")}
      >
        {/* ── Header ──────────────────────────────────────────────────── */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-brand-border shrink-0">
          <h2 className="font-heading font-bold text-lg text-brand-off-white">
            {isEdit ? "Editar Constructora" : "Nueva Constructora"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={submitting}
            aria-label="Cerrar panel"
            className={[
              "p-1.5 rounded-md text-brand-border transition-colors",
              "hover:text-brand-primary hover:bg-brand-surface",
              "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary",
              "disabled:opacity-50 disabled:cursor-not-allowed",
            ].join(" ")}
          >
            <CloseIcon />
          </button>
        </div>

        {/* ── Scrollable form body ─────────────────────────────────────── */}
        <form
          onSubmit={handleSubmit}
          className="flex-1 overflow-y-auto px-6 py-6 flex flex-col gap-5"
          noValidate
        >
          {/* Nombre */}
          <Input
            label="Nombre"
            name="name"
            type="text"
            value={form.name}
            onChange={handleChange}
            error={errors.name}
            placeholder="Constructora Ejemplo S.A."
            disabled={submitting}
            autoFocus
          />

          {/* RUT — read-only in edit mode */}
          {isEdit ? (
            <Input
              label="RUT"
              name="rut"
              type="text"
              value={initial!.rut}
              disabled
              aria-readonly="true"
              placeholder="XX.XXX.XXX-X"
            />
          ) : (
            <Input
              label="RUT"
              name="rut"
              type="text"
              value={form.rut}
              onChange={handleChange}
              error={errors.rut}
              placeholder="XX.XXX.XXX-X"
              disabled={submitting}
            />
          )}

          {/* Estado — only visible in edit mode */}
          {isEdit && (
            <div className="flex flex-col gap-1">
              <label
                htmlFor={statusSelectId}
                className="text-xs font-medium text-brand-off-white uppercase tracking-wide"
              >
                Estado
              </label>
              <select
                id={statusSelectId}
                value={form.status}
                onChange={handleSelectChange}
                disabled={submitting}
                className={[
                  "rounded-md px-3 py-2 text-sm text-brand-off-white bg-brand-dark-bg",
                  "border border-brand-border outline-none transition-colors",
                  "focus:ring-2 focus:ring-brand-primary focus:border-brand-primary",
                  "disabled:opacity-50 disabled:cursor-not-allowed",
                  "appearance-none cursor-pointer",
                ].join(" ")}
              >
                <option value="active">Activo</option>
                <option value="inactive">Inactivo</option>
              </select>
              {errors.status && (
                <p role="alert" className="text-xs text-brand-danger mt-0.5">
                  {errors.status}
                </p>
              )}
            </div>
          )}

          {/* General error */}
          {errors.general && (
            <p
              role="alert"
              className="text-sm text-brand-danger bg-brand-danger-tint/10 border border-brand-danger/30 rounded-md px-3 py-2"
            >
              {errors.general}
            </p>
          )}
        </form>

        {/* ── Sticky footer ─────────────────────────────────────────────── */}
        <div className="shrink-0 px-6 py-5 border-t border-brand-border">
          <Button
            type="submit"
            variant="primary"
            size="md"
            loading={submitting}
            disabled={submitting}
            className="w-full"
            onClick={handleSubmit}
          >
            {submitting ? (
              <>
                <Spinner size="sm" label="Guardando" />
                <span className="ml-2">Guardando…</span>
              </>
            ) : (
              "Guardar"
            )}
          </Button>
        </div>
      </aside>
    </>
  );
}
