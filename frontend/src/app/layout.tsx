import type { Metadata } from "next";
import { Inter, Space_Grotesk } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/providers/AuthProvider";
import { SessionWatcher } from "@/components/SessionWatcher";
import { ErrorBoundary } from "@/components/ErrorBoundary";

/*
 * Load fonts via next/font so they are self-hosted (no external request at
 * runtime) and injected as CSS custom properties that match the Tailwind
 * font-family tokens: var(--font-inter) and var(--font-space-grotesk).
 */
const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-grotesk",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Crédito Hipotecario Dashboard",
  description: "Mortgage Credit Management Dashboard",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es" className={`dark ${inter.variable} ${spaceGrotesk.variable}`}>
      <body>
        <ErrorBoundary>
          <AuthProvider>
            <SessionWatcher />
            {children}
          </AuthProvider>
        </ErrorBoundary>
      </body>
    </html>
  );
}
