import { cookies, headers } from "next/headers";
import { negotiateUiLocale } from "@/lib/locale";

export const UI_LOCALE_COOKIE_NAME = "securitylearning-locale";

/** Resolve presentation preferences from the request; neither value grants access. */
export async function getRequestUiLocale() {
  const [cookieStore, headerStore] = await Promise.all([cookies(), headers()]);
  return negotiateUiLocale(
    cookieStore.get(UI_LOCALE_COOKIE_NAME)?.value,
    headerStore.get("accept-language"),
  );
}
