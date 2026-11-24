import { lazy, Suspense, useEffect, useState } from "react";

import { cartCount, useCartStore } from "./cart-store";
import { useCartUi } from "./cart-ui";
import { CartTrigger } from "./cart-trigger";

/**
 * The cart's lazy boundary: the sheet's code (and only its code) enters the
 * bundle when the tray is first opened (bundle discipline, Story 5.4).
 */
const CartSheet = lazy(() =>
  import("./cart-sheet").then((module) => ({ default: module.CartSheet })),
);

/**
 * The header's cart entrance plus the tray.
 *
 * The persisted tray is read **after first paint** (`skipHydration` in the
 * store): the prerendered header renders identically with no count, then the
 * real count appears and every change is announced politely (NFR-16).
 */
export function CartIndicator() {
  const items = useCartStore((state) => state.items);
  const open = useCartUi((state) => state.open);
  const openCart = useCartUi((state) => state.openCart);
  const closeCart = useCartUi((state) => state.closeCart);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    let alive = true;
    void Promise.resolve(useCartStore.persist.rehydrate())
      .catch(() => undefined)
      .finally(() => {
        if (alive) {
          setHydrated(true);
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  return (
    <>
      <CartTrigger
        count={cartCount(items)}
        hydrated={hydrated}
        onOpen={openCart}
      />
      {open && (
        <Suspense fallback={null}>
          <CartSheet onClose={closeCart} />
        </Suspense>
      )}
    </>
  );
}
