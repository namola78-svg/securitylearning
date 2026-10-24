import { NextRequest, NextResponse } from "next/server";
import { SUPPORTED_UI_LOCALES } from "@/lib/locale";
import { UI_LOCALE_COOKIE_NAME } from "@/lib/locale-request";
import { isSameOriginReferer, safeRelativeReturnPath, safeSameOriginRefererPath } from "@/lib/safe-return-path";

export async function POST(request: NextRequest) {
  const requestOrigin = new URL(request.url).origin;
  const originHeader = request.headers.get("origin");
  if (originHeader && originHeader !== "null") {
    let originMatches = false;
    try {
      const parsedOrigin = new URL(originHeader);
      originMatches = parsedOrigin.origin === requestOrigin && parsedOrigin.pathname === "/" && !parsedOrigin.search && !parsedOrigin.hash && !parsedOrigin.username && !parsedOrigin.password;
    } catch {
      originMatches = false;
    }
    if (!originMatches) return new NextResponse(null, { status: 403, headers: { "Cache-Control": "no-store" } });
  } else if (!isSameOriginReferer(request.headers.get("referer"), requestOrigin)) {
    return new NextResponse(null, { status: 403, headers: { "Cache-Control": "no-store" } });
  }

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    // Origin validation must remain before body parsing. Never echo parser details or input.
    return NextResponse.json({ error: "Invalid locale preference form." }, {
      status: 400, headers: { "Cache-Control": "no-store" },
    });
  }
  const locale = form.get("locale");
  if (typeof locale !== "string" || !SUPPORTED_UI_LOCALES.includes(locale as (typeof SUPPORTED_UI_LOCALES)[number])) {
    return NextResponse.json({ error: "Unsupported locale preference." }, {
      status: 400, headers: { "Cache-Control": "no-store" },
    });
  }

  const submittedReturnPath = form.get("returnTo");
  const destination = submittedReturnPath === null
    ? safeSameOriginRefererPath(request.headers.get("referer"), requestOrigin) ?? "/"
    : safeRelativeReturnPath(submittedReturnPath) ?? "/";

  const response = new NextResponse(null, { status: 303, headers: { location: destination } });
  response.headers.set("Cache-Control", "no-store");
  response.cookies.set(UI_LOCALE_COOKIE_NAME, locale, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 60 * 24 * 365,
  });
  return response;
}
