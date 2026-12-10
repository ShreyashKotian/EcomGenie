import { useCallback, useRef, type CompositionEvent, type KeyboardEvent } from "react";

/**
 * IME-safe Enter key guard following Modern Web Guidance:
 * Blocks Enter submission when `e.nativeEvent.isComposing`, `e.keyCode === 229`,
 * or within `< 50ms` after `compositionend` (Safari/WebKit ordering quirk).
 */
export function isImeComposingEnter<T extends HTMLElement>(
  event: KeyboardEvent<T>,
  lastCompositionEndMs: number,
  nowMs: number = Date.now()
): boolean {
  const legacyKeyCode = (event.nativeEvent as globalThis.KeyboardEvent).keyCode ?? event.keyCode;
  if (event.nativeEvent.isComposing || legacyKeyCode === 229) {
    return true;
  }
  if (lastCompositionEndMs > 0 && nowMs - lastCompositionEndMs < 50) {
    return true;
  }
  return false;
}

export function useImeSafeEnter<T extends HTMLElement>(
  onSafeEnter: (event: KeyboardEvent<T>) => void
) {
  const lastCompositionEndRef = useRef<number>(0);

  const onCompositionEnd = useCallback((_event: CompositionEvent<T>) => {
    lastCompositionEndRef.current = Date.now();
  }, []);

  const onKeyDown = useCallback(
    (event: KeyboardEvent<T>) => {
      if (event.key !== "Enter") return;
      if (isImeComposingEnter(event, lastCompositionEndRef.current)) {
        event.preventDefault();
        return;
      }
      onSafeEnter(event);
    },
    [onSafeEnter]
  );

  return { onCompositionEnd, onKeyDown };
}
