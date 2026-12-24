// PDF.js draws on opaque canvases, where the browser smooths text with colored fringes for LCD screens. On a page whose
// colors we change afterwards those fringes turn into noise. A canvas that could be transparent gets plain gray smoothing.
const get = OffscreenCanvas.prototype.getContext as (this: OffscreenCanvas, kind: string, o?: object) => any;
OffscreenCanvas.prototype.getContext = function (this: OffscreenCanvas, kind: string, o?: object) {
  return get.call(this, kind, kind === "2d" ? { ...o, alpha: true } : o);
} as any;
export {};
