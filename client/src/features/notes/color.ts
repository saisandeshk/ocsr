// Code in notes, colored by the same rules as the editor. Colors are CSS variables, so a change of theme needs nothing.
import type { HighlighterCore } from "shiki/core";
import { langOf, syntaxTheme, tokenNames, type Colors } from "../../../../shared/syntax";
import { grammars } from "../../ide/grammars";
import { esc } from "./icons";

export type Spot = { from: number; to: number; color: string };
let shiki: HighlighterCore | undefined;
let coming: Promise<void> | undefined;
const langs = new Map<string, Promise<void> | true>();
const seen = new Map<string, Spot[]>();
const waiting = new Set<() => void>();
/** Calls back when a language that was missing can be colored. */
export const onColor = (f: () => void) => {
  waiting.add(f);
  return () => void waiting.delete(f);
};
const short: Record<string, string> = {
  "c++": "cpp",
  sh: "bash",
  shell: "bash",
  console: "bash",
  golang: "go",
  makefile: "make",
  dockerfile: "docker",
};
/** The language a fence names: "c", "py", "C++", "main.rs". */
export const langNamed = (info: string) => {
  const n = info
    .trim()
    .split(/[\s{,]/)[0]
    .toLowerCase();
  const l = short[n] || (grammars[n] ? n : langOf(n.includes(".") ? n : "x." + n));
  return grammars[l] ? l : "";
};

async function boot() {
  const [{ createHighlighterCore }, { createJavaScriptRegexEngine }] = await Promise.all([
    import("shiki/core"),
    import("shiki/engine/javascript"),
  ]);
  const c = Object.fromEntries(tokenNames.map((n) => [n, `var(--s-${n})`])) as Colors;
  shiki = await createHighlighterCore({
    themes: [syntaxTheme("ocsr", "dark", c) as any],
    langs: [],
    engine: createJavaScriptRegexEngine({ forgiving: true }),
  });
}
async function ready(lang: string) {
  await (coming ??= boot());
  await shiki!.loadLanguage(await grammars[lang]());
  langs.set(lang, true);
  waiting.forEach((f) => f());
}
/** Which stretches of the code have which color. Empty while the language loads. */
export function colors(code: string, lang: string): Spot[] {
  if (!lang || code.length > 40_000) return [];
  if (langs.get(lang) !== true) {
    if (!langs.has(lang))
      langs.set(
        lang,
        ready(lang).catch(() => void langs.delete(lang)),
      );
    return [];
  }
  const key = lang + "\n" + code;
  let out = seen.get(key);
  if (out) return out;
  out = shiki!
    .codeToTokensBase(code, { lang, theme: "ocsr" })
    .flat()
    .filter((t) => t.content.trim() && t.color && t.color !== "var(--s-text)")
    .map((t) => ({ from: t.offset, to: t.offset + t.content.length, color: t.color! }));
  if (seen.size > 200) seen.clear();
  seen.set(key, out);
  return out;
}
/** Colors the code in HTML made by `html()`. Call it again when a language arrives; what is done is left alone. */
export function paint(root: ParentNode) {
  for (const pre of root.querySelectorAll<HTMLElement>("pre[data-lang]:not([data-done])")) {
    const code = pre.firstElementChild!;
    const text = code.textContent!;
    const lang = langNamed(pre.dataset.lang!);
    const spots = colors(text, lang);
    if (lang && langs.get(lang) !== true) continue;
    pre.dataset.done = "";
    let at = 0;
    let out = "";
    for (const s of spots) {
      out += esc(text.slice(at, s.from)) + `<span style="color:${s.color}">${esc(text.slice(s.from, s.to))}</span>`;
      at = s.to;
    }
    if (spots.length) code.innerHTML = out + esc(text.slice(at));
  }
}
export const colorsReady = async () => {
  await Promise.all([...langs.values()]);
};
