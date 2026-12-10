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

const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

export function isValidHexColor(value: string | null | undefined): value is string {
  return typeof value === "string" && HEX_COLOR_PATTERN.test(value.trim());
}

export function isValidHttpsUrl(rawHref: string | null | undefined): rawHref is string {
  if (!rawHref) return false;
  const trimmed = rawHref.trim();
  if (!trimmed) return false;
  try {
    const parsed = new URL(trimmed);
    if (parsed.username || parsed.password) {
      return false;
    }
    return parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function isValidBrandLogoUrl(rawHref: string | null | undefined): rawHref is string {
  if (!rawHref) return false;
  const trimmed = rawHref.trim();
  if (!trimmed) return false;
  if (trimmed.startsWith("/") && !trimmed.startsWith("//")) {
    return true;
  }
  return isValidHttpsUrl(trimmed);
}

export function formatWhatsAppHref(rawNumber: string | null | undefined): string | null {
  if (!rawNumber) return null;
  const digits = rawNumber.replace(/\D/g, "");
  if (digits.length < 7) return null;
  return `https://wa.me/${digits}`;
}

export function formatTelHref(rawPhone: string | null | undefined): string | null {
  if (!rawPhone) return null;
  const trimmed = rawPhone.trim();
  const hasPlus = trimmed.startsWith("+");
  const digits = trimmed.replace(/\D/g, "");
  if (digits.length < 7) return null;
  return `tel:${hasPlus ? `+${digits}` : digits}`;
}
