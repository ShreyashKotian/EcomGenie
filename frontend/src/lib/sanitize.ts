import DOMPurify from "dompurify";

/**
 * Sanitizes untrusted rich descriptions into safe plain-text paragraphs
 * and validates external URLs via new URL() origin checks.
 * Never uses dangerous DOM sinks.
 */
export function isTrustedHttpsOrSameOriginUrl(
  rawHref: string,
  allowedOrigins?: ReadonlySet<string>
): boolean {
  try {
    const baseOrigin =
      typeof window !== "undefined" ? window.location.origin : "http://localhost";
    const parsed = new URL(rawHref, baseOrigin);
    if (parsed.username || parsed.password) {
      return false;
    }
    if (parsed.origin === baseOrigin) {
      return parsed.protocol === "https:" || parsed.protocol === "http:";
    }
    if (parsed.protocol !== "https:") {
      return false;
    }
    return allowedOrigins ? allowedOrigins.has(parsed.origin) : false;
  } catch {
    return false;
  }
}

export function sanitizePlainTextParagraphs(rawText: string): string[] {
  if (!rawText) return [];
  const stripped = DOMPurify.sanitize(rawText, {
    ALLOWED_TAGS: [],
    ALLOWED_ATTR: [],
    ALLOW_ARIA_ATTR: false,
    ALLOW_DATA_ATTR: false,
    KEEP_CONTENT: true,
  });
  return stripped
    .split(/\n{2,}/)
    .map((paragraph) => paragraph.trim())
    .filter(Boolean);
}

export function resolveSafeInternalRedirect(candidate: string | null | undefined, fallback = "/"): string {
  if (!candidate) return fallback;
  if (!candidate.startsWith("/") || candidate.startsWith("//")) {
    return fallback;
  }
  try {
    const baseOrigin =
      typeof window !== "undefined" ? window.location.origin : "http://localhost";
    const parsed = new URL(candidate, baseOrigin);
    if (parsed.origin !== baseOrigin) return fallback;
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return fallback;
  }
}
