function containsControlCharacters(value: string): boolean {
  for (let index = 0; index < value.length; index += 1) {
    const code = value.charCodeAt(index);
    if (code <= 0x1f || code === 0x7f) return true;
  }
  return false;
}

const SAFE_RELATIVE_PATH = /^\/(?:[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*)?$/;
const BLOCKED_RETURN_PREFIXES = ["/locale", "/api", "/_next", "/health", "/healthz", "/readyz", "/diagnostics"];

/** Accept a deliberately narrow set of same-origin page paths for the locale POST redirect. */
export function safeRelativeReturnPath(value: unknown): string | undefined {
  if (typeof value !== "string" || value.length > 2048 || !SAFE_RELATIVE_PATH.test(value)) return undefined;
  const normalized = value.toLowerCase();
  if (BLOCKED_RETURN_PREFIXES.some((prefix) => normalized === prefix || normalized.startsWith(`${prefix}/`))) return undefined;
  return value;
}

export function safeSameOriginRefererPath(value: string | null, requestOrigin: string): string | undefined {
  if (!value || containsControlCharacters(value) || value.includes("\\")) return undefined;
  try {
    const referer = new URL(value);
    const expected = new URL(requestOrigin);
    if (referer.origin !== expected.origin || referer.username || referer.password) return undefined;
    return safeRelativeReturnPath(referer.pathname);
  } catch {
    return undefined;
  }
}

export function isSameOriginReferer(value: string | null, requestOrigin: string): boolean {
  if (!value || containsControlCharacters(value) || value.includes("\\")) return false;
  try {
    const referer = new URL(value);
    const expected = new URL(requestOrigin);
    return referer.origin === expected.origin && !referer.username && !referer.password;
  } catch {
    return false;
  }
}
