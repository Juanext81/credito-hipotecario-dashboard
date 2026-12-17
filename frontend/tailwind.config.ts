import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        brand: {
          // ── Primary — warm amber-yellow ──────────────────────────────
          primary:        "#F0A500",   // main CTA yellow (less neon, more warm)
          "primary-soft": "#F7C948",   // lighter hover state
          "primary-tint": "#FEF3C7",   // very light background tint (amber-100-ish)
          "primary-muted":"#92650A",   // dark text on yellow bg

          // ── Danger — red family ───────────────────────────────────────
          danger:         "#DC2626",   // red-600
          "danger-soft":  "#EF4444",   // red-500 hover
          "danger-tint":  "#FEE2E2",   // red-100 light background
          "danger-muted": "#7F1D1D",   // dark red text on tint bg

          // ── Neutral — slate-based dark theme ─────────────────────────
          // Backgrounds (darkest → lightest)
          "bg-base":    "#0F172A",   // slate-900  — page background
          "bg-raised":  "#1E293B",   // slate-800  — sidebar / header
          "bg-card":    "#334155",   // slate-700  — card surface
          "bg-hover":   "#475569",   // slate-600  — hover states

          // Borders
          "border-subtle": "#334155",   // slate-700
          "border-strong": "#64748B",   // slate-500

          // Text
          "text-base":    "#F1F5F9",   // slate-100  — primary text
          "text-muted":   "#94A3B8",   // slate-400  — secondary text
          "text-faint":   "#64748B",   // slate-500  — placeholders / labels

          // ── Status ───────────────────────────────────────────────────
          approved:    "#F0A500",   // warm yellow
          rejected:    "#DC2626",   // red-600
          pending:     "#D97706",   // amber-600
          conditional: "#0EA5E9",   // sky-500 — different from yellow for clarity

          // ── Accent — teal for AI / info ──────────────────────────────
          accent:        "#0EA5E9",   // sky-500
          "accent-tint": "#E0F2FE",   // sky-100
        },
      },
      fontFamily: {
        sans:    ["var(--font-inter)",         "ui-sans-serif", "system-ui", "sans-serif"],
        heading: ["var(--font-space-grotesk)", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
