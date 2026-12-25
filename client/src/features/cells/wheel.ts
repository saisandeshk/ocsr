// The editor scrolls by itself and takes every wheel it hears of. A box in it that can still scroll keeps its own.
export function own(box: HTMLElement) {
  const wheel = (e: WheelEvent) => {
    if (e.ctrlKey || e.metaKey) return;
    const [d, at, most] =
      Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey
        ? [e.deltaX || e.deltaY, box.scrollLeft, box.scrollWidth - box.clientWidth]
        : [e.deltaY, box.scrollTop, box.scrollHeight - box.clientHeight];
    if (most > 1 && (d < 0 ? at > 0 : at < most - 1)) e.stopPropagation();
  };
  box.addEventListener("wheel", wheel, { passive: true });
  return () => box.removeEventListener("wheel", wheel);
}
