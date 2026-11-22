import type { SyntheticEvent } from "react";
import { useCallback, useEffect, useRef } from "react";

/**
 * The shared WCAG 2.1 modal-dialog behaviour for the two full-screen overlays
 * (Story 1.7). A native `<dialog>` opened with `showModal()` supplies the
 * focus trap, inert background and Escape handling; this hook adds the parts
 * the platform leaves to us: restoring the exact scroll position and focus
 * when the overlay closes.
 */
export function useModalDialog(onClose: () => void) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const previousFocus = useRef<HTMLElement | null>(null);
  const scrollY = useRef(0);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    previousFocus.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    scrollY.current = window.scrollY;

    const root = document.documentElement;
    const previousOverflow = root.style.overflow;
    root.style.overflow = "hidden";
    if (!dialog.open) dialog.showModal();

    return () => {
      root.style.overflow = previousOverflow;
      window.scrollTo(0, scrollY.current);
      previousFocus.current?.focus();
    };
  }, []);

  const handleCancel = useCallback(
    (event: SyntheticEvent<HTMLDialogElement>) => {
      event.preventDefault();
      onClose();
    },
    [onClose],
  );

  return { dialogRef, handleCancel };
}
