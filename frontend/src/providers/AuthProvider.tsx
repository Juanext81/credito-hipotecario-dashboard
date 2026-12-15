"use client";

/**
 * AuthProvider — manages authentication state.
 *
 * - Access token is stored in React context ONLY (never localStorage).
 * - Refresh token is stored in an HttpOnly cookie via the Next.js Route Handler
 *   at /api/auth/set-refresh-token.
 * - Exposes signIn, signOut, and refreshToken helpers.
 *
 * Requirements: 1.1, 1.2
 */

import React, {
  createContext,
  useCallback,
  useContext,
  useState,
  type ReactNode,
} from "react";

interface AuthUser {
  sub: string;
  role: "user" | "admin";
}

interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
}

interface AuthContextValue extends AuthState {
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  refreshToken: () => Promise<boolean>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function parseJwtPayload(token: string): AuthUser | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    return { sub: payload.sub, role: payload.role };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    accessToken: null,
  });

  const signIn = useCallback(async (email: string, password: string) => {
    const res = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail ?? "Login failed");
    }

    const data: { access_token: string; refresh_token: string } = await res.json();

    // Store refresh token in an HttpOnly cookie via the BFF Route Handler.
    await fetch("/api/auth/set-refresh-token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: data.refresh_token }),
    });

    const user = parseJwtPayload(data.access_token);
    setState({ user, accessToken: data.access_token });
  }, []);

  const signOut = useCallback(async () => {
    if (state.accessToken) {
      await fetch("/api/v1/auth/revoke", {
        method: "POST",
        headers: { Authorization: `Bearer ${state.accessToken}` },
      }).catch(() => {});
    }

    // Clear the HttpOnly cookie via the BFF Route Handler.
    await fetch("/api/auth/set-refresh-token", {
      method: "DELETE",
    }).catch(() => {});

    setState({ user: null, accessToken: null });
  }, [state.accessToken]);

  const refreshToken = useCallback(async (): Promise<boolean> => {
    try {
      const res = await fetch("/api/auth/refresh", { method: "POST" });
      if (!res.ok) {
        setState({ user: null, accessToken: null });
        return false;
      }
      const data: { access_token: string } = await res.json();
      const user = parseJwtPayload(data.access_token);
      setState({ user, accessToken: data.access_token });
      return true;
    } catch {
      setState({ user: null, accessToken: null });
      return false;
    }
  }, []);

  return (
    <AuthContext.Provider value={{ ...state, signIn, signOut, refreshToken }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
