import axios, { AxiosHeaders, type InternalAxiosRequestConfig } from "axios";
import { useAuthStore } from "../stores/authStore";
import type {
  ApiErrorEnvelope,
  CsrfResponseDTO,
  TokenRefreshResponseDTO,
  UserDTO,
} from "../types/api";

export const API_BASE: string = import.meta.env.VITE_API_URL ?? "";

export const AUTH_BYPASS_PATHS = [
  "/api/auth/token/refresh/",
  "/api/auth/login/",
  "/api/auth/register/",
  "/api/auth/csrf/",
] as const;

export const PUBLIC_ROUTE_PREFIXES = [
  "/",
  "/shop",
  "/product/",
  "/about",
  "/contact",
  "/policies/",
  "/cart",
  "/login",
  "/register",
] as const;

interface RetryableAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export function isAuthBypassPath(url: string | undefined): boolean {
  if (!url) return false;
  return AUTH_BYPASS_PATHS.some((bypassPath) => url.includes(bypassPath));
}

export function isPublicRoute(pathname: string): boolean {
  return PUBLIC_ROUTE_PREFIXES.some((prefix) => {
    if (prefix === "/") {
      return pathname === "/";
    }
    if (prefix.endsWith("/")) {
      return pathname.startsWith(prefix);
    }
    return pathname === prefix || pathname.startsWith(`${prefix}/`);
  });
}

export const navigation = {
  redirectToLogin(): void {
    if (typeof window !== "undefined") {
      window.location.assign("/login");
    }
  },
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,
});

export async function getCsrfToken(): Promise<string> {
  if (typeof document !== "undefined" && document.cookie) {
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (match && match[1]) {
      return decodeURIComponent(match[1]);
    }
  }
  const { data } = await api.get<CsrfResponseDTO>("/api/auth/csrf/", {
    withCredentials: true,
  });
  return data.csrf_token;
}

let refreshPromise: Promise<string> | null = null;

/**
 * Single-flight JWT refresh mutex shared across all parallel 401 Axios responses
 * (and future SSE fetch streams) so rotating blacklisted refresh cookies never race.
 */
export async function refreshAccessToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const csrfToken = await getCsrfToken();
      const { data } = await api.post<TokenRefreshResponseDTO>(
        "/api/auth/token/refresh/",
        {},
        {
          withCredentials: true,
          headers: {
            "X-CSRFToken": csrfToken,
          },
        }
      );
      useAuthStore.getState().setAccessToken(data.access);
      return data.access;
    })().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

let bootstrapPromise: Promise<void> | null = null;

/**
 * Single-flight silent auth bootstrap for reloads (public or protected routes).
 * Uses refresh cookie + CSRF without redirecting public routes on 401.
 */
export async function bootstrapAuthSession(): Promise<void> {
  const { accessToken, isBootstrapped } = useAuthStore.getState();
  if (accessToken || isBootstrapped) {
    return;
  }
  if (!bootstrapPromise) {
    bootstrapPromise = (async () => {
      try {
        await refreshAccessToken();
        const { data: user } = await api.get<UserDTO>("/api/auth/me/");
        useAuthStore.getState().setUser(user);
      } catch {
        useAuthStore.getState().clearAuth();
      } finally {
        useAuthStore.getState().setBootstrapped(true);
      }
    })().finally(() => {
      bootstrapPromise = null;
    });
  }
  return bootstrapPromise;
}

api.interceptors.request.use((config) => {
  if (!isAuthBypassPath(config.url)) {
    const token = useAuthStore.getState().accessToken;
    if (token) {
      const headers = AxiosHeaders.from(config.headers);
      headers.set("Authorization", `Bearer ${token}`);
      config.headers = headers;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: unknown) => {
    if (!axios.isAxiosError(error)) {
      return Promise.reject(error);
    }
    const original = error.config as RetryableAxiosRequestConfig | undefined;
    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      !isAuthBypassPath(original.url)
    ) {
      original._retry = true;
      try {
        const newToken = await refreshAccessToken();
        const headers = AxiosHeaders.from(original.headers);
        headers.set("Authorization", `Bearer ${newToken}`);
        original.headers = headers;
        return api(original);
      } catch (refreshErr) {
        useAuthStore.getState().clearAuth();
        const currentPath =
          typeof window !== "undefined" ? window.location.pathname : "/";
        if (!isPublicRoute(currentPath)) {
          navigation.redirectToLogin();
        }
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

export interface NormalizedApiError {
  code: string;
  message: string;
  fields: Record<string, string[]>;
  status?: number;
}

export function extractApiError(
  err: unknown,
  fallbackMessage = "Something went wrong. Please try again."
): NormalizedApiError {
  if (axios.isAxiosError(err)) {
    const status = err.response?.status;
    const data = err.response?.data as Partial<ApiErrorEnvelope> | undefined;
    if (data?.error && typeof data.error.message === "string") {
      return {
        code: data.error.code ?? "api_error",
        message: data.error.message,
        fields: data.error.fields ?? {},
        status,
      };
    }
    return {
      code: "network_error",
      message: fallbackMessage,
      fields: {},
      status,
    };
  }
  if (err instanceof Error && err.message) {
    return {
      code: "client_error",
      message: err.message,
      fields: {},
    };
  }
  return {
    code: "unknown_error",
    message: fallbackMessage,
    fields: {},
  };
}
