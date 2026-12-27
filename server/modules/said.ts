// "Where was that said?": looks through what is said in every video that was watched here.
//   GET /api/said?q=words      the best places, a few for each video
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import type { SaidAt } from "../../shared/web.ts";
import type { App } from "../app.ts";
import { cache } from "../config.ts";

/** How much is looked at together, in seconds: a thought is rarely said in one breath. */
const LONG = 28;
type Scrap = { at: number; for: number; text: string };
const plain = (s: string) => s.toLowerCase().normalize("NFKD").replace(/[̀-ͯ’']/g, ""); // prettier-ignore

/** The places in one transcript where all the words are said close together, the best first. */
export function places(lines: Scrap[], words: string[], most = 2): { at: number; text: string; score: number }[] {
  const low = lines.map((l) => plain(l.text));
  // Which scraps have which word, at the beginning of a word: "deriv" finds "derivative".
  const has = words.map((w) => {
    const re = new RegExp(`(?<![\\p{L}\\p{N}])${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "u");
    return low.map((t) => re.test(t));
  });
  if (has.some((h) => !h.includes(true))) return [];
  const found: { from: number; to: number; at: number; score: number }[] = [];
  for (let i = 0; i < lines.length; i++) {
    if (!has.some((h) => h[i])) continue;
    let to = i;
    const seen = new Set<number>();
    let said = 0;
    for (let k = i; k < lines.length && lines[k].at - lines[i].at < LONG; k++) {
      has.forEach((h, w) => h[k] && (seen.add(w), said++));
      if (seen.size === words.length) {
        to = k;
        // Close together, and said more than once, is what it is about.
        for (let m = k + 1; m < lines.length && lines[m].at - lines[i].at < LONG; m++)
          said += has.filter((h) => h[m]).length;
        found.push({
          from: i,
          to,
          at: lines[i].at,
          score: 10 / (1 + (lines[k].at - lines[i].at) / 6) + Math.min(6, said),
        });
        break;
      }
    }
  }
  const best: typeof found = [];
  for (const f of found.sort((a, b) => b.score - a.score || a.at - b.at))
    if (best.length < most && best.every((b) => Math.abs(b.at - f.at) > 60)) best.push(f);
  return best.map((f) => {
    let from = f.from;
    let to = f.to;
    const size = () => lines.slice(from, to + 1).reduce((n, l) => n + l.text.length + 1, 0);
    // Some words before and after it, so that one knows it again.
    while (size() < 170 && (from > 0 || to < lines.length - 1)) {
      if (to < lines.length - 1) to++;
      if (from > 0 && size() < 170) from--;
    }
    return {
      at: Math.max(0, lines[from].at),
      text: lines
        .slice(from, to + 1)
        .map((l) => l.text.trim())
        .join(" "),
      score: f.score,
    };
  });
}

export default function (app: App) {
  const dir = join(cache, "video");
  const kept = new Map<string, { at: number; lines: Scrap[]; title: string }>();
  const json = (f: string) => {
    try {
      return JSON.parse(readFileSync(join(dir, f), "utf8"));
    } catch {
      return null;
    }
  };
  app.route("GET", "/api/said", async (c): Promise<SaidAt[]> => {
    const words = [...new Set(plain(c.query("q")).match(/[\p{L}\p{N}]+/gu) ?? [])]
      .filter((w) => w.length > 1)
      .slice(0, 8);
    if (!words.length || words.join("").length < 4) return [];
    let files: string[] = [];
    try {
      files = readdirSync(dir).filter((f) => f.endsWith(".lines.json"));
    } catch {}
    const out: (SaidAt & { score: number })[] = [];
    let since = performance.now();
    for (const f of files) {
      // Two hundred lectures take a third of a second, and that with every letter. In between others get their turn.
      if (performance.now() - since > 30) {
        await new Promise((go) => setImmediate(go));
        since = performance.now();
      }
      const at = statSync(join(dir, f)).mtimeMs;
      let v = kept.get(f);
      if (v?.at !== at) {
        const id = f.slice(0, -".lines.json".length);
        v = { at, lines: json(f)?.lines ?? [], title: json(`youtube-${id}.json`)?.title ?? "" };
        kept.set(f, v);
      }
      for (const p of places(v.lines, words)) out.push({ id: f.slice(0, -".lines.json".length), title: v.title, ...p });
    }
    return out
      .filter((x) => x.title)
      .sort((a, b) => b.score - a.score)
      .slice(0, 6)
      .map(({ score: _, ...x }) => x);
  });
}
