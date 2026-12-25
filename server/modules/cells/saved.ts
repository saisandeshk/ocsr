// Results as a notebook file keeps them, and as windows get them.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Call, Output, Ref, Shown, Wrong } from "../../../shared/cells.ts";
import { cache } from "../../config.ts";
import { linesOf, type Saved } from "./notebook.ts";
import { Paper } from "./paper.ts";
import type { Store } from "./store.ts";

/* A figure is drawn twice, for light and dark pages. The file gets the light one, as everywhere; the other waits here
   under the light one's name, for when the notebook is opened again. */
const DARK = join(cache, "cells", "dark");
const MOST = 1500;
const nameOf = (light: Buffer) => join(DARK, createHash("sha1").update(light).digest("hex") + ".png");
function keepDark(light: Buffer, dark: Buffer) {
  const f = nameOf(light);
  if (existsSync(f)) return;
  mkdirSync(DARK, { recursive: true });
  writeFileSync(f, dark);
  const all = readdirSync(DARK);
  if (all.length <= MOST) return;
  const by = all.map((n) => ({ n, at: statSync(join(DARK, n), { throwIfNoEntry: false })?.mtimeMs ?? 0 }));
  for (const { n } of by.sort((a, b) => a.at - b.at).slice(0, MOST / 5)) rmSync(join(DARK, n), { force: true });
}
function darkOf(light: Buffer): Buffer | undefined {
  try {
    const f = nameOf(light);
    const b = readFileSync(f);
    utimesSync(f, new Date(), new Date());
    return b;
  } catch {
    return undefined;
  }
}

/** How large a picture is, from its first bytes. */
const measured = (png: Buffer): [number, number] | undefined =>
  png.length > 24 && png.readUInt32BE(12) === 0x49484452 ? [png.readUInt32BE(16), png.readUInt32BE(20)] : undefined;
const joined = (v: unknown) => (Array.isArray(v) ? v.join("") : typeof v === "string" ? v : "");
const JSONS = /^application\/(?:.+\+)?json$/;

/* ── Out of the file ─────────────────────────────────────────────────────── */

/** `cell`: which one a saved traceback means by its number. */
export function opened(all: Saved[], store: Store, cell: (n: number) => string | undefined): Output[] {
  const out: Output[] = [];
  for (const o of all) {
    if (o.output_type === "stream") {
      const paper = new Paper(o.name === "stderr");
      paper.write(joined(o.text));
      if (!paper.empty) out.push(paper.all());
    } else if (o.output_type === "error") {
      const text = joined(o.traceback?.map?.((l: unknown) => l + "\n") ?? "");
      const wrong = told(text, cell);
      if (!wrong.length) wrong.push({ name: String(o.ename ?? ""), text: String(o.evalue ?? ""), calls: [] });
      out.push({ t: "error", wrong, ...(wrong.some((w) => w.calls.length) ? {} : { text: text.trimEnd() }) });
    } else if (o.data && typeof o.data === "object") {
      const s: Shown = store.shown(o.data);
      if (o.output_type === "execute_result") s.value = true;
      const png = s.data["image/png"] as Ref | undefined;
      const said = o.metadata?.["image/png"] ?? o.metadata?.["image/jpeg"] ?? o.metadata;
      if (said?.width > 0 && said?.height > 0) s.size = [Number(said.width), Number(said.height)];
      if (png) {
        const light = store.get(png.ref)!.body;
        s.size ??= measured(light);
        const dark = darkOf(light);
        if (dark) s.dark = store.put("image/png", dark);
      }
      out.push(s);
    }
  }
  return out;
}

// eslint-disable-next-line no-control-regex
const COLOR = /\x1b\[[\d;]*m/g;
const CHAIN: Record<string, Wrong["link"]> = {
  "The above exception was the direct cause of the following exception:": "cause",
  "During handling of the above exception, another exception occurred:": "during",
};
/** A traceback as IPython writes it, the present one and those before it, taken apart again. */
function told(text: string, cell: (n: number) => string | undefined): Wrong[] {
  const out: Wrong[] = [];
  let calls: Call[] = [];
  let link: Wrong["link"];
  const lines = text.replace(COLOR, "").split("\n");
  const inside = (name = "") => name.replace(/\(.*$/s, "").replace(/^<(module|cell line: \d+)>$/, "");
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    const at = calls.at(-1);
    let m: RegExpExecArray | null;
    if (CHAIN[l.trim()]) link = CHAIN[l.trim()];
    else if ((m = /^\s*(?:Cell In|Input In) ?\[(\d+)\](?:, line (\d+))?(?:, in (.+))?$/.exec(l)))
      calls.push({ name: inside(m[3]), cell: cell(+m[1]), line: +(m[2] ?? 1), own: true });
    else if ((m = /^<ipython-input-(\d+)-\w+> in (.+)$/.exec(l)))
      calls.push({ name: inside(m[2]), cell: cell(+m[1]), line: 1, own: true });
    else if ((m = /^File (.+?):(\d+), in (.+)$/.exec(l) ?? /^((?:[~/]|[A-Z]:\\)[^\n]+?\.\w+)() in (.+)$/.exec(l)))
      calls.push({
        name: inside(m[3]),
        path: m[1],
        line: +(m[2] || 1),
        own: !/(site|dist)-packages|\/lib\/python/.test(m[1]),
      });
    else if (at && (m = /^-+> ?(\d+) ?(.*)$/.exec(l))) {
      at.line = +m[1];
      at.text = m[2];
    } else if (
      calls.length &&
      (m = /^([A-Za-z_][\w.]*(?:Error|Exception|Interrupt|Exit|Warning|Iteration|Group))(?:: ([^]*))?$/.exec(l)) &&
      !/Traceback \(most recent call last\)/.test(l)
    ) {
      // What it says may be several lines long, up to the next of the chain.
      let end = i + 1;
      while (end < lines.length && !CHAIN[lines[end].trim()]) end++;
      const more = lines
        .slice(i + 1, end)
        .join("\n")
        .trimEnd();
      out.unshift({ name: m[1], text: (m[2] ?? "") + (more ? "\n" + more : ""), calls });
      if (link && out[1]) out[1].link = link;
      calls = [];
      i = end - 1;
    }
  }
  return out;
}

/* ── Into the file ───────────────────────────────────────────────────────── */

/** `n`: the number of the run; `number`: that of another cell. */
export function saved(
  all: (Output | Paper)[],
  store: Store,
  n: number | null,
  number: (id: string) => number | null | undefined,
) {
  return all.map((x): Saved => {
    const open = x instanceof Paper && x.open;
    const o = x instanceof Paper ? x.all() : x;
    if (o.t === "text") {
      const lines = [...o.lines];
      if (o.gap) lines.splice(o.gap.at, 0, `… ${o.gap.lines.toLocaleString("en")} lines are left out here …`);
      return {
        name: o.err ? "stderr" : "stdout",
        output_type: "stream",
        text: linesOf(lines.join("\n") + (open ? "" : "\n")),
      };
    }
    if (o.t === "error") {
      const [w] = o.wrong;
      return {
        ename: w?.name ?? "",
        evalue: w?.text ?? "",
        output_type: "error",
        traceback: retold(o.wrong, number, o.text),
      };
    }
    const body = (d: string | Ref) =>
      typeof d === "string" ? Buffer.from(d) : (store.get(d.ref)?.body ?? Buffer.alloc(0));
    const data: Record<string, unknown> = {};
    for (const [kind, d] of Object.entries(o.data).sort(([a], [b]) => (a < b ? -1 : 1)))
      if (/^(image|audio|video)\/(?!svg)|\/pdf$/.test(kind)) data[kind] = body(d).toString("base64");
      else if (JSONS.test(kind)) data[kind] = JSON.parse(body(d).toString());
      else data[kind] = linesOf(body(d).toString());
    const png = o.data["image/png"];
    if (o.dark && png) keepDark(body(png), body(o.dark));
    const metadata = o.size && png ? { "image/png": { height: o.size[1], width: o.size[0] } } : {};
    return o.value
      ? { data, execution_count: n, metadata, output_type: "execute_result" }
      : { data, metadata, output_type: "display_data" };
  });
}

/** The way IPython writes it, so that it reads the same everywhere. */
function retold(all: Wrong[], number: (id: string) => number | null | undefined, text?: string): string[] {
  if (text && !all.some((w) => w.calls.length)) return text.split("\n");
  const out: string[] = [];
  const [cause, during] = Object.keys(CHAIN);
  for (const [i, w] of [...all.entries()].reverse()) {
    if (out.length) out.push("", all[i + 1].link === "cause" ? cause : during, "");
    if (w.calls.length) {
      out.push("-".repeat(75), w.name.padEnd(42) + "Traceback (most recent call last)");
      for (const c of w.calls) {
        const name = c.name && c.name !== "<module>" ? `, in ${c.name}` : "";
        out.push(
          c.cell === undefined
            ? `File ${c.path}:${c.line}${name || ", in <module>"}`
            : `Cell In[${number(c.cell) ?? 0}], line ${c.line}${name}`,
        );
        if (c.text) out.push(`----> ${c.line} ${c.text.trim()}`, "");
      }
    }
    out.push(w.name + (w.text ? `: ${w.text}` : ""));
  }
  return out;
}
