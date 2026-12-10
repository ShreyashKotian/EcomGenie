import { create } from "zustand";
import type { UserDTO } from "../types/api";

export interface AuthState {
  /** Short-lived (10m) access JWT kept strictly in JS memory — NEVER persisted to Web Storage. */
  accessToken: string | null;
  user: UserDTO | null;
  isBootstrapped: boolean;
  setAccessToken: (token: string | null) => void;
  setUser: (user: UserDTO | null) => void;
  setAuth: (token: string, user: UserDTO) => void;
  setBootstrapped: (bootstrapped: boolean) => void;
  clearAuth: () => void;
}

export const useAuthStore = create<AuthState>()((set) => ({
  accessToken: null,
  user: null,
  isBootstrapped: false,
  setAccessToken: (token) => set({ accessToken: token }),
  setUser: (user) => set({ user }),
  setAuth: (token, user) =>
    set({
      accessToken: token,
      user,
      isBootstrapped: true,
    }),
  setBootstrapped: (bootstrapped) => set({ isBootstrapped: bootstrapped }),
  clearAuth: () =>
    set({
      accessToken: null,
      user: null,
    }),
}));
