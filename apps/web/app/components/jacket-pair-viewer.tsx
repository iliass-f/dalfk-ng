import { Seal } from "@dalfk/ui";
import { useCallback, useId, useRef, useState } from "react";

import type { JacketShot } from "~/lib/listing-types";
import { toArabicDigits } from "~/lib/format";
import { bookPageStrings } from "./book-page-view.strings";
import { useModalDialog } from "./use-modal-dialog";

export interface JacketPairViewerProps {
  shots: JacketShot[];
  initialIndex?: number;
  title: string;
  onClose: () => void;
}

const shotLabel = (shot: JacketShot): string =>
  shot.kind === "back"
    ? bookPageStrings.jacketBack
    : bookPageStrings.jacketFront;

const clamp = (value: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, value));

/**
 * The full-screen jacket viewer (Story 1.7).
 *
 * A native modal `<dialog>` gives the WCAG dialog pattern for free — focus
 * trap, inert background, Escape — while the component owns the parts the
 * platform does not: scroll-position/focus restoration, swipe between shots,
 * pinch/button zoom, the Arabic-Indic counter, and a fixed-aspect failure
 * state so a missing image never shifts the layout.
 */
export function JacketPairViewer({
  shots,
  initialIndex = 0,
  title,
  onClose,
}: JacketPairViewerProps) {
  const trackRef = useRef<HTMLDivElement>(null);
  const pinch = useRef<{ distance: number; scale: number } | null>(null);
  const headingId = useId();
  const { dialogRef, handleCancel } = useModalDialog(onClose);

  const [index, setIndex] = useState(() =>
    clamp(initialIndex, 0, Math.max(0, shots.length - 1)),
  );
  const [scale, setScale] = useState(1);
  const [failed, setFailed] = useState<ReadonlySet<number>>(() => new Set());

  const close = useCallback(() => {
    onClose();
  }, [onClose]);

  const goTo = useCallback(
    (next: number) => {
      if (shots.length === 0) return;
      const target = clamp(next, 0, shots.length - 1);
      const track = trackRef.current;
      if (track) {
        // RTL: next lives to the left, so scrollLeft decreases from 0.
        track.scrollTo({ left: -target * track.clientWidth, behavior: "smooth" });
      }
      setIndex(target);
      setScale(1);
    },
    [shots.length],
  );

  const handleScroll = useCallback(() => {
    const track = trackRef.current;
    if (!track) return;
    const next = Math.round(Math.abs(track.scrollLeft) / Math.max(1, track.clientWidth));
    setIndex(clamp(next, 0, Math.max(0, shots.length - 1)));
  }, [shots.length]);

  const startPinch = useCallback(
    (event: React.TouchEvent) => {
      if (event.touches.length !== 2) return;
      const [a, b] = [event.touches[0], event.touches[1]];
      pinch.current = {
        distance: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY),
        scale,
      };
    },
    [scale],
  );

  const movePinch = useCallback((event: React.TouchEvent) => {
    if (event.touches.length !== 2 || !pinch.current) return;
    const [a, b] = [event.touches[0], event.touches[1]];
    const distance = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
    if (pinch.current.distance <= 0) return;
    setScale(clamp((distance / pinch.current.distance) * pinch.current.scale, 1, 3));
  }, []);

  const endPinch = useCallback(() => {
    pinch.current = null;
  }, []);

  const onKeyDown = useCallback(
    (event: React.KeyboardEvent<HTMLDialogElement>) => {
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        goTo(index + 1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        goTo(index - 1);
      }
    },
    [goTo, index],
  );

  const markFailed = useCallback((position: number) => {
    setFailed((current) => new Set(current).add(position));
  }, []);

  const current = index + 1;
  const counter = bookPageStrings.jacketCounter(
    toArabicDigits(current),
    toArabicDigits(shots.length),
  );

  return (
    <dialog
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby={headingId}
      onCancel={handleCancel}
      onKeyDown={onKeyDown}
      className="m-0 h-dvh max-h-none w-screen max-w-none bg-ink p-0 text-paper backdrop:bg-ink"
    >
      <div className="flex h-full flex-col">
        <header className="flex items-center gap-3 border-b border-ink-faint px-4 py-3">
          <h2 id={headingId} className="font-naskh text-h2 font-bold">
            {bookPageStrings.jacketDialogLabel}
          </h2>
          <p
            className="ms-auto font-sans-ar text-meta text-paper"
            aria-label={bookPageStrings.jacketCounterAria(
              toArabicDigits(current),
              toArabicDigits(shots.length),
            )}
          >
            {counter}
          </p>
          <button
            type="button"
            onClick={close}
            className="min-h-11 border border-ink-faint px-3 font-sans-ar text-label text-paper hover:border-paper focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-paper"
          >
            {bookPageStrings.jacketClose}
          </button>
        </header>

        <div
          ref={trackRef}
          onScroll={handleScroll}
          onTouchStart={startPinch}
          onTouchMove={movePinch}
          onTouchEnd={endPinch}
          className="flex min-h-0 flex-1 snap-x snap-mandatory overflow-x-auto overflow-y-hidden"
          style={{ touchAction: scale > 1 ? "none" : "pan-x pinch-zoom" }}
        >
          {shots.map((shot, position) => (
            <div
              key={`${shot.kind}-${shot.url}`}
              className="flex w-full shrink-0 snap-center items-center justify-center p-4"
            >
              <div className="relative aspect-[2/3] max-h-full w-auto max-w-full overflow-hidden">
                {failed.has(position) ? (
                  <div
                    role="img"
                    aria-label={bookPageStrings.jacketImageFailed}
                    className="flex size-full items-center justify-center border border-ink-faint"
                  >
                    <Seal size={64} />
                  </div>
                ) : (
                  <img
                    src={shot.url}
                    alt={`${title} — ${shotLabel(shot)}`}
                    width={1024}
                    height={1536}
                    draggable={false}
                    onError={() => markFailed(position)}
                    className="size-full object-contain transition-transform duration-150 motion-reduce:transition-none"
                    style={{ transform: `scale(${scale})` }}
                  />
                )}
              </div>
            </div>
          ))}
        </div>

        <footer className="flex flex-wrap items-center justify-center gap-2 border-t border-ink-faint px-4 py-3">
          <button
            type="button"
            onClick={() => goTo(index - 1)}
            disabled={index <= 0}
            className="min-h-11 border border-ink-faint px-3 font-sans-ar text-label text-paper disabled:opacity-40 hover:border-paper"
          >
            {bookPageStrings.jacketPrevious}
          </button>
          <button
            type="button"
            onClick={() => goTo(index + 1)}
            disabled={index >= shots.length - 1}
            className="min-h-11 border border-ink-faint px-3 font-sans-ar text-label text-paper disabled:opacity-40 hover:border-paper"
          >
            {bookPageStrings.jacketNext}
          </button>
          <span className="mx-2 h-6 border-s border-ink-faint" aria-hidden="true" />
          <button
            type="button"
            onClick={() => setScale((value) => clamp(value - 0.5, 1, 3))}
            disabled={scale <= 1}
            aria-label={bookPageStrings.jacketZoomOut}
            className="min-h-11 min-w-11 border border-ink-faint font-sans-ar text-label text-paper disabled:opacity-40 hover:border-paper"
          >
            −
          </button>
          <button
            type="button"
            onClick={() => setScale((value) => clamp(value + 0.5, 1, 3))}
            disabled={scale >= 3}
            aria-label={bookPageStrings.jacketZoomIn}
            className="min-h-11 min-w-11 border border-ink-faint font-sans-ar text-label text-paper disabled:opacity-40 hover:border-paper"
          >
            +
          </button>
          <button
            type="button"
            onClick={() => setScale(1)}
            disabled={scale === 1}
            aria-label={bookPageStrings.jacketZoomReset}
            className="min-h-11 border border-ink-faint px-3 font-sans-ar text-label text-paper disabled:opacity-40 hover:border-paper"
          >
            1×
          </button>
        </footer>
      </div>
    </dialog>
  );
}
