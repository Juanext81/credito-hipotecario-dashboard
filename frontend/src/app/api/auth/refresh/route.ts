/**
 * BFF Route Handler: transparent refresh token rotation.
 *
 * POST — reads the HttpOnly refresh_token cookie, calls FastAPI
 *        /v1/auth/refresh, updates the cookie with the new refresh token,
 *        and returns the new access_token to the client.
 *
 * Requirements: 1.1, 1.2
 */

import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const FASTAPI_URL = process.env.FASTAPI_INTERNAL_URL ?? "http://api:8000";

export async function POST() {
  const cookieStore = await cookies();
  const refreshToken = cookieStore.get("refresh_token")?.value;

  if (!refreshToken) {
    return NextResponse.json({ error: "No refresh token" }, { status: 401 });
  }

  const upstream = await fetch(`${FASTAPI_URL}/v1/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (!upstream.ok) {
    cookieStore.delete("refresh_token");
    return NextResponse.json({ error: "Refresh failed" }, { status: 401 });
  }

  const data: { access_token: string; refresh_token: string } =
    await upstream.json();

  // Rotate the HttpOnly cookie.
  cookieStore.set("refresh_token", data.refresh_token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 30,
  });

  return NextResponse.json({ access_token: data.access_token });
}
