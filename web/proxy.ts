import { NextRequest, NextResponse } from "next/server";
import { courseRouteIdsMatch } from "@/lib/canonical/course-route-aliases";
import { getConcept, listCourses } from "@/lib/data";
import { negotiateUiLocale, LocalePolicyUnresolvedError, type UiLocale } from "@/lib/locale";
import { UI_LOCALE_COOKIE_NAME } from "@/lib/locale-request";
import { safeRelativeReturnPath } from "@/lib/safe-return-path";

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]!);
}

const PRIVATE_ERROR_HEADERS = {
  "Cache-Control": "private, no-store",
  "X-Robots-Tag": "noindex, nofollow",
  "Content-Security-Policy": "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "same-origin",
};

function localeFailureResponse(status: 400 | 406, returnPath: string): NextResponse {
  const message = status === 406
    ? { ko: "요청에서 사용할 수 있는 화면 언어를 확인할 수 없습니다.", en: "No acceptable display language could be selected." }
    : { ko: "요청의 언어 우선순위가 서로 겹쳐 확인이 필요합니다.", en: "The requested language priorities conflict and need your choice." };
  const destination = escapeHtml(returnPath);
  const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>화면 언어 선택 · Choose a display language</title></head><body><main><h1 lang="ko">화면 언어를 선택해 주세요</h1><p lang="ko">${message.ko}</p><p lang="en">${message.en}</p><form method="POST" action="/locale"><input type="hidden" name="returnTo" value="${destination}"><fieldset><legend lang="ko">화면 언어 · Display language</legend><label><input type="radio" name="locale" value="ko" required> 한국어</label><label lang="en"><input type="radio" name="locale" value="en" required> English</label></fieldset><button type="submit">적용 · Apply</button></form></main></body></html>`;
  return new NextResponse(html, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", ...PRIVATE_ERROR_HEADERS },
  });
}

function courseNotFound(locale: UiLocale): NextResponse {
  const copy = locale === "en"
    ? {
        title: "Learning material not found",
        description: "Check the address or choose an available course from the dashboard.",
        back: "Return to dashboard",
      }
    : {
        title: "학습 자료를 찾을 수 없어요",
        description: "주소를 확인하거나 대시보드에서 이용 가능한 과정을 선택해 주세요.",
        back: "대시보드로 돌아가기",
      };
  const html = `<!doctype html><html lang="${locale}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${copy.title}</title></head><body><main><p>404 · NOT FOUND</p><h1>${copy.title}</h1><p>${copy.description}</p><a href="/">${copy.back}</a></main></body></html>`;
  return new NextResponse(html, {
    status: 404,
    headers: { "Content-Type": "text/html; charset=utf-8", ...PRIVATE_ERROR_HEADERS },
  });
}

function courseRegistryMismatchResponse(locale: UiLocale): NextResponse {
  const message = locale === "en"
    ? "Course routes are temporarily unavailable."
    : "과정 경로를 일시적으로 사용할 수 없습니다.";
  return new NextResponse(message, {
    status: 503,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex, nofollow",
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "same-origin",
    },
  });
}

export function proxy(request: NextRequest) {
  const preference = request.cookies.get(UI_LOCALE_COOKIE_NAME)?.value;
  let locale: UiLocale;
  try {
    const result = negotiateUiLocale(preference, request.headers.get("accept-language"));
    if (result.outcome === "NO_ACCEPTABLE_LOCALE") {
      const returnPath = safeRelativeReturnPath(request.nextUrl.pathname) ?? "/";
      return localeFailureResponse(406, returnPath);
    }
    locale = result.locale;
  } catch (error) {
    if (error instanceof LocalePolicyUnresolvedError) {
      const returnPath = safeRelativeReturnPath(request.nextUrl.pathname) ?? "/";
      return localeFailureResponse(400, returnPath);
    }
    throw error;
  }

  // Resolve absent concept IDs before Loading can start a streamed HTTP 200.
  // Known concepts still pass through the page's canonical/rights validation.
  const conceptMatch = request.nextUrl.pathname.match(/^\/concepts\/([^/]+)\/?$/);
  if (conceptMatch) {
    let conceptId: string;
    try {
      conceptId = decodeURIComponent(conceptMatch[1]);
    } catch {
      return courseNotFound(locale);
    }
    if (!getConcept(conceptId)) return courseNotFound(locale);
    return NextResponse.next();
  }

  const courseMatch = request.nextUrl.pathname.match(/^\/courses\/([^/]+)\/?$/);
  if (!courseMatch) return NextResponse.next();

  const courses = listCourses();
  const courseIds = courses.map(({ id }) => id);
  if (!courseRouteIdsMatch(courseIds)) return courseRegistryMismatchResponse(locale);

  let courseId: string;
  try {
    courseId = decodeURIComponent(courseMatch[1]);
  } catch {
    return courseNotFound(locale);
  }

  if (!courseIds.includes(courseId)) return courseNotFound(locale);
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/courses/:courseId",
    // Exempt known non-page paths explicitly; dotted page/404 paths need locale recovery too.
    "/((?!api(?:/|$)|_next(?:/|$)|locale(?:/|$)|favicon\\.ico$|icon\\.svg$|robots\\.txt$|sitemap\\.xml$).*)",
  ],
};
