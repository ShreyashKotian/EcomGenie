import { AxiosError, AxiosHeaders, type AxiosAdapter, type AxiosResponse } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  AUTH_BYPASS_PATHS,
  api,
  getCsrfToken,
  isPublicRoute,
  navigation,
} from "../api";
import { useAuthStore } from "../../stores/authStore";

function clearCookies() {
  document.cookie.split(";").forEach((cookie) => {
    const eqPos = cookie.indexOf("=");
    const name = (eqPos > -1 ? cookie.slice(0, eqPos) : cookie).trim();
    if (name) {
      document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/`;
    }
  });
}

function makeResponse<T>(
  config: Parameters<AxiosAdapter>[0],
  status: number,
  data: T
): AxiosResponse<T> {
  return {
    data,
    status,
    statusText: status === 200 ? "OK" : "Error",
    headers: {},
    config,
  };
}

function makeAxiosHttpError<T>(
  config: Parameters<AxiosAdapter>[0],
  status: number,
  data: T
): AxiosError<T> {
  const response = makeResponse(config, status, data);
  return new AxiosError(
    `Request failed with status code ${status}`,
    AxiosError.ERR_BAD_REQUEST,
    config,
    {},
    response
  );
}

describe("src/lib/api.ts — Single-flight 401 refresh mutex & CSRF bootstrap", () => {
  const originalAdapter = api.defaults.adapter;

  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "expired-jwt-token",
      user: {
        id: "11111111-1111-1111-1111-111111111111",
        email: "shopper@example.com",
        username: "shopper",
        phone: "",
        is_staff: false,
      },
      isBootstrapped: true,
    });
    clearCookies();
    window.history.pushState({}, "", "/");
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    vi.restoreAllMocks();
    clearCookies();
  });

  it("exposes exact CONTRACTS.md AUTH_BYPASS_PATHS and withCredentials=true", () => {
    expect(api.defaults.withCredentials).toBe(true);
    expect(AUTH_BYPASS_PATHS).toEqual([
      "/api/auth/token/refresh/",
      "/api/auth/login/",
      "/api/auth/register/",
      "/api/auth/csrf/",
    ]);
  });

  it("serializes 3 parallel 401 responses through a single POST /api/auth/token/refresh/ call", async () => {
    document.cookie = "csrftoken=cookie-csrf-token-123";

    let refreshCallCount = 0;
    const seenRefreshCsrfHeaders: string[] = [];
    const retriedAuthHeaders: Record<string, string | undefined> = {};

    api.defaults.adapter = async (config) => {
      const url = config.url ?? "";
      const headers = AxiosHeaders.from(config.headers);
      const authHeader = headers.get("Authorization")?.toString();

      if (url === "/api/auth/token/refresh/") {
        refreshCallCount += 1;
        seenRefreshCsrfHeaders.push(
          headers.get("X-CSRFToken")?.toString() ?? ""
        );
        // Simulate realistic network latency so all 3 401s await the same in-flight promise
        await new Promise((resolve) => setTimeout(resolve, 25));
        return makeResponse(config, 200, { access: "fresh-rotated-jwt" });
      }

      if (authHeader === "Bearer expired-jwt-token") {
        throw makeAxiosHttpError(config, 401, {
          error: {
            code: "authentication_failed",
            message: "Access token expired.",
            fields: {},
          },
        });
      }

      if (authHeader === "Bearer fresh-rotated-jwt") {
        retriedAuthHeaders[url] = authHeader;
        return makeResponse(config, 200, { endpoint: url, ok: true });
      }

      throw makeAxiosHttpError(config, 500, { error: "Unexpected auth header" });
    };

    const [res1, res2, res3] = await Promise.all([
      api.get<{ endpoint: string; ok: boolean }>("/api/cart/"),
      api.get<{ endpoint: string; ok: boolean }>("/api/orders/"),
      api.get<{ endpoint: string; ok: boolean }>("/api/auth/me/"),
    ]);

    expect(refreshCallCount).toBe(1);
    expect(seenRefreshCsrfHeaders).toEqual(["cookie-csrf-token-123"]);
    expect(useAuthStore.getState().accessToken).toBe("fresh-rotated-jwt");
    expect(res1.data).toEqual({ endpoint: "/api/cart/", ok: true });
    expect(res2.data).toEqual({ endpoint: "/api/orders/", ok: true });
    expect(res3.data).toEqual({ endpoint: "/api/auth/me/", ok: true });
    expect(retriedAuthHeaders).toEqual({
      "/api/cart/": "Bearer fresh-rotated-jwt",
      "/api/orders/": "Bearer fresh-rotated-jwt",
      "/api/auth/me/": "Bearer fresh-rotated-jwt",
    });
  });

  it("bootstraps CSRF via GET /api/auth/csrf/ -> data.csrf_token when csrftoken cookie is absent", async () => {
    let csrfEndpointHits = 0;

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/auth/csrf/") {
        csrfEndpointHits += 1;
        return makeResponse(config, 200, {
          csrf_token: "bootstrapped-csrf-999",
        });
      }
      throw makeAxiosHttpError(config, 404, {});
    };

    const token = await getCsrfToken();
    expect(token).toBe("bootstrapped-csrf-999");
    expect(csrfEndpointHits).toBe(1);
  });

  it("does NOT trigger token refresh on AUTH_BYPASS_PATHS 401 responses", async () => {
    let refreshHits = 0;

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/auth/token/refresh/") {
        refreshHits += 1;
        return makeResponse(config, 200, { access: "should-not-happen" });
      }
      if (config.url === "/api/auth/login/") {
        throw makeAxiosHttpError(config, 401, {
          error: {
            code: "authentication_failed",
            message: "Invalid credentials.",
            fields: {},
          },
        });
      }
      throw makeAxiosHttpError(config, 404, {});
    };

    await expect(
      api.post("/api/auth/login/", {
        email: "wrong@example.com",
        password: "bad",
      })
    ).rejects.toThrow();

    expect(refreshHits).toBe(0);
  });

  it("clears auth and redirects to /login ONLY when refresh fails on a protected route", async () => {
    document.cookie = "csrftoken=csrf-abc";
    const redirectSpy = vi
      .spyOn(navigation, "redirectToLogin")
      .mockImplementation(() => {});

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/auth/token/refresh/") {
        throw makeAxiosHttpError(config, 401, {
          error: {
            code: "authentication_failed",
            message: "Refresh token expired.",
            fields: {},
          },
        });
      }
      throw makeAxiosHttpError(config, 401, {
        error: {
          code: "authentication_failed",
          message: "Access token expired.",
          fields: {},
        },
      });
    };

    // 1. Public route (/shop) -> clears memory auth without redirecting
    window.history.pushState({}, "", "/shop");
    await expect(api.get("/api/cart/")).rejects.toThrow();
    expect(useAuthStore.getState().accessToken).toBeNull();
    expect(redirectSpy).not.toHaveBeenCalled();

    // 2. Protected route (/orders) -> clears memory auth AND redirects to /login
    useAuthStore.getState().setAccessToken("expired-again");
    window.history.pushState({}, "", "/orders");
    await expect(api.get("/api/orders/")).rejects.toThrow();
    expect(useAuthStore.getState().accessToken).toBeNull();
    expect(redirectSpy).toHaveBeenCalledTimes(1);

    expect(isPublicRoute("/")).toBe(true);
    expect(isPublicRoute("/shop")).toBe(true);
    expect(isPublicRoute("/product/cotton-shirt")).toBe(true);
    expect(isPublicRoute("/cart")).toBe(true);
    expect(isPublicRoute("/checkout")).toBe(false);
    expect(isPublicRoute("/orders")).toBe(false);
  });
});
