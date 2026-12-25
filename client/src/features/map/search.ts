// Stations and lines by name. A whole word counts most: "C" is a language before it is how forty names begin. Then the start of
// the name, the start of any word, anywhere (not for three letters: "git" is no part of "digital"), and the description.
import type { Atlas } from "../../../../shared/types";
export type Match = { id: string; title: string; path: string; line?: boolean; score: number };
export function search(a: Atlas, q: string, most: number): Match[] {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const score = (title: string, more: string) => {
    const t = title.toLowerCase();
    const m = more.toLowerCase();
    let s = 0;
    for (const w of words) {
      const plain = w.replace(/[^\w]/g, "\\$&");
      const i = t.indexOf(w);
      if (new RegExp(`(^|\\W)${plain}(?![\\w+#])`).test(t)) s += 12;
      else if (i === 0) s += 8;
      else if (i > 0 && /\W/.test(t[i - 1])) s += 6;
      else if (i > 0 && w.length > 3) s += 2;
      else if (new RegExp("(^|\\W)" + plain).test(m)) s += 1;
      else return 0;
    }
    return s + 4 / Math.sqrt(t.length);
  };
  const lines = a.paths.map((p) => ({
    id: p.id,
    title: p.name,
    path: p.id,
    line: true,
    score: score(`${p.name} ${p.short}`, p.tagline) * 1.1,
  }));
  const topics = Object.values(a.topics).map((t) => ({
    id: t.id,
    title: t.title,
    path: t.paths[0],
    score: score(t.title, `${t.scope} ${t.id.replaceAll("-", " ")}`),
  }));
  return [...lines, ...topics]
    .filter((m) => m.score > 0)
    .sort((x, y) => y.score - x.score)
    .slice(0, most);
}
