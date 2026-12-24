// Stations and lines by name. A word at the start counts most, then the start of any word, then anywhere, then the description.
import type { Atlas } from "../../../../shared/types";
export type Match = { id: string; title: string; path: string; line?: boolean; score: number };
export function search(a: Atlas, q: string, most: number): Match[] {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const score = (title: string, more: string) => {
    const t = title.toLowerCase();
    const m = more.toLowerCase();
    let s = 0;
    for (const w of words) {
      const i = t.indexOf(w);
      if (i === 0) s += 8;
      else if (i > 0) s += /\W/.test(t[i - 1]) ? 6 : 2;
      else if (new RegExp("(^|\\W)" + w.replace(/[^\w]/g, "\\$&")).test(m)) s += 1;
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
