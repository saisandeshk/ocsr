// Whether the words of every figure are whole and stay where they were drawn: in the picture, in their box, and off each other. Each
// one is drawn as the desk sends it, and measured twice: with two fonts in the place of whatever it does not carry itself.
//
//   node test/tools/figures.ts COURSES [--as-drawn] [--font FILE.ttf] [--only TEXT] [--out FILE.json]
//
// COURSES is a folder whose folders have assets/*.svg. --as-drawn leaves the figures without their font, which is how it was before
// they carried one. --font is the other font (on Windows that is Segoe UI, and Selawik is as wide). `--skip a,b` leaves courses out.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "playwright-core";
import { lettered } from "../../server/modules/content/lettering.ts";
import { findBrowser } from "../lib/desk.ts";

const words = process.argv.slice(2);
const option = (name: string) => (words.includes(name) ? words[words.indexOf(name) + 1] : "");
const skip = option("--skip").split(",");
const other = option("--font");
const all = readdirSync(words[0])
  .filter((c) => !skip.includes(c))
  .flatMap((c) => {
    try {
      const dir = join(words[0], c, "assets");
      return readdirSync(dir).flatMap((f) => (f.endsWith(".svg") ? [{ name: `${c}/${f}`, file: join(dir, f) }] : []));
    } catch {
      return [];
    }
  })
  .filter((f) => f.name.includes(option("--only")));

export type Fault = {
  kind: "cut" | "over" | "out" | "touch" | "into";
  by: number;
  text: string;
  other?: string;
  at: number[];
};
/** Runs in the page: draws one figure, and says what is wrong with its words. */
async function look({ svg, fonts }: { svg: string; fonts: string[] }): Promise<Fault[]> {
  const f = document.createElement("iframe");
  f.style.cssText = "width:1400px;height:900px;border:0";
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  f.src = url;
  await new Promise((r) => ((f.onload = r), document.body.append(f)));
  const d = f.contentDocument!;
  const root = d.documentElement as unknown as SVGSVGElement;
  const found = new Map<string, Fault>();
  const style = d.createElementNS("http://www.w3.org/2000/svg", "style");
  root.append(style);
  for (const font of fonts) {
    style.textContent = `@font-face{font-family:away;src:${font}}`;
    root.getBoundingClientRect();
    await d.fonts.ready;
    const m = root.getScreenCTM()!;
    const k = m.a;
    type Box = { l: number; t: number; r: number; b: number };
    const box = (r: DOMRect): Box => ({
      l: (r.left - m.e) / k,
      t: (r.top - m.f) / k,
      r: (r.right - m.e) / k,
      b: (r.bottom - m.f) / k,
    });
    const view = root.viewBox.baseVal;
    const fault = (kind: Fault["kind"], by: number, text: string, b: Box, other?: string) => {
      const key = [kind, text, other, Math.round(b.l / 4), Math.round(b.t / 4)].join("|");
      if (!(found.get(key)!?.by >= by))
        found.set(key, { kind, by: +by.toFixed(1), text, other, at: [b.l, b.t, b.r - b.l, b.b - b.t].map(Math.round) });
    };
    // The lines of words, as large as their letters: a line box has room above and below.
    const lines: (Box & { text: string; of: Element; size: number })[] = [];
    const w = d.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode() as Text | null);) {
      const e = n.parentElement!;
      if (!n.data.trim() || e.closest("style, title, desc, metadata, script, defs")) continue;
      const s = d.defaultView!.getComputedStyle(e);
      if (s.visibility === "hidden" || s.display === "none" || +s.opacity === 0) continue;
      const g = d.createRange();
      g.selectNodeContents(n);
      const turned = (e as unknown as SVGGraphicsElement).getScreenCTM?.();
      if (turned && Math.abs(turned.b) > 0.01 && Math.abs(turned.a) > 0.01) continue; // at a slant: its box says nothing
      const upright = !!turned && Math.abs(turned.a) <= 0.01;
      const text = n.data.trim().replace(/\s+/g, " ").slice(0, 70);
      const rows: Box[] = [];
      for (const r of g.getClientRects()) {
        const b = box(r);
        const row = rows.find((x) => Math.abs(x.t - b.t) < 2 && !upright);
        if (row) ((row.l = Math.min(row.l, b.l)), (row.r = Math.max(row.r, b.r)));
        else if (r.width > 0) rows.push(b);
      }
      for (const b of rows) {
        const [x, y] = [b.r - b.l, b.b - b.t];
        lines.push(
          upright
            ? { ...b, l: b.l + x * 0.2, r: b.r - x * 0.2, text, of: e, size: x }
            : { ...b, t: b.t + y * 0.2, b: b.b - y * 0.2, text, of: e, size: y },
        );
      }
    }
    for (const o of d.querySelectorAll("foreignObject")) {
      if (!+o.getAttribute("width")! || !o.textContent!.trim()) continue;
      const g = d.createRange();
      g.selectNodeContents(o);
      const [r, q] = [g.getBoundingClientRect(), o.getBoundingClientRect()].map(box);
      const by = Math.max(r.r - q.r, q.l - r.l, r.b - q.b - 1);
      const hidden = d.defaultView!.getComputedStyle(o).overflow !== "visible";
      if (by > (hidden ? 1 : 3)) fault("cut", by, o.textContent!.trim().replace(/\s+/g, " ").slice(0, 70), r);
    }
    const boxes: Box[] = [];
    for (const e of d.querySelectorAll<SVGGraphicsElement>("rect, circle, ellipse")) {
      if (e.closest("defs, marker, clipPath, mask, pattern, symbol")) continue;
      const s = d.defaultView!.getComputedStyle(e);
      const clear = (c: string) => c === "none" || c === "transparent" || /, 0\)$/.test(c);
      if ((clear(s.fill) || +s.fillOpacity === 0) && (clear(s.stroke) || !parseFloat(s.strokeWidth))) continue;
      const b = box(e.getBoundingClientRect());
      if (b.r - b.l < view.width * 0.96 && b.r - b.l > 2 && b.b - b.t > 2) boxes.push(b);
    }
    for (const [i, a] of lines.entries()) {
      const out = Math.max(view.x - a.l, a.r - view.x - view.width, view.y - a.t, a.b - view.y - view.height);
      if (out > 0.5) fault("out", out, a.text, a);
      for (const b of lines.slice(i + 1)) {
        const x = Math.min(a.r, b.r) - Math.max(a.l, b.l);
        const y = Math.min(a.b, b.b) - Math.max(a.t, b.t);
        if (x > 1 && y > Math.min(a.size, b.size) * 0.12) fault("touch", Math.min(x, y), a.text, a, b.text);
      }
      const [x, y] = [(a.l + a.r) / 2, (a.t + a.b) / 2];
      // Its box is the smallest one around its middle.
      const mine = boxes
        .filter((b) => b.l < x && b.r > x && b.t < y && b.b > y && b.b - b.t > (a.b - a.t) * 0.9)
        .sort((p, q) => (p.r - p.l) * (p.b - p.t) - (q.r - q.l) * (q.b - q.t))[0];
      if (mine) {
        const by = Math.max(mine.l - a.l, a.r - mine.r);
        if (by > 0) fault("over", by, a.text, a);
      }
      for (const b of boxes) {
        if (b === mine || (b.l < x && b.r > x && b.t < y && b.b > y)) continue;
        const over = Math.min(Math.min(a.r, b.r) - Math.max(a.l, b.l), Math.min(a.b, b.b) - Math.max(a.t, b.t));
        if (over > 1.5) fault("into", over, a.text, a);
      }
    }
  }
  f.remove();
  URL.revokeObjectURL(url);
  return [...found.values()];
}

const from = Date.now();
const browser = await chromium.launch({
  executablePath: findBrowser(),
  headless: false,
  args: ["--headless=new", "--no-sandbox"],
});
const fonts = ['local("Noto Sans")', ...(other ? ["url(http://figures.test/font)"] : [])];
const faults: Record<string, Fault[]> = {};
const jobs = Array.from({ length: Math.ceil(all.length / 24) }, (_, i) => all.slice(i * 24, i * 24 + 24));
await Promise.all(
  [0, 1, 2, 3].map(async () => {
    const page = await browser.newPage();
    await page.route("http://figures.test/**", (r) =>
      r.request().url().endsWith("/font")
        ? r.fulfill({ body: readFileSync(other), contentType: "font/ttf" })
        : r.fulfill({ body: "<!doctype html>", contentType: "text/html" }),
    );
    await page.goto("http://figures.test/");
    await page.evaluate(`window.look = ${look}`);
    for (let part; (part = jobs.shift());) {
      const given = part.map(({ file }) => {
        const svg = readFileSync(file, "utf8");
        return words.includes("--as-drawn")
          ? svg.replace(/ui-sans-serif,\s*system-ui/g, "away")
          : lettered(svg).replaceAll(",sans-serif", ",away,sans-serif");
      });
      const found = await page.evaluate(
        ({ given, fonts }) => Promise.all(given.map((svg) => (window as any).look({ svg, fonts }) as Promise<Fault[]>)),
        { given, fonts },
      );
      part.forEach((f, i) => found[i].length && (faults[f.name] = found[i]));
    }
  }),
);
await browser.close();
if (option("--out")) writeFileSync(option("--out"), JSON.stringify(faults));
const names = { cut: "cut off", over: "over the edge of their box", out: "out of the picture", touch: "on other words", into: "into another box" }; // prettier-ignore
for (const c of new Set(all.map((f) => f.name.split("/")[0]))) {
  const mine = Object.entries(faults).filter(([name]) => name.startsWith(c + "/"));
  const said = Object.entries(names).flatMap(([kind, name]) => {
    const n = mine.flatMap(([, f]) => f.filter((x) => x.kind === kind));
    const figures = mine.filter(([, f]) => f.some((x) => x.kind === kind)).length;
    return n.length
      ? [`${n.length} ${name} in ${figures} figures, ${n.filter((x) => x.by > 4).length} by more than 4`]
      : [];
  });
  console.log(
    `${c}: ${all.filter((f) => f.name.startsWith(c + "/")).length} figures. ${said.join("; ") || "All words are in their place"}.`,
  );
}
console.log(`${all.length} figures in ${Math.round((Date.now() - from) / 1000)} s`);
