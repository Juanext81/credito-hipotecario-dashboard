/**
 * BFF Route Handler: set/clear the refresh token HttpOnly cookie.
 *
 * POST — set the refresh token cookie
 * DELETE — clear the cookie (sign-out)
 *
 * Requirements: 1.1, 1.2
 */

import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const COOKIE_NAME = "refresh_token";
const COOKIE_OPTIONS = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const,
  path: "/",
  maxAge: 60 * 60 * 24 * 30, // 30 days
};

export async function POST(request: Request) {
  const { refresh_token } = await request.json();
  if (!refresh_token || typeof refresh_token !== "string") {
    return NextResponse.json({ error: "Invalid refresh_token" }, { status: 400 });
  }

  const cookieStore = await cookies();
  cookieStore.set(COOKIE_NAME, refresh_token, COOKIE_OPTIONS);
  return NextResponse.json({ ok: true });
}

export async function DELETE() {
  const cookieStore = await cookies();
  cookieStore.delete(COOKIE_NAME);
  return NextResponse.json({ ok: true });
}
