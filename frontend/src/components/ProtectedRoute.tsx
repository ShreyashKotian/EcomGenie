import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router";
import { api, refreshAccessToken } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import type { UserDTO } from "../types/api";

export function ProtectedRoute() {
  const location = useLocation();
  const accessToken = useAuthStore((state) => state.accessToken);
  const isBootstrapped = useAuthStore((state) => state.isBootstrapped);
  const [isChecking, setIsChecking] = useState(
    () => !accessToken && !isBootstrapped
  );

  useEffect(() => {
    if (accessToken || isBootstrapped) {
      setIsChecking(false);
      return;
    }

    let active = true;
    (async () => {
      try {
        await refreshAccessToken();
        const { data: user } = await api.get<UserDTO>("/api/auth/me/");
        if (active) {
          useAuthStore.getState().setUser(user);
        }
      } catch {
        useAuthStore.getState().clearAuth();
      } finally {
        useAuthStore.getState().setBootstrapped(true);
        if (active) {
          setIsChecking(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [accessToken, isBootstrapped]);

  if (accessToken) {
    return <Outlet />;
  }

  if (isChecking) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Verifying your session...
        </div>
      </div>
    );
  }

  const nextTarget = `${location.pathname}${location.search}`;
  return (
    <Navigate
      to={`/login?next=${encodeURIComponent(nextTarget)}`}
      replace
    />
  );
}
