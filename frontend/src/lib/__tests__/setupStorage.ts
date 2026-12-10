import { createMemoryStorage } from "../storage";

/**
 * Node 25+ defines an experimental `globalThis.localStorage` getter returning `undefined`
 * when `--localstorage-file` is omitted, preventing Vitest JSDOM from populating `window.localStorage`.
 * Ensure standard Web Storage instances exist in JSDOM test environments.
 */
function ensureTestWebStorage() {
  let hasValidLocal = false;
  try {
    hasValidLocal = Boolean(
      globalThis.localStorage &&
        typeof globalThis.localStorage.getItem === "function"
    );
  } catch {
    hasValidLocal = false;
  }

  if (!hasValidLocal) {
    const local = createMemoryStorage();
    Object.defineProperty(globalThis, "localStorage", {
      value: local,
      configurable: true,
      writable: true,
    });
    if (typeof window !== "undefined") {
      Object.defineProperty(window, "localStorage", {
        value: local,
        configurable: true,
        writable: true,
      });
    }
  }

  let hasValidSession = false;
  try {
    hasValidSession = Boolean(
      globalThis.sessionStorage &&
        typeof globalThis.sessionStorage.getItem === "function"
    );
  } catch {
    hasValidSession = false;
  }

  if (!hasValidSession) {
    const session = createMemoryStorage();
    Object.defineProperty(globalThis, "sessionStorage", {
      value: session,
      configurable: true,
      writable: true,
    });
    if (typeof window !== "undefined") {
      Object.defineProperty(window, "sessionStorage", {
        value: session,
        configurable: true,
        writable: true,
      });
    }
  }
}

ensureTestWebStorage();
