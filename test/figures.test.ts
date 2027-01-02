// A figure is a picture, and its words stand in boxes that were measured with one font. Whatever fonts a system has, they are whole.
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { chromium, type Browser, type CDPSession, type Page } from "playwright-core";
import { lettered } from "../server/modules/content/lettering.ts";
import { findBrowser, startDesk, type Desk } from "./lib/desk.ts";
import { homeWith, material } from "./lib/material.ts";

const FAMILY = `"Instrument Sans Variable","Instrument Sans",ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif`;
/** A box of words, as the program makes it that drew most of them: exactly as wide as they were with its font. */
const label = (y: number, width: number, words: string) =>
  `<g class="node"><rect x="20" y="${y}" width="${width + 30}" height="38" fill="#eef0fb" stroke="#5b5fc7"/><foreignObject x="35" y="${y + 8}" width="${width}" height="22.5"><div xmlns="http://www.w3.org/1999/xhtml" style="display:table-cell;white-space:nowrap;line-height:1.5;text-align:center"><span><p>${words}</p></span></div></foreignObject></g>`;
const boxes = `<svg xmlns="http://www.w3.org/2000/svg" id="fig-l" width="100%" viewBox="0 0 260 230" role="img"><rect width="260" height="230" fill="#ffffff"/><style>#fig-l{font-family:${FAMILY};font-size:15px;fill:#1b2032;}#fig-l p{margin:0;}#fig-l .label{font-family:${FAMILY};}</style>${[
  label(10, 100.8125, "Lamp 10110110"),
  label(60, 100.0625, "11 × 16 + 6 = 182"),
  label(110, 180.8125, "Two lamps make four rows"),
  label(160, 105.65625, "<b>To AV</b> and back"),
].join("")}</svg>`;
const lines = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 190" font-family="Helvetica, Arial, sans-serif" font-size="14"><title>Lamps, &amp; what they say</title><rect width="100%" height="100%" fill="#ffffff"/>
<text x="20" y="30" font-weight="bold">Lamps &lt; 8, rows ≈ 2⁸</text>
<text x="20" y="60" font-style="italic">f(n) ≤ ⌊n/2⌋ → Σ aᵢ²</text>
<text x="20" y="90" font-family='Menlo, Consolas, "DejaVu Sans Mono", monospace'>lamp[3] = <tspan font-weight="700">0x1f</tspan></text>
<text x="20" y="120" style="font-family: &quot;Instrument Sans Variable&quot;, &quot;Instrument Sans&quot;, sans-serif; font-weight: 400">A row &#8594; a <tspan font-style="italic">number</tspan></text>
<text x="20" y="150" font-family="sans-serif">∀ lamps ∃ a button</text>
</svg>`;

let d: Desk;
let browser: Browser;
let page: Page;
let cdp: CDPSession;
before(async () => {
  const from = material();
  const dir = join(from.courses.path, "courses/computer-systems/assets");
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "boxes.svg"), boxes);
  writeFileSync(join(dir, "lines.svg"), lines);
  d = await startDesk({ home: homeWith(from) });
  browser = await chromium.launch({
    executablePath: findBrowser(),
    headless: false,
    args: ["--headless=new", "--no-sandbox"],
  });
  page = await browser.newPage({ viewport: { width: 560, height: 500 } });
  await page.goto(`${d.base}/?key=${d.key}`); // from here on the browser may ask
  cdp = await page.context().newCDPSession(page);
  for (const part of ["DOM", "CSS"]) await cdp.send(`${part}.enable` as "DOM.enable");
});
after(async () => {
  await browser?.close();
  await d?.stop();
});

/** Every piece of text with the fonts that it was really drawn with. Those that did not come along have the name of their own. */
async function drawnWith() {
  const { root } = await cdp.send("DOM.getDocument", { depth: -1 });
  const out: { text: string; own: boolean }[] = [];
  const walk = async (n: (typeof root & { children?: (typeof root)[] }) | undefined): Promise<void> => {
    if (!n || /^(style|title)$/i.test(n.nodeName)) return;
    const text = (n.children ?? []).filter((x) => x.nodeType === 3 && x.nodeValue.trim()).map((x) => x.nodeValue);
    if (text.length) {
      const { fonts } = await cdp.send("CSS.getPlatformFontsForNode", { nodeId: n.nodeId });
      out.push({ text: text.join("…"), own: fonts.length > 0 && fonts.every((f) => f.isCustomFont) });
    }
    for (const c of n.children ?? []) await walk(c);
  };
  await walk(root);
  return out;
}

for (const theme of ["", "?theme=dark"])
  test(`every word of a figure is whole, whatever fonts there are ${theme && "(dark)"}`, async () => {
    await page.goto(`${d.base}/api/figure/computer-systems/boxes.svg${theme}`);
    const over = await page.evaluate(async () => {
      await document.fonts.ready;
      return [...document.querySelectorAll("foreignObject")].map((o) => {
        const r = document.createRange();
        r.selectNodeContents(o);
        const k = (document.documentElement as unknown as SVGSVGElement).getScreenCTM()!.a;
        return [o.textContent, (r.getBoundingClientRect().right - o.getBoundingClientRect().right) / k] as const;
      });
    });
    assert.equal(over.length, 4);
    // The bold words were measured with a part of the font that lies between its two weights here.
    for (const [words, by] of over) assert.ok(Math.abs(by) < 0.6, `${words} ends ${by} beside its box`);
    for (const x of await drawnWith()) assert.ok(x.own, `${x.text} has a font of this system`);
  });

test("signs, slanted letters, code and a generic name: all of it comes along", async () => {
  await page.goto(`${d.base}/api/figure/computer-systems/lines.svg`);
  await page.evaluate(() => document.fonts.ready);
  const all = await drawnWith();
  assert.equal(all.length, 7, JSON.stringify(all));
  for (const x of all) assert.ok(x.own, `${x.text} has a font of this system`);
});

test("as a picture in a page it looks the same, from the first moment", async () => {
  const at = `${d.base}/api/figure/computer-systems/boxes.svg`;
  await page.goto(d.base);
  await page.setContent(`<body style="margin:0;background:#fff"><img src="${at}" width="520" height="460">`);
  await page.evaluate(() => document.querySelector("img")!.decode());
  const clip = { x: 0, y: 0, width: 520, height: 460 };
  const picture = await page.screenshot({ clip });
  const svg = await (await fetch(at, { headers: { Authorization: "Bearer " + d.key } })).text();
  await page.setContent(
    `<body style="margin:0;background:#fff">${svg.replace('width="100%"', 'width="520" height="460" style="display:block"')}`,
  );
  await page.evaluate(() => document.fonts.ready);
  assert.ok(picture.equals(await page.screenshot({ clip })), "the picture has other letters than the drawing");
});

test("a figure with its font is smaller on its way than it lies on the disk", async () => {
  const r = await fetch(`${d.base}/api/figure/computer-systems/lines.svg`, {
    headers: { Authorization: "Bearer " + d.key, "Accept-Encoding": "br" },
  });
  assert.equal(r.headers.get("content-encoding"), "br");
  assert.match(r.headers.get("content-security-policy")!, /font-src data:/);
  const carried = lettered(boxes).length - boxes.length;
  assert.ok(carried < 9000, `${carried} signs of font for five words`);
});

test("what has no words stays as it is, and what nobody has is left to the system", () => {
  const plain = `<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h9"/><title>Words that are not shown</title></svg>`;
  assert.equal(lettered(plain), plain);
  const cat = lettered(`<svg xmlns="http://www.w3.org/2000/svg"><text>猫 and cat</text></svg>`);
  assert.match(cat, /^<svg [^>]*font-family="fig-sans,fig-signs,sans-serif"><style>/);
  assert.match(cat, /<text>猫 and cat<\/text>/);
  // One that is broken is still sent, as it was.
  for (const odd of ["", "<svg", "<svg><text>A", "no drawing at all", "<svg><text>&#x110000;&#xzz;&nope;</text></svg>"])
    assert.equal(typeof lettered(odd), "string", odd);
});
