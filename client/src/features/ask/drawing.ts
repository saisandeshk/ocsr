// A picture in an answer. It comes as text, and is on the screen as far as it has come, so that one watches it being drawn. Nothing but
// shapes and words gets through: no script, no style, nothing that is fetched.
import DOMPurify from "dompurify";

const TAGS = "svg g path line polyline polygon rect circle ellipse text tspan title desc".split(" ");
const ATTR =
  "viewBox x y x1 x2 y1 y2 cx cy r rx ry width height d points transform fill fill-opacity stroke stroke-width stroke-dasharray stroke-linecap stroke-linejoin stroke-opacity opacity font-size font-family font-weight font-style text-anchor dominant-baseline letter-spacing dx dy".split(
    " ",
  );
export const DRAW = /^\s*(draw|sketch)\b/i;

/** The picture in a text, and what is said around it. Nothing when there is none. */
export function picture(text: string): { figure: HTMLElement; before: string; after: string } | null {
  const from = text.search(/<svg[\s>]/);
  if (from < 0) return null;
  const end = text.indexOf("</svg>", from);
  // Of one that is still coming, up to the last tag that is complete.
  const raw = end < 0 ? text.slice(from, text.lastIndexOf(">") + 1) : text.slice(from, end + 6);
  const figure = document.createElement("figure");
  figure.className = "drawing";
  figure.append(
    DOMPurify.sanitize(raw, {
      ALLOWED_TAGS: TAGS,
      ALLOWED_ATTR: ATTR,
      ALLOW_DATA_ATTR: false,
      ALLOW_ARIA_ATTR: false,
      RETURN_DOM_FRAGMENT: true,
    }) ?? "",
  );
  const svg = figure.querySelector("svg");
  if (!svg) return { figure, before: text.slice(0, from), after: "" };
  svg.removeAttribute("width");
  svg.removeAttribute("height");
  svg.setAttribute("role", "img");
  for (const el of figure.querySelectorAll("*"))
    for (const a of [...el.attributes]) if (/url\(|javascript:|expression/i.test(a.value)) el.removeAttribute(a.name);
  return { figure, before: text.slice(0, from), after: end < 0 ? "" : text.slice(end + 6) };
}
/** Once it stands: nothing of it may be cut off. Words are often wider than the one who drew it had counted. */
export function settle(figure: HTMLElement) {
  const svg = figure.querySelector("svg");
  const v = svg?.viewBox.baseVal;
  if (!svg || !v?.width) return;
  const b = svg.getBBox();
  const x = Math.min(v.x, b.x - 10);
  const y = Math.min(v.y, b.y - 10);
  const w = Math.max(v.x + v.width, b.x + b.width + 10) - x;
  const h = Math.max(v.y + v.height, b.y + b.height + 10) - y;
  if (w > v.width + 1 || h > v.height + 1)
    svg.setAttribute("viewBox", [x, y, w, h].map((n) => +n.toFixed(1)).join(" "));
}
/** As a file that looks the same everywhere: with its colours written out, on the ground it was drawn on. */
export function standalone(figure: HTMLElement): string {
  const svg = figure.querySelector("svg")!.cloneNode(true) as SVGSVGElement;
  const probe = document.createElement("i");
  figure.append(probe);
  const colour = (value: string) => {
    probe.style.color = value;
    return getComputedStyle(probe).color;
  };
  for (const el of [svg, ...svg.querySelectorAll("*")])
    for (const a of [...el.attributes]) {
      if (/^(fill|stroke)$/.test(a.name) && /var\(|color-mix/.test(a.value)) el.setAttribute(a.name, colour(a.value));
      else if (a.name === "font-family")
        el.setAttribute(a.name, /mono/.test(a.value) ? "JetBrains Mono, monospace" : "Inter, sans-serif");
    }
  const v = svg.viewBox.baseVal;
  const ground = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  for (const [k, n] of Object.entries({
    x: v.x,
    y: v.y,
    width: v.width,
    height: v.height,
    fill: colour("var(--surface)"),
  }))
    ground.setAttribute(k, String(n));
  svg.prepend(ground);
  probe.remove();
  svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  return svg.outerHTML;
}
