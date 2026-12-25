/** Runs in the page: text that is too faint for its ground (WCAG AA) or cut below, and controls that a screen reader cannot name. */
export function look() {
  const ink = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
  const rgba = (color: string) => {
    ink.clearRect(0, 0, 1, 1);
    ink.fillStyle = color;
    ink.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ink.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = (a: number[], b: number[]) => [0, 1, 2].map((i) => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const light = (c: number[]) =>
    [0.2126, 0.7152, 0.0722].reduce((sum, k, i) => {
      const x = c[i] / 255;
      return sum + k * (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4);
    }, 0);
  const up = function* (e: Element | null) {
    for (; e; e = e.parentElement) yield e;
  };
  const ground = (e: Element) => {
    const layers = [];
    for (const x of up(e)) {
      const c = rgba(getComputedStyle(x).backgroundColor);
      if (c[3]) layers.push(c);
      if (c[3] === 1) break;
    }
    return layers.reduceRight((below, c) => over(c, below), rgba(getComputedStyle(document.body).backgroundColor));
  };
  const top = document.querySelector("dialog[open]") ?? document.body;
  const seen = (e: Element) => {
    const r = e.getBoundingClientRect();
    if (!e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return false;
    return r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
  };
  const place = (e: Element) => [...up(e)].slice(0, 3).map((x) => x.tagName.toLowerCase() + "." + x.classList[0]);
  const found = new Set<string>();
  const words = document.createTreeWalker(top, NodeFilter.SHOW_TEXT);
  while (words.nextNode()) {
    const text = words.currentNode.textContent!.trim();
    const e = words.currentNode.parentElement!;
    // A separator is no text, and what cannot be used now may be faint. The editor's colors are measured from the tokens.
    if (!/\w/.test(text) || !seen(e) || e.closest(".sr, svg, style, .monaco-editor, :disabled")) continue;
    const s = getComputedStyle(e);
    // What hides the end of a long name must not hide the tails of its letters.
    if (/hidden|clip/.test(s.overflowY) && /[gjpqy]/.test(text)) {
      ink.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
      const m = ink.measureText("gjpqy");
      const line = document.createRange();
      line.selectNodeContents(words.currentNode);
      const { top, height } = line.getClientRects()[0] ?? { top: 0, height: 0 };
      const base = top + height / 2 + (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2;
      const room = parseFloat(s.overflowClipMargin) || 0;
      if (base + m.actualBoundingBoxDescent > e.getBoundingClientRect().bottom + room + 0.4)
        found.add(`cut below: “${text.slice(0, 40)}” in ${place(e)}`);
    }
    let shown = s.visibility === "visible" ? 1 : 0;
    for (const x of up(e)) shown *= +getComputedStyle(x).opacity;
    if (shown < 0.05) continue;
    const below = ground(e);
    const [r, g, b, a] = rgba(s.color);
    const [x, y] = [light(over([r, g, b, a * shown], below)), light(below)].sort((p, q) => q - p);
    const ratio = (x + 0.05) / (y + 0.05);
    const large = parseFloat(s.fontSize) >= 24;
    if (ratio < (large ? 2.99 : 4.49)) found.add(`${ratio.toFixed(2)} “${text.slice(0, 40)}” in ${place(e)}`);
  }
  for (const e of top.querySelectorAll<HTMLInputElement>("button, a[href], input, textarea, select, [role=tab]"))
    if (seen(e) && !e.closest("[aria-hidden=true], .monaco-editor") && !e.labels?.length)
      if (!(e.ariaLabel || e.title || e.placeholder || e.innerText?.trim())) found.add(`no name: ${place(e)}`);
  return [...found];
}
