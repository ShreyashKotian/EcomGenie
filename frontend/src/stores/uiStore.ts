import { create } from "zustand";

export interface UiState {
  isFilterDrawerOpen: boolean;
  isCartDrawerOpen: boolean;
  openFilterDrawer: () => void;
  closeFilterDrawer: () => void;
  setFilterDrawerOpen: (open: boolean) => void;
  openCartDrawer: () => void;
  closeCartDrawer: () => void;
  setCartDrawerOpen: (open: boolean) => void;
}

export const useUiStore = create<UiState>()((set) => ({
  isFilterDrawerOpen: false,
  isCartDrawerOpen: false,
  openFilterDrawer: () => set({ isFilterDrawerOpen: true }),
  closeFilterDrawer: () => set({ isFilterDrawerOpen: false }),
  setFilterDrawerOpen: (open) => set({ isFilterDrawerOpen: open }),
  openCartDrawer: () => set({ isCartDrawerOpen: true }),
  closeCartDrawer: () => set({ isCartDrawerOpen: false }),
  setCartDrawerOpen: (open) => set({ isCartDrawerOpen: open }),
}));
