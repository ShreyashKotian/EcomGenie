/**
 * Currency & exact decimal string helpers (INR primary storefront currency).
 * Performs arithmetic in integer minor units (paise) to avoid IEEE-754 float drift.
 */

const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function parseDecimalToMinorUnits(value: string | number): number {
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return 0;
    return Math.round(value * 100);
  }
  const trimmed = value.trim();
  if (!trimmed) return 0;
  const negative = trimmed.startsWith("-");
  const normalized = negative ? trimmed.slice(1) : trimmed;
  const [wholePart = "0", fracPart = ""] = normalized.split(".");
  const whole = Number.parseInt(wholePart || "0", 10);
  const paddedFrac = (fracPart + "00").slice(0, 2);
  const frac = Number.parseInt(paddedFrac, 10);
  if (Number.isNaN(whole) || Number.isNaN(frac)) return 0;
  const total = whole * 100 + frac;
  return negative ? -total : total;
}

export function minorUnitsToDecimalString(minorUnits: number): string {
  const safeMinor = Number.isFinite(minorUnits) ? Math.round(minorUnits) : 0;
  const negative = safeMinor < 0;
  const abs = Math.abs(safeMinor);
  const whole = Math.floor(abs / 100);
  const frac = String(abs % 100).padStart(2, "0");
  return `${negative ? "-" : ""}${whole}.${frac}`;
}

export function multiplyDecimalString(unitPrice: string, quantity: number): string {
  const safeQty = Number.isFinite(quantity) ? Math.max(0, Math.trunc(quantity)) : 0;
  const unitMinor = parseDecimalToMinorUnits(unitPrice);
  return minorUnitsToDecimalString(unitMinor * safeQty);
}

export function sumDecimalStrings(values: ReadonlyArray<string>): string {
  let totalMinor = 0;
  for (const val of values) {
    totalMinor += parseDecimalToMinorUnits(val);
  }
  return minorUnitsToDecimalString(totalMinor);
}

export function formatINR(amount: string | number): string {
  const minor = parseDecimalToMinorUnits(amount);
  return inrFormatter.format(minor / 100);
}
