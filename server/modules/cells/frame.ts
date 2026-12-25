// The page a result gets when it brings scripts of its own. The browser runs it as a stranger's: it reaches neither the
// desk nor its files. It tells the window how high it is, passes on the wheel it has no use for, and asks for the
// library that draws it, which the window has fetched once for all of them.
const CDN = "https://cdn.plot.ly/plotly-2.35.2.min.js"; // for figures saved elsewhere, without a session that has plotly

/** Runs in the frame. */
const inside = String.raw`
const say = (m) => parent.postMessage({ cells: m }, "*");
const colors = () => { try { return JSON.parse(decodeURIComponent(location.hash.slice(1))); } catch { return {}; } };
let high = 0;
const measure = () => {
  const n = Math.ceil(document.body.getBoundingClientRect().height);
  if (n && n !== high) say({ high: (high = n) });
};
addEventListener("DOMContentLoaded", () => new ResizeObserver(measure).observe(document.body));
addEventListener("wheel", (e) => {
  if (e.defaultPrevented || e.ctrlKey) return;
  for (let n = e.target; n && n !== document; n = n.parentNode)
    if (n.scrollHeight > n.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(n).overflowY)) return;
  say({ wheel: [e.deltaX, e.deltaY] });
}, { passive: true });
`;
const plotly = String.raw`
const figure = JSON.parse(document.getElementById("figure").textContent);
const plain = structuredClone(figure.layout?.template?.layout);
const look = () => {
  // Figures nobody gave colors of their own take the page's.
  const c = colors();
  const l = figure.layout?.template?.layout;
  if (!l || !c.ink || plain.paper_bgcolor !== "white") return;
  const axis = { gridcolor: c.line, linecolor: c.line, zerolinecolor: c.more };
  Object.assign(l, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { ...plain.font, color: c.ink },
    modebar: { bgcolor: "rgba(0,0,0,0)", color: c.more, activecolor: c.ink } });
  for (const k of ["xaxis", "yaxis"]) l[k] = { ...plain[k], ...axis };
  for (const k of ["polar", "ternary"]) if (l[k]) l[k] = { ...plain[k], bgcolor: "rgba(0,0,0,0)" };
  if (l.scene) for (const k of ["xaxis", "yaxis", "zaxis"]) l.scene[k] = { ...plain.scene[k], ...axis, backgroundcolor: "rgba(0,0,0,0)" };
};
const draw = () => {
  look();
  const { width, height, ...layout } = figure.layout ?? {};
  Plotly.react("plot", figure.data, { ...layout, ...(width ? { width } : {}), height: height || 440 },
    { responsive: true, displaylogo: false, ...figure.config });
};
let there = false;
const begin = () => {
  if (there || !window.Plotly) return;
  // In a frame that nobody sees yet nothing has a size.
  if (!innerWidth) return void addEventListener("resize", begin, { once: true });
  there = true;
  draw();
  if (figure.frames) Plotly.addFrames("plot", figure.frames);
  addEventListener("hashchange", draw);
};
addEventListener("message", (e) => {
  if (e.source !== parent || typeof e.data?.script !== "string") return;
  (0, eval)(e.data.script);
  begin();
});
say({ needs: "script" });
`;
const fall = `<script>
addEventListener("message", (e) => {
  if (e.source !== parent || e.data?.script !== null || window.Plotly) return;
  const s = document.createElement("script");
  s.src = "${CDN}";
  s.onload = begin;
  s.onerror = () => (document.getElementById("plot").textContent = "Drawing this figure takes the plotly library, which could not be fetched. Run the cell to draw it here.");
  document.head.append(s);
});
</script>`;

export function framed(type: string, body: string): string {
  const figure = type.startsWith("application/");
  return `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>html{overflow-x:auto;overflow-y:hidden}body{margin:0;display:flow-root;font:13px/1.5 Inter,system-ui,sans-serif}</style>
<script>${inside}</script>
${
  figure
    ? `<div id="plot"></div><script type="application/json" id="figure">${body.replace(/</g, "\\u003c")}</script>${fall}<script>${plotly}</script>`
    : body
}`;
}
