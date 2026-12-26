// Finds the paper that an entry of a bibliography means: by the address or the number it holds, and otherwise by its title,
// for which arXiv, Semantic Scholar and Crossref are asked in turn. Nothing goes out before a reader wants the paper, and then
// only its title or its number. Another paper of nearly the same name is worse than none, so a title has to be the same, and
// one of its authors has to stand in the entry.
import type { DatabaseSync } from "node:sqlite";
import { pdfAddress } from "../../../shared/pdf.ts";
import type { Entry } from "../../../shared/papers.ts";
import { Fail } from "../../http.ts";
import { get } from "../web.ts";

/** `paper`: the address gives a PDF. Otherwise it is the page of its publisher. */
export type Answer = { url: string; paper: boolean; title?: string; by?: string };
type Said = { title: string; authors: string[]; arxiv?: string; doi?: string; pdf?: string };
type Asked = Pick<Entry, "text" | "title" | "arxiv" | "doi" | "url">;

const DAY = 86_400_000;
const bare = (s: string) =>
  s
    .normalize("NFKD")
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]/gu, "");
/** The title without what follows its colon, when that still says which paper it is. */
const main = (s: string) => {
  const m = bare(s.split(/:|\?| [–—-] /)[0]);
  return m.length > 15 ? m : bare(s);
};
const sameTitle = (a: string, b: string) => {
  const [x, y] = [bare(a), bare(b)];
  return !!x && (x === y || main(a) === y || x === main(b));
};
const surname = (s: string) => bare(s.trim().split(/\s+/).at(-1) ?? "");
export function fits(e: Asked, s: Said): boolean {
  const text = bare(e.text);
  const title = e.title ? sameTitle(e.title, s.title) : bare(s.title).length > 19 && text.includes(bare(s.title));
  return title && (!s.authors.length || s.authors.some((a) => surname(a).length > 1 && text.includes(surname(a))));
}
const by = (l: string[]) => (l.length > 3 ? `${l[0]} et al.` : l.join(", ")) || undefined;
const unxml = (s: string) =>
  s
    .replace(/<[^>]+>/g, "")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#0?39;|&apos;/g, "'")
    .replace(/&amp;/g, "&")
    .replace(/\s+/g, " ")
    .trim();
export function readArxiv(feed: string): Said[] {
  return [...feed.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].flatMap(([, e]) => {
    const arxiv = /<id>\s*https?:\/\/arxiv\.org\/abs\/([^\s<]+?)(?:v\d+)?\s*<\/id>/.exec(e)?.[1];
    const title = unxml(/<title[^>]*>([\s\S]*?)<\/title>/.exec(e)?.[1] ?? "");
    const authors = [...e.matchAll(/<name>([\s\S]*?)<\/name>/g)].map((m) => unxml(m[1]));
    return arxiv && title ? [{ arxiv, title, authors }] : [];
  });
}

// Tests ask a web of their own; nothing else sets this.
const away = process.env.OCSR_PAPERS;
const at = (host: string, path: string) => (away ? `${away}/${host}` : `https://${host}`) + path;

export class Finding {
  private db: DatabaseSync;
  private last = new Map<string, Promise<unknown>>();
  private busy = new Map<string, Promise<Answer | null>>();
  constructor(db: DatabaseSync) {
    this.db = db;
    db.exec("create table if not exists asked (key text primary key, at real, answer text) without rowid");
  }

  /** The paper, or null when nobody knows it. Fails when nobody could be asked. */
  of(e: Asked): Promise<Answer | null> {
    const own = this.own(e);
    if (own) return Promise.resolve(own);
    const key = e.doi?.toLowerCase() || bare(e.title ?? e.text).slice(0, 300);
    const row = this.db.prepare("select at, answer from asked where key=?").get(key) as any;
    const have: Answer | null | undefined = row && JSON.parse(row.answer);
    if (have || (row && Date.now() - row.at < DAY)) return Promise.resolve(have!);
    let work = this.busy.get(key);
    if (!work) {
      work = this.ask(e)
        .then(({ answer, sure }) => {
          if (sure)
            this.db.prepare("insert or replace into asked values (?,?,?)").run(key, Date.now(), JSON.stringify(answer));
          return answer;
        })
        .finally(() => this.busy.delete(key));
      this.busy.set(key, work);
    }
    return work;
  }

  /** What the entry says itself. */
  private own(e: Asked): Answer | null {
    const arxiv = e.arxiv ?? /^10\.48550\/arxiv\.(.+)$/i.exec(e.doi ?? "")?.[1];
    if (arxiv) return { url: `https://arxiv.org/abs/${arxiv}`, paper: true, title: e.title };
    const known = e.url && URL.canParse(e.url) && pdfAddress(new URL(e.url));
    return known ? { url: known.url, paper: true, title: e.title } : null;
  }

  /** `sure`: all of them have answered. One that was too busy to may know the paper later. */
  private async ask(e: Asked): Promise<{ answer: Answer | null; sure: boolean }> {
    let asked = 0;
    let silent = 0;
    const look = async (said: Promise<Said[]> | null): Promise<Answer | null> => {
      if (!said) return null;
      asked++;
      const s = (await said.catch(() => (silent++, []))).find((s) => fits(e, s));
      if (!s) return null;
      const about = { title: s.title, by: by(s.authors) };
      if (s.arxiv) return { url: `https://arxiv.org/abs/${s.arxiv}`, paper: true, ...about };
      if (s.pdf) return { url: s.pdf, paper: true, ...about };
      return s.doi ? { url: `https://doi.org/${s.doi}`, paper: false, ...about } : null;
    };
    let answer = await look(e.title ? this.arxiv(e.title) : null);
    if (!answer) {
      // Crossref takes its time, so it is asked before the other has said that it does not know.
      const more = [look(e.doi || e.title ? this.scholar(e) : null), look(e.doi ? null : this.crossref(e))];
      answer = (await more[0]) ?? (await more[1]);
    }
    const page = e.doi ? `https://doi.org/${e.doi}` : /^https?:/.test(e.url ?? "") ? e.url : undefined;
    if (!answer && page) answer = { url: page, paper: false, title: e.title };
    if (!answer && silent === asked)
      throw new Fail(502, "Neither arXiv nor Semantic Scholar nor Crossref answers now.");
    return { answer, sure: !!answer || !silent };
  }

  /** One question at a time for each of them, and for arXiv the three seconds between two that it asks for. */
  private async fetch(host: string, path: string, rest = 0): Promise<string> {
    const before = this.last.get(host);
    let done = () => {};
    this.last.set(host, new Promise<void>((go) => (done = go)));
    await before;
    try {
      const r = await get(at(host, path), { ms: 9000, limit: 4 << 20 });
      if (r.status === 404) return "";
      if (r.status !== 200) throw new Error(`${host} answered ${r.status}`);
      return r.body.toString("utf8");
    } finally {
      setTimeout(done, away ? 0 : rest).unref();
    }
  }
  private async arxiv(title: string) {
    const words = title.replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    const q = encodeURIComponent(`ti:"${words}"`);
    return readArxiv(await this.fetch("export.arxiv.org", `/api/query?max_results=12&search_query=${q}`, 3000));
  }
  private async scholar(e: Asked): Promise<Said[]> {
    const fields = "fields=title,authors,externalIds,openAccessPdf";
    const path = e.doi
      ? `/graph/v1/paper/DOI:${encodeURIComponent(e.doi)}?${fields}`
      : `/graph/v1/paper/search/match?query=${encodeURIComponent(e.title!)}&${fields}`;
    const o = JSON.parse((await this.fetch("api.semanticscholar.org", path, 1000)) || "{}");
    return (o.data ?? [o])
      .filter((p: any) => p.title)
      .map((p: any) => ({
        title: String(p.title),
        authors: (p.authors ?? []).map((a: any) => String(a.name ?? "")),
        arxiv: p.externalIds?.ArXiv,
        doi: p.externalIds?.DOI,
        pdf: /^https?:/.test(p.openAccessPdf?.url ?? "") ? p.openAccessPdf.url : undefined,
      }));
  }
  private async crossref(e: Asked): Promise<Said[]> {
    const q = encodeURIComponent(e.text.slice(0, 400));
    const o = JSON.parse(
      (await this.fetch("api.crossref.org", `/works?rows=5&select=title,author,DOI&query.bibliographic=${q}`)) || "{}",
    );
    return (o.message?.items ?? [])
      .filter((p: any) => p.title?.[0])
      .map((p: any) => ({
        title: unxml(String(p.title[0])),
        authors: (p.author ?? []).map((a: any) => `${a.given ?? ""} ${a.family ?? a.name ?? ""}`.trim()),
        doi: p.DOI,
      }));
  }
}
