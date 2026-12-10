import DOMPurify from "dompurify";

export const RAZORPAY_CHECKOUT_SCRIPT_URL =
  "https://checkout.razorpay.com/v1/checkout.js";
export const STRIPE_SCRIPT_URL = "https://js.stripe.com/v3/";

export interface RazorpaySuccessResponse {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
}

export interface RazorpayOptions {
  key: string;
  amount: number;
  currency: string;
  name: string;
  description?: string;
  order_id: string;
  prefill?: {
    name?: string;
    email?: string;
    contact?: string;
  };
  notes?: Record<string, string>;
  theme?: {
    color?: string;
  };
  handler: (response: RazorpaySuccessResponse) => void;
  modal?: {
    ondismiss?: () => void;
    escape?: boolean;
    confirm_close?: boolean;
  };
}

export interface RazorpayInstance {
  open(): void;
  on?: (event: string, callback: (payload: unknown) => void) => void;
}

export type RazorpayConstructor = new (
  options: RazorpayOptions
) => RazorpayInstance;

interface TrustedScriptURLLike {
  toString(): string;
}

interface TrustedTypePolicyLike {
  createHTML?(input: string): unknown;
  createScriptURL(input: string): TrustedScriptURLLike | string;
}

interface TrustedTypesFactoryLike {
  defaultPolicy?: TrustedTypePolicyLike | null;
  getPolicy?: (policyName: string) => TrustedTypePolicyLike | null;
  createPolicy(
    policyName: string,
    policyOptions: {
      createHTML?: (dirty: string) => string;
      createScriptURL: (url: string) => string;
    }
  ): TrustedTypePolicyLike;
}

declare global {
  interface Window {
    Razorpay?: RazorpayConstructor;
  }
}

let cachedDefaultPolicy: TrustedTypePolicyLike | null = null;
let razorpayLoadPromise: Promise<RazorpayConstructor> | null = null;

export function initTrustedTypesPolicy(): TrustedTypePolicyLike | null {
  if (typeof window === "undefined") {
    return null;
  }
  const tt = (
    window as unknown as { trustedTypes?: TrustedTypesFactoryLike }
  ).trustedTypes;
  if (!tt) {
    return null;
  }
  if (cachedDefaultPolicy) {
    return cachedDefaultPolicy;
  }
  if (tt.defaultPolicy) {
    cachedDefaultPolicy = tt.defaultPolicy;
    return cachedDefaultPolicy;
  }
  try {
    cachedDefaultPolicy = tt.createPolicy("default", {
      createHTML: (dirty: string) =>
        DOMPurify.sanitize(dirty, {
          FORCE_BODY: true,
          ADD_TAGS: ["style"],
          RETURN_TRUSTED_TYPE: false,
        }),
      createScriptURL: (u: string) => {
        if (
          u === RAZORPAY_CHECKOUT_SCRIPT_URL ||
          u === STRIPE_SCRIPT_URL
        ) {
          return u;
        }
        try {
          const parsed = new URL(u, window.location.origin);
          if (
            parsed.origin === window.location.origin &&
            parsed.pathname.startsWith("/assets/") &&
            parsed.pathname.endsWith(".js")
          ) {
            return parsed.toString();
          }
          if (
            parsed.origin === "https://cdn.razorpay.com" &&
            parsed.pathname.startsWith("/static/") &&
            parsed.pathname.endsWith(".js")
          ) {
            return parsed.toString();
          }
        } catch {
          // Fall through to reject malformed URL
        }
        throw new TypeError("Untrusted script URL");
      },
    });
    return cachedDefaultPolicy;
  } catch {
    return tt.defaultPolicy ?? null;
  }
}

export function toTrustedScriptUrl(url: string): TrustedScriptURLLike | string {
  const policy = initTrustedTypesPolicy();
  return policy ? policy.createScriptURL(url) : url;
}

/**
 * Dynamically loads Razorpay Checkout SDK once using a Trusted-Types-safe
 * script URL policy matching vercel.json (`require-trusted-types-for 'script'`).
 */
export function loadRazorpayScript(): Promise<RazorpayConstructor> {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return Promise.reject(
      new Error("Razorpay Checkout requires a browser environment.")
    );
  }

  if (window.Razorpay) {
    return Promise.resolve(window.Razorpay);
  }

  if (!razorpayLoadPromise) {
    razorpayLoadPromise = new Promise<RazorpayConstructor>(
      (resolve, reject) => {
        const existingScript = document.querySelector<HTMLScriptElement>(
          `script[src="${RAZORPAY_CHECKOUT_SCRIPT_URL}"]`
        );

        const handleLoad = () => {
          if (window.Razorpay) {
            resolve(window.Razorpay);
          } else {
            razorpayLoadPromise = null;
            reject(
              new Error(
                "Razorpay SDK loaded, but window.Razorpay is unavailable."
              )
            );
          }
        };

        const handleError = () => {
          razorpayLoadPromise = null;
          reject(
            new Error(
              "Unable to load Razorpay Checkout. Check your connection or content blocker."
            )
          );
        };

        if (existingScript) {
          if (window.Razorpay) {
            resolve(window.Razorpay);
            return;
          }
          existingScript.addEventListener("load", handleLoad, { once: true });
          existingScript.addEventListener("error", handleError, { once: true });
          return;
        }

        const script = document.createElement("script");
        script.async = true;
        try {
          script.src = toTrustedScriptUrl(
            RAZORPAY_CHECKOUT_SCRIPT_URL
          ) as string;
        } catch (err) {
          razorpayLoadPromise = null;
          reject(
            err instanceof Error
              ? err
              : new Error("Blocked untrusted Razorpay script URL.")
          );
          return;
        }
        script.addEventListener("load", handleLoad, { once: true });
        script.addEventListener("error", handleError, { once: true });
        document.head.appendChild(script);
      }
    );
  }

  return razorpayLoadPromise;
}

export function resetRazorpayLoaderForTests(): void {
  cachedDefaultPolicy = null;
  razorpayLoadPromise = null;
}
