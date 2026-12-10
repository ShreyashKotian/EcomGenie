/**
 * Browser-safe Web Storage resolver.
 * Uses native `window.localStorage` in browsers, and falls back gracefully
 * if storage access is restricted (strict privacy mode, SSR, or Node 25+ headless JSDOM).
 */

class FallbackMemoryStorage implements Storage {
  private store = new Map<string, string>();

  get length(): number {
    return this.store.size;
  }

  clear(): void {
    this.store.clear();
  }

  getItem(key: string): string | null {
    return this.store.has(key) ? (this.store.get(key) ?? null) : null;
  }

  key(index: number): string | null {
    return Array.from(this.store.keys())[index] ?? null;
  }

  removeItem(key: string): void {
    this.store.delete(key);
  }

  setItem(key: string, value: string): void {
    this.store.set(key, String(value));
  }
}

const fallbackLocal = new FallbackMemoryStorage();
const fallbackSession = new FallbackMemoryStorage();

export function createMemoryStorage(): Storage {
  return new FallbackMemoryStorage();
}

export function getSafeLocalStorage(): Storage {
  try {
    if (
      typeof window !== "undefined" &&
      window.localStorage &&
      typeof window.localStorage.getItem === "function"
    ) {
      return window.localStorage;
    }
    if (
      typeof document !== "undefined" &&
      document.defaultView?.localStorage &&
      typeof document.defaultView.localStorage.getItem === "function"
    ) {
      return document.defaultView.localStorage;
    }
  } catch {
    // Restricted storage environment (e.g., strict privacy sandbox)
  }
  return fallbackLocal;
}

export function getSafeSessionStorage(): Storage {
  try {
    if (
      typeof window !== "undefined" &&
      window.sessionStorage &&
      typeof window.sessionStorage.getItem === "function"
    ) {
      return window.sessionStorage;
    }
  } catch {
    // Restricted storage environment
  }
  return fallbackSession;
}
