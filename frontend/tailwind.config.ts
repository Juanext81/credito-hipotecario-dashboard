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
          // Primary — yellow family
          primary: "#F5C500",
          "primary-bright": "#FFD700",
          "primary-tint": "#FFF3B0",

          // Danger / Accent — red family
          danger: "#C0392B",
          "danger-medium": "#E74C3C",
          "danger-tint": "#FADBD8",

          // Neutral — near-black to off-white
          black: "#0D0D0D",
          "dark-bg": "#1A1A1A",
          surface: "#2C2C2C",
          border: "#4A4A4A",
          "off-white": "#F5F5F5",

          // Status
          approved: "#F5C500",
          rejected: "#C0392B",
          pending: "#E67E22",
          conditional: "#FFF3B0",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "ui-sans-serif", "system-ui", "sans-serif"],
        heading: ["var(--font-space-grotesk)", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      backgroundColor: {
        DEFAULT: "#0D0D0D",
      },
    },
  },
  plugins: [],
};

export default config;
