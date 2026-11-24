import { create } from "zustand";

/**
 * The tray's open/closed state. Deliberately **not** persisted: a reload must
 * never reopen an overlay, and the cart itself is the only stored client state
 * (Story 5.4).
 */
interface CartUiState {
  open: boolean;
  openCart: () => void;
  closeCart: () => void;
}

export const useCartUi = create<CartUiState>((set) => ({
  open: false,
  openCart: () => set({ open: true }),
  closeCart: () => set({ open: false }),
}));
