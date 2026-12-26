// Every PDF you read: your book folders (read where they are, never copied), what you drop in, and what you open from the web.
// A book is known by a hash of its content, so your place and your marks find it again under another name or on another machine.
//
//   ~/ocsr/library/            the files you added. Plain PDFs; put one there by hand and it appears.
//   ~/ocsr/desk.db             where you are in each book, how you like it shown, your marks (kinds "pdf", "pdf-marks", "pdf-url")
//   ~/.cache/ocsr/library/     titles, outlines, covers and the words of every page. Rebuilt when deleted.
import { createHash, randomUUID } from "node:crypto";
import {
  closeSync,
  createWriteStream,
  existsSync,
  mkdirSync,
  openSync,
  readFileSync,
  readSync,
  readdirSync,
  renameSync,
  rmSync,
  statSync,
  type Dirent,
} from "node:fs";
import { homedir } from "node:os";
import { basename, join, relative, sep } from "node:path";
import { DatabaseSync } from "node:sqlite";
import {
  findSection,
  finder,
  headingAt,
  nameFrom,
  pdfAddress,
  titleMatch,
  type Book,
  type BookInfo,
  type BookView,
  type Heading,
  type Highlight,
  type Hit,
  type Place,
  type Needs,
  PIECE,
} from "../../shared/pdf.ts";
import type { Box } from "../../shared/cut.ts";
import type { Cited, Paper } from "../../shared/papers.ts";
import type { App } from "../app.ts";
import { cache, expand, home, root, saveConfig } from "../config.ts";
import { Fail, inside, sendFile, type Ctx } from "../http.ts";
import { download, isPdf, page } from "./library/download.ts";
import { Finding, fits } from "./library/finding.ts";
import { Readers, Unreadable } from "./library/readers.ts";

type Card = {
  title: string;
  by?: string;
  aka: string[];
  pages: number;
  sizes: [number, number, number][];
  labels?: string[];
  outline: Heading[];
  bad?: string;
  locked?: boolean;
};
type Words = { labels?: string[]; outline: Heading[]; column?: BookInfo["column"]; blank?: boolean };
/** What is yours about a book. */
type Kept = {
  added?: number;
  opened?: number;
  at?: Place;
  view?: BookView;
  title?: string;
  by?: string;
  url?: string;
  password?: string;
  /** The papers that were opened from its bibliography, the latest first. */ cited?: Cited[];
};
type Copy = { path: string; size: number; at: number; shelf?: string; own: boolean };
/** Raise this when reading gets better, and every book is read again. */
const VERSION = 3;
/** The same for what the words of a paper point to, which is read when it is open. */
const POINTS = 3;
const SMALL = 360;
const clean = (s: string) =>
  s
    .replace(/[\/\\:*?"<>|\u0000-\u001f]+/g, " ")
    .replace(/\s+/g, " ")
    .replace(/^[. ]+|[. ]+$/g, "")
    .slice(0, 120) || "Untitled";

export class Library {
  private app: App;
  private readers = new Readers();
  private db: DatabaseSync;
  private dir = join(cache, "library");
  private own = join(home, "library");
  private copies = new Map<string, Copy[]>();
  private cards = new Map<string, Card>();
  private full = new Map<string, Words>();
  private reading = new Map<string, Promise<Words>>();
  private getting = new Map<string, Promise<Book>>();
  private papers = new Map<string, Promise<Paper>>();
  private finding: Finding;
  private looked = 0;
  private looking?: Promise<void>;
  private waiting = 0;
  private timer?: NodeJS.Timeout;

  constructor(app: App) {
    this.app = app;
    mkdirSync(join(this.dir, "pages"), { recursive: true });
    this.db = this.openIndex();
    this.finding = new Finding(this.db);
    app.onClose(() => {
      this.readers.close();
      clearTimeout(this.timer);
      this.db.close();
    });
    for (const f of readdirSync(this.own)) if (f.startsWith(".part-")) rmSync(join(this.own, f), { force: true });
  }
  private openIndex(): DatabaseSync {
    const file = join(this.dir, "index.db");
    const make = () => {
      const db = new DatabaseSync(file);
      db.exec(`pragma journal_mode=wal; pragma synchronous=off; pragma busy_timeout=5000;
      create table if not exists files (path text primary key, size integer, at real, id text) without rowid;
      create table if not exists books (id text primary key, version integer, card text, words text) without rowid;
      create table if not exists papers (id text primary key, version integer, paper text) without rowid;
      create table if not exists cuts (book text, thing integer, box text, primary key (book, thing)) without rowid;
      create table if not exists pages (id integer primary key, book text, page integer, text text); create index if not exists by_book on pages (book, page);
      create virtual table if not exists search using fts5(text, content='pages', content_rowid='id', tokenize='porter unicode61');
      create trigger if not exists page_in after insert on pages begin insert into search (rowid, text) values (new.id, new.text); end;
      create trigger if not exists page_out after delete on pages begin insert into search (search, rowid, text) values ('delete', old.id, old.text); end`);
      return db;
    };
    try {
      return make();
    } catch {
      for (const x of ["", "-wal", "-shm"]) rmSync(file + x, { force: true });
      return make();
    } // it is only a cache
  }
  private kept(id: string): Kept {
    return this.app.store.get("pdf", id) || {};
  }
  keep(id: string, change: Partial<Kept>) {
    const next = { ...this.kept(id), ...change };
    this.app.store.put("pdf", id, next);
    return next;
  }
  private changed() {
    this.timer ??= setTimeout(() => {
      this.timer = undefined;
      this.app.emit("library", { busy: this.waiting });
    }, 250);
  }

  /* ── The shelves ─────────────────────────────────────────────────────────── */

  folders() {
    const mine = join(homedir(), "Resources/Books");
    const list = this.app.config.books.map(expand);
    return existsSync(mine) && !list.some((f) => mine === f || mine.startsWith(f + sep)) ? [...list, mine] : list;
  }
  private walk(folder: string, out: string[], depth = 0) {
    let list: Dirent[];
    try {
      list = readdirSync(folder, { withFileTypes: true });
    } catch {
      return;
    }
    if (depth && list.some((e) => e.name === ".git")) return; // a code repository is not a shelf
    for (const e of list)
      if (!e.name.startsWith(".") && e.name !== "node_modules" && out.length < 5000) {
        const p = join(folder, e.name);
        if (e.isDirectory() && depth < 6) this.walk(p, out, depth + 1);
        else if (e.isFile() && /\.pdf$/i.test(e.name)) out.push(p);
      }
  }
  /** Looks at the folders again, at most every two seconds. New files are read in the background; `all` waits for their names. */
  async look(all = false) {
    if (!this.looking && Date.now() - this.looked > 2000)
      this.looking = this.scan().finally(() => {
        this.looking = undefined;
        this.looked = Date.now();
      });
    if (all || !this.looked) await this.looking;
  }
  private async scan() {
    const seen = new Map<string, Copy[]>();
    const known = this.db.prepare("select size, at, id from files where path=?");
    const put = this.db.prepare("insert or replace into files values (?,?,?,?)");
    for (const [folder, own] of [[this.own, true], ...this.folders().map((f) => [f, false])] as [string, boolean][]) {
      const paths: string[] = [];
      this.walk(folder, paths);
      await Promise.all(
        paths.map(async (path) => {
          const s = statSync(path, { throwIfNoEntry: false });
          if (!s?.size) return;
          const old = known.get(path) as any;
          let id: string | undefined = old && old.size === s.size && old.at === s.mtimeMs ? old.id : undefined;
          if (id === undefined) {
            id = await this.readers.ask<string>("hash", { path }, { quiet: paths.length > 8 }).catch(() => "");
            put.run(path, s.size, s.mtimeMs, id!);
          }
          if (id)
            seen.set(id, [
              ...(seen.get(id) || []),
              {
                path,
                size: s.size,
                at: s.birthtimeMs || s.mtimeMs,
                own,
                shelf: own
                  ? undefined
                  : relative(folder, path).split(sep).slice(0, -1)[0]?.replace(/[-_]+/g, " ") ||
                    basename(folder).replace(/[-_]+/g, " "),
              },
            ]);
        }),
      );
    }
    const news = [...seen.keys()].filter((id) => !this.copies.has(id));
    const gone = [...this.copies.keys()].some((id) => !seen.has(id));
    this.copies = seen;
    if (gone) this.changed();
    if (!news.length) return;
    for (const id of news) {
      const row = this.db.prepare("select card, words from books where id=? and version=?").get(id, VERSION) as any;
      const card: Card | undefined = row && JSON.parse(row.card);
      // Papers were once called what an archive stamps on their margin, "arXiv:1706.03762v7 …". Those are read anew.
      if (card && !/^arXiv:\d/i.test(card.title ?? "")) {
        this.cards.set(id, card);
        if (row.words) this.full.set(id, JSON.parse(row.words));
      }
    }
    void this.fill(
      news.filter((id) => !this.cards.has(id)),
      news,
    );
    this.changed();
  }
  private async fill(cards: string[], all: string[]) {
    this.waiting += cards.length;
    await Promise.all(
      cards.map((id) =>
        this.card(id, true)
          .catch(() => {})
          .finally(() => {
            this.waiting--;
            this.changed();
          }),
      ),
    );
    for (const id of all)
      if (!this.full.has(id) && !this.cards.get(id)?.bad) await this.words(id, true).catch(() => {});
  }
  path(id: string) {
    const c = this.copies.get(id)?.find((c) => existsSync(c.path));
    if (!c)
      throw new Fail(
        404,
        "This PDF is not on this machine. Add the file or its folder to the library, and it opens where you left it.",
      );
    return c.path;
  }

  private async card(id: string, quiet = false): Promise<Card> {
    const have = this.cards.get(id);
    if (have) return have;
    const path = this.path(id);
    let card: Card;
    try {
      card = await this.readers.ask<Card>(
        "card",
        { path, password: this.kept(id).password, cover: this.picture(id, 1) },
        { quiet, ms: 90_000 },
      );
    } catch (e) {
      if (!(e instanceof Unreadable)) throw e;
      card = { ...nameFrom(path), pages: 0, sizes: [], outline: [], bad: e.message, locked: e.locked };
    }
    this.cards.set(id, card);
    this.db.prepare("insert or replace into books values (?,?,?,null)").run(id, VERSION, JSON.stringify(card));
    return card;
  }
  /** The words of a book, read once. */
  words(id: string, quiet = false): Promise<Words> {
    const have = this.full.get(id);
    if (have) return Promise.resolve(have);
    const busy = this.reading.get(id);
    if (busy) return busy;
    const work = (async () => {
      const card = await this.card(id, quiet);
      if (card.bad) throw new Fail(422, card.bad);
      const w = await this.readers.ask<Words>(
        "text",
        {
          path: this.path(id),
          password: this.kept(id).password,
          id,
          db: join(this.dir, "index.db"),
          card: { labels: card.labels, outline: card.outline },
        },
        { quiet, ms: 240_000 },
      );
      this.full.set(id, w);
      this.db.prepare("update books set words=? where id=?").run(JSON.stringify(w), id);
      this.app.emit("library-read", { id });
      return w;
    })().finally(() => this.reading.delete(id));
    this.reading.set(id, work);
    return work;
  }

  /** What the words of a book point to. Read when it is first open, and once: one that cannot be read has nothing to show. */
  paper(id: string): Promise<Paper> {
    const busy = this.papers.get(id);
    if (busy) return busy;
    const none: Paper = { entries: [], things: [], points: {} };
    const work = (async () => {
      const row = this.db.prepare("select paper from papers where id=? and version=?").get(id, POINTS) as any;
      if (row) return JSON.parse(row.paper) as Paper;
      const w = await this.words(id);
      if (w.blank) return none;
      const paper = await this.readers.ask<Paper>(
        "paper",
        { path: this.path(id), password: this.kept(id).password, outline: w.outline },
        { quiet: this.cards.get(id)!.pages > 80, first: true, ms: 180_000 },
      );
      this.db.prepare("delete from cuts where book=?").run(id);
      this.db.prepare("insert or replace into papers values (?,?,?)").run(id, POINTS, JSON.stringify(paper));
      return paper;
    })().catch((e) => {
      if (e instanceof Unreadable) return none;
      this.papers.delete(id);
      throw e;
    });
    this.papers.set(id, work);
    // From then on it is in the index. One that stopped its reader is not tried again before the desk starts anew.
    void work.then(
      (p) => p !== none && this.papers.delete(id),
      () => {},
    );
    return work;
  }
  /** Where on its page a figure lies, once somebody wants to see it. All of that page are looked for together. */
  async cut(id: string, n: number): Promise<Box | null> {
    const { things } = await this.paper(id);
    const t = things[n];
    if (!t) throw new Fail(404, "This paper has no such figure.");
    if (!t.room) return t.box ?? null;
    const row = this.db.prepare("select box from cuts where book=? and thing=?").get(id, n) as any;
    if (row) return JSON.parse(row.box);
    const here = things.flatMap((o, i) => (o.page === t.page && o.room ? [i] : []));
    const boxes = await this.readers.ask<(Box | null)[]>("cut", {
      path: this.path(id),
      password: this.kept(id).password,
      page: t.page,
      rooms: here.map((i) => things[i].room),
    });
    const put = this.db.prepare("insert or replace into cuts values (?,?,?)");
    here.forEach((i, k) => put.run(id, i, JSON.stringify(boxes[k])));
    return boxes[here.indexOf(n)];
  }
  /** The paper that an entry of the bibliography means: the copy that is here, or where it is on the web. */
  async cited(id: string, n: number): Promise<Cited | null> {
    const e = (await this.paper(id)).entries[n];
    if (!e) throw new Fail(404, "This paper has no such entry.");
    await this.look();
    const here = [...this.copies.keys()]
      .map((x) => this.book(x))
      .find(
        (b) => b.id !== id && e.title && fits(e, { title: b.title, authors: b.by ? [b.by.split(/,| et al/)[0]] : [] }),
      );
    const a = here ? { id: here.id, title: here.title, by: here.by } : await this.finding.of(e);
    if (!a) return null;
    const c: Cited = { ...a, title: a.title || e.text.slice(0, 120), entry: n, at: Date.now() };
    this.keep(id, { cited: [c, ...(this.kept(id).cited ?? []).filter((x) => x.entry !== n)].slice(0, 200) });
    return c;
  }

  /* ── What the client asks for ────────────────────────────────────────────── */

  private book(id: string): Book {
    const c = this.copies.get(id)!;
    const card = this.cards.get(id);
    const k = this.kept(id);
    const own = c.find((x) => x.own);
    const name = nameFrom(c[0].path);
    return {
      id,
      title: k.title || card?.title || name.title,
      by: k.by ?? card?.by ?? name.by,
      pages: card?.pages || 0,
      size: c[0].size,
      added: k.added || (own || c[0]).at,
      shelf: c.find((x) => !x.own)?.shelf,
      url: k.url,
      opened: k.opened,
      at: k.at,
      bad: card?.bad,
      locked: card?.locked,
    };
  }
  async list() {
    await this.look();
    return {
      books: [...this.copies.keys()].map((id) => this.book(id)),
      busy: this.waiting,
      folders: this.folders().map((path) => ({
        path: path.replace(homedir() + sep, "~/"),
        fixed: !this.app.config.books.map(expand).includes(path),
        here: existsSync(path),
      })),
    };
  }
  async info(id: string): Promise<BookInfo> {
    await this.look(!this.copies.has(id));
    this.path(id);
    const card = await this.card(id);
    const w = this.full.get(id);
    if (!card.bad) this.readers.ready(); // whoever asks this wants a picture of a page next
    if (!w && !card.bad) void this.words(id).catch(() => {});
    return {
      ...this.book(id),
      sizes: card.sizes,
      labels: w?.labels || card.labels,
      outline: w?.outline || card.outline,
      column: w?.column,
      read: !!w,
      view: this.kept(id).view || {},
      marks: this.marks(id),
      cited: this.kept(id).cited,
    };
  }
  marks(id: string): Highlight[] {
    return this.app.store.get("pdf-marks", id) || [];
  }
  setMarks(id: string, change: (list: Highlight[]) => Highlight[]) {
    const marks = change(this.marks(id)).sort((a, b) => a.from[0] - b.from[0] || a.from[1] - b.from[1]);
    this.app.store.put("pdf-marks", id, marks);
    this.app.emit("pdf-marks", { id, marks });
    return marks;
  }

  private picture(id: string, page: number, width = SMALL) {
    return join(this.dir, "pages", `${id}-${page}${width === SMALL ? "" : "-" + width}.webp`);
  }
  /** A picture of a page, drawn the first time someone looks at it: small for lists, or as wide as the reader wants one to show while the book itself is opening. */
  async show(c: Ctx, id: string, page: number, wide = 0) {
    const width = wide > SMALL ? Math.min(1600, Math.ceil(wide / 200) * 200) : SMALL;
    const file = this.picture(id, page, width);
    const path = this.path(id);
    if (!existsSync(file)) {
      const card = await this.card(id);
      if (card.bad || !(page >= 1 && page <= card.pages)) throw new Fail(404, "No such page.");
      if (!existsSync(file))
        await this.readers.ask("picture", { path, password: this.kept(id).password, page, width, file });
    }
    sendFile(c, file, {
      "Cache-Control": "private, max-age=31536000, immutable",
      "X-Images": readFileSync(file + ".json", "utf8"),
    });
  }

  /** What a page of this book needs, known since somebody asked. */
  private needs = new Map<string, Map<number, Promise<Needs>>>();
  private needsOf(id: string, page: number) {
    const book = this.needs.get(id) ?? new Map<number, Promise<Needs>>();
    this.needs.delete(id);
    this.needs.set(id, book);
    if (this.needs.size > 12) this.needs.delete(this.needs.keys().next().value!);
    let n = book.get(page);
    if (!n) {
      n = this.readers.ask<Needs>("needs", { path: this.path(id), password: this.kept(id).password, page });
      n.catch(() => book.delete(page));
      book.set(page, n);
    }
    return n;
  }
  /** All the pieces of the file that a page needs, in one answer: how long their list is (four bytes), the list, and the pieces.
   *  `had`: pages whose pieces the reader has already. The first time what it takes to open the book comes along. */
  async pieces(c: Ctx, id: string, page: number, had: number[]) {
    const { size, open, page: own } = await this.needsOf(id, page);
    const known = await Promise.all(
      had.map((n) =>
        this.needs
          .get(id)
          ?.get(n)
          ?.catch(() => null),
      ),
    );
    const there = new Set(had.length ? [...open, ...known.flatMap((n) => n?.page ?? [])] : []);
    const list = [...new Set([...open, ...own])].filter((i) => !there.has(i)).sort((a, b) => a - b);
    const head = Buffer.from(JSON.stringify({ size, list }));
    const long = Buffer.alloc(4);
    long.writeUInt32LE(head.length);
    const file = openSync(this.path(id), "r");
    try {
      const parts = list.map((i) => {
        const b = Buffer.alloc(Math.min(PIECE, size - i * PIECE));
        readSync(file, b, 0, b.length, i * PIECE);
        return b;
      });
      c.forGood();
      const body = Buffer.concat([long, head, ...parts]);
      c.res.writeHead(200, { "Content-Type": "application/octet-stream", "Content-Length": body.length }).end(body);
    } finally {
      closeSync(file);
    }
  }

  /** Every place the words stand. A hit's offsets are those of shared/pdf.ts, so the reader can draw on them. */
  async hits(id: string, q: string, most = 3000): Promise<{ hits: Hit[]; more: boolean; blank?: boolean }> {
    const re = finder(q);
    const w = await this.words(id);
    const hits: Hit[] = [];
    if (!re) return { hits, more: false };
    for (const { page, text } of this.db
      .prepare("select page, text from pages where book=? order by page")
      .iterate(id) as Iterable<any>) {
      re.lastIndex = 0;
      for (let m; (m = re.exec(text));) {
        if (!m[0]) {
          re.lastIndex++;
          continue;
        }
        if (hits.length >= most) return { hits, more: true };
        const at = m.index;
        const end = at + m[0].length;
        const from = Math.max(0, at - 44);
        const before = text
          .slice(from, at)
          .replace(/^\S*\s/, from ? "" : "$&")
          .replace(/\s+/g, " ");
        const word = m[0].replace(/\s+/g, " ");
        hits.push({
          page,
          at,
          end,
          line:
            before +
            word +
            text
              .slice(end, end + 90)
              .replace(/\s+/g, " ")
              .replace(/\s\S*$/, ""),
          in: [before.length, before.length + word.length],
        });
      }
    }
    return { hits, more: false, blank: w.blank };
  }
  /** Finds a cited place: a section, a printed page number, or words (the nearest to `near`, when they stand more than once). */
  async place(
    id: string,
    o: { section?: string; page?: string; find?: string; near?: number },
  ): Promise<Place & { at?: number; end?: number }> {
    const card = await this.card(id);
    if (card.bad) throw new Fail(422, card.bad);
    if (o.find) {
      const q = o.find.replace(/\s+/g, " ").trim();
      const head = q.length > 120 ? q.slice(0, 120).replace(/\s\S*$/, "") : q;
      const near = o.near || 0;
      let { hits } = await this.hits(id, head);
      if (!hits.length && head.length > 40) ({ hits } = await this.hits(id, head.slice(0, 40).replace(/\s\S*$/, "")));
      const h = hits.sort(
        (a, b) => Math.abs(a.page - near) - Math.abs(b.page - near) || a.page - b.page || a.at - b.at,
      )[0];
      if (h) {
        let end = h.end;
        if (q.length > head.length) {
          const tail = finder(q.slice(-50).replace(/^\S*\s/, ""));
          const text = (this.db.prepare("select text from pages where book=? and page=?").get(id, h.page) as any)
            .text as string;
          if (tail) {
            tail.lastIndex = h.end;
            const m = tail.exec(text);
            if (m && m.index < h.at + q.length * 1.6 + 80) end = m.index + m[0].length;
          }
        }
        return { page: h.page, at: h.at, end };
      }
      if (near) return { page: near };
      throw new Fail(404, "Those words are not in this book.");
    }
    if (o.section) {
      let at = findSection(this.full.get(id)?.outline || card.outline, o.section);
      // The words know more sections than the file's own outline. Failing that, 6.4.9 is somewhere in 6.4.
      if (!at) {
        const { outline } = await this.words(id);
        for (let s = o.section; !at && s; s = s.includes(".") ? s.slice(0, s.lastIndexOf(".")) : "")
          at = findSection(outline, s);
      }
      if (at) return { page: at.page, y: at.y };
      if (!o.page) throw new Fail(404, `This book has no section “${o.section}”.`);
    }
    const want = (o.page || "").toLowerCase();
    const labels = card.labels || (await this.words(id)).labels;
    const i = !want ? -1 : labels ? labels.findIndex((l) => l.toLowerCase() === want) : Number(want) - 1;
    if (i >= 0 && i < card.pages) return { page: i + 1 };
    throw new Fail(404, `This book has no page ${o.page}.`);
  }

  /** The book a citation means: "Computer Systems: A Programmer's Perspective", "CSAPP", "OSTEP". */
  async find(o: { title: string; by?: string }): Promise<Book | null> {
    await this.look();
    let best: { id: string; score: number } | null = null;
    const [, title, author] = /^(.+?)\s*\(([^)]*\p{L}{3}[^)]*)\)$/u.exec(o.title) || [];
    const names = (author && !/edition|\bed\b/i.test(author) ? author : o.by || "").toLowerCase().match(/\p{L}{3,}/gu);
    for (const id of this.copies.keys()) {
      const card = this.cards.get(id);
      const b = this.book(id);
      const aka = card?.aka || [];
      const alt = nameFrom(this.copies.get(id)![0].path).title;
      const match = (t: string) => Math.max(titleMatch(t, { ...b, aka }), titleMatch(t, { title: alt, aka }));
      let score = match(o.title);
      if (names && title) score = Math.max(score, match(title));
      // Many books are called "Algorithms": there another author means another book.
      const said = `${b.by || ""} ${alt}`.toLowerCase();
      if (names && b.by && !names.some((w) => said.includes(w))) score *= b.title.split(" ").length < 4 ? 0 : 0.85;
      if (score >= 0.75 && score > (best?.score || 0)) best = { id, score };
    }
    return best && this.book(best.id);
  }
  /** For the palette: titles first, then headings. Quick, and nothing but memory. */
  async search(q: string) {
    await this.look();
    const ws = q.toLowerCase().normalize("NFKD").split(/\s+/).filter(Boolean);
    const rate = (s: string) => {
      const t = s.toLowerCase();
      let n = 0;
      for (const w of ws) {
        const i = t.indexOf(w);
        if (i < 0) return 0;
        n += i === 0 ? 6 : /[^\p{L}\p{N}]/u.test(t[i - 1]) ? 4 : 1;
      }
      return n / Math.sqrt(t.length + 12);
    };
    const books: { score: number; book: Book }[] = [];
    const heads: { score: number; id: string; title: string; heading: Heading }[] = [];
    if (!ws.length) return { books, heads };
    for (const id of this.copies.keys()) {
      const b = this.book(id);
      const card = this.cards.get(id);
      const score =
        Math.max(rate(`${b.title} ${b.by || ""}`), titleMatch(q, { ...b, aka: card?.aka }) > 0.9 ? 3 : 0) *
        (b.opened ? 1.3 : 1);
      if (score) books.push({ score, book: b });
      if (q.length < 3) continue;
      for (const h of (this.full.get(id) || card)?.outline || []) {
        const s = rate(`${h.no || ""} ${h.title}`) * (b.opened ? 1.25 : 1) * (1 - h.depth * 0.06);
        if (s) heads.push({ score: s, id, title: b.title, heading: h });
      }
    }
    return {
      books: books.sort((a, b) => b.score - a.score).slice(0, 4),
      heads: heads.sort((a, b) => b.score - a.score).slice(0, 6),
    };
  }
  /** Pages of any book that say this. */
  async insideAll(q: string) {
    const ws = q.normalize("NFKC").match(/[\p{L}\p{N}_]+/gu) || [];
    if (!ws.length) return [];
    await this.look();
    const rows = this.db
      .prepare(
        "select p.book, p.page, snippet(search, 0, char(1), char(2), '…', 18) as line from search join pages p on p.id = search.rowid where search match ? order by bm25(search) limit 60",
      )
      .all(ws.map((w, i) => `"${w}"${i === ws.length - 1 ? "*" : ""}`).join(" ")) as any[];
    const per = new Map<string, number>();
    return rows
      .filter((r) => this.copies.has(r.book) && (per.set(r.book, (per.get(r.book) || 0) + 1), per.get(r.book)! <= 5))
      .slice(0, 24)
      .map((r) => {
        const o = (this.full.get(r.book) || this.cards.get(r.book))?.outline || [];
        const h = o[headingAt(o, { page: r.page, y: 1 })];
        return {
          id: r.book,
          title: this.book(r.book).title,
          page: r.page,
          label: (this.full.get(r.book)?.labels || this.cards.get(r.book)?.labels)?.[r.page - 1],
          heading: h && (h.no ? h.no + " " : "") + h.title,
          line: r.line.replace(/\s+/g, " "),
        };
      });
  }

  /* ── Adding and removing ─────────────────────────────────────────────────── */

  private part() {
    return join(this.own, `.part-${randomUUID()}`);
  }
  /** Puts a finished file on your own shelf under a readable name, or throws it away when the book is already here. */
  private async settle(part: string, id: string, name: string, change: Partial<Kept>): Promise<Book> {
    await this.look(true);
    const s = statSync(part);
    if (this.copies.get(id)?.some((c) => existsSync(c.path))) rmSync(part);
    else {
      const card = await this.readers
        .ask<Card>("card", { path: part, name, cover: this.picture(id, 1) })
        .catch((e): Card => ({
          ...nameFrom(name),
          pages: 0,
          sizes: [],
          outline: [],
          bad: e.message,
          locked: !!e.locked,
        }));
      const stem = clean(change.title || card.title);
      let file = stem + ".pdf";
      for (let n = 2; existsSync(join(this.own, file)); n++) file = `${stem} ${n}.pdf`;
      const to = join(this.own, file);
      renameSync(part, to);
      const now = statSync(to);
      this.copies.set(id, [{ path: to, size: s.size, at: Date.now(), own: true }]);
      this.cards.set(id, card);
      this.db.prepare("insert or replace into files values (?,?,?,?)").run(to, now.size, now.mtimeMs, id);
      this.db.prepare("insert or replace into books values (?,?,?,null)").run(id, VERSION, JSON.stringify(card));
      if (!card.bad) void this.words(id, true).catch(() => {});
    }
    this.keep(id, { added: this.kept(id).added || Date.now(), ...change });
    this.changed();
    return this.book(id);
  }
  /** `url`: where the window has fetched it from, with the reader's own sign-in. */
  async upload(c: Ctx, name: string, url?: string) {
    const part = this.part();
    const out = createWriteStream(part);
    const hash = createHash("sha256");
    let head = Buffer.alloc(0);
    let got = 0;
    try {
      for await (const d of c.req as AsyncIterable<Buffer>) {
        got += d.length;
        if (got > 2 ** 31) throw new Fail(413, "That file is larger than 2 GB.");
        if (head.length < 1024) {
          head = Buffer.concat([head, d]);
          if (head.length >= 1024 && !head.subarray(0, 1024).includes("%PDF-"))
            throw new Fail(415, `${name} is not a PDF.`);
        }
        hash.update(d);
        if (!out.write(d)) await new Promise((go) => out.once("drain", go));
      }
      await new Promise<void>((done, fail) => out.on("error", fail).end(() => done()));
      if (!head.subarray(0, 1024).includes("%PDF-")) throw new Fail(415, `${name} is not a PDF.`);
      const id = hash.digest("hex").slice(0, 32);
      const book = await this.settle(part, id, name, url ? { url } : {});
      if (url) this.app.store.put("pdf-url", url, id);
      return book;
    } catch (e) {
      out.destroy();
      rmSync(part, { force: true });
      throw e;
    }
  }
  /** Brings a PDF from the web, once: the same address, and the same paper under its other addresses, opens the copy you have. */
  async fetch(address: string): Promise<Book> {
    let u: URL;
    try {
      u = new URL(address);
    } catch {
      throw new Fail(400, "That does not look like an address.");
    }
    u.hash = "";
    const key = pdfAddress(u)?.url || u.href;
    await this.look();
    const have = this.app.store.get<string>("pdf-url", key);
    if (have) {
      if (!this.copies.has(have)) await this.look(true);
      if (this.copies.has(have)) return this.book(have);
    }
    let work = this.getting.get(key);
    if (work) return work;
    work = (async () => {
      const part = this.part();
      const arxiv = /^https:\/\/arxiv\.org\/pdf\/(.+)$/.exec(key)?.[1];
      const about = arxiv ? page(`https://arxiv.org/abs/${arxiv}`) : null;
      let told = 0;
      const { name } = await download(key, part, (got, total) => {
        if (Date.now() - told > 150) {
          told = Date.now();
          this.app.emit("library-get", { url: address, got, total });
        }
      });
      const meta = (n: string, html: string) =>
        [...html.matchAll(new RegExp(`<meta[^>]+name="${n}"[^>]+content="([^"]*)"`, "gi"))].map((m) =>
          m[1]
            .replace(/&amp;/g, "&")
            .replace(/&#0?39;|&#x27;/g, "'")
            .replace(/&quot;/g, '"')
            .replace(/&lt;/g, "<")
            .replace(/&gt;/g, ">")
            .trim(),
        );
      const html = (await about) || "";
      const by = meta("citation_author", html).map((a) => a.split(", ").reverse().join(" "));
      const id = await this.readers.ask<string>("hash", { path: part }).catch((e) => {
        rmSync(part, { force: true });
        throw new Fail(422, e.message);
      });
      const b = await this.settle(
        part,
        id,
        name && /\.pdf$/i.test(name) ? name : (pdfAddress(u)?.title || u.hostname) + ".pdf",
        {
          url: arxiv ? `https://arxiv.org/abs/${arxiv}` : u.href,
          ...(html
            ? {
                title: meta("citation_title", html)[0],
                by: by.length > 3 ? `${by[0]} et al.` : by.join(", ") || undefined,
              }
            : {}),
        },
      );
      this.app.store.put("pdf-url", key, id);
      return b;
    })().finally(() => this.getting.delete(key));
    this.getting.set(key, work);
    return work;
  }
  /** Only what you added can be removed. It waits in ~/ocsr/trash, and your marks stay with the desk. */
  remove(id: string) {
    const c = this.copies.get(id)?.find((c) => c.own);
    if (!c) throw new Fail(400, "This book is in one of your folders. Remove it there.");
    const bin = join(home, "trash");
    const kept = `${Date.now()}--${basename(c.path)}`;
    mkdirSync(bin, { recursive: true });
    renameSync(c.path, join(bin, kept));
    const rest = this.copies.get(id)!.filter((x) => x !== c);
    if (rest.length) this.copies.set(id, rest);
    else this.copies.delete(id);
    this.changed();
    return { trash: kept };
  }
  async restore(kept: string) {
    const m = /^\d+--([^/]+\.pdf)$/i.exec(kept);
    const from = m && inside(join(home, "trash"), kept);
    if (!m || !existsSync(from!)) throw new Fail(404, "It is no longer in the trash.");
    renameSync(from!, join(this.own, m[1]));
    this.looked = 0;
    await this.look(true);
    this.changed();
    return { ok: true };
  }
  async unlock(id: string, password: string) {
    const path = this.path(id);
    const card = await this.readers.ask<Card>("card", { path, password, cover: this.picture(id, 1) }).catch((e) => {
      throw new Fail(e.locked ? 403 : 422, e.locked ? "That is not the password." : e.message);
    });
    this.keep(id, { password });
    this.cards.set(id, card);
    this.full.delete(id);
    this.db.prepare("insert or replace into books values (?,?,?,null)").run(id, VERSION, JSON.stringify(card));
    this.changed();
    return { ok: true };
  }
  password(id: string) {
    return this.kept(id).password;
  }
  setFolders(list: string[]) {
    const good = list.map((f) => String(f).trim()).filter(Boolean);
    for (const f of good)
      if (!statSync(expand(f), { throwIfNoEntry: false })?.isDirectory())
        throw new Fail(404, `There is no folder ${f} on this machine.`);
    this.app.config.books = [...new Set(good)];
    saveConfig(this.app.config);
    this.looked = 0;
  }
}

export default function (app: App) {
  const lib = new Library(app);
  app.offer("library", lib);
  const id = (c: Ctx) => {
    if (!/^[0-9a-f]{32}$/.test(c.params.id)) throw new Fail(404, "No such book.");
    return c.params.id;
  };
  app.route("GET", "/api/library", () => lib.list());
  app.route("POST", "/api/library", (c) =>
    lib.upload(c, c.query("name") || "Untitled.pdf", c.query("url") || undefined),
  );
  app.route("PUT", "/api/library/folders", async (c) => {
    lib.setFolders((await c.json()).folders || []);
    return lib.list();
  });
  app.route("POST", "/api/library/fetch", async (c) => lib.fetch(String((await c.json()).url || "")));
  app.route("GET", "/api/library/is-pdf", async (c) => ({ pdf: await isPdf(c.query("url")) }));
  app.route("GET", "/api/library/search", (c) => lib.search(c.query("q")));
  app.route("GET", "/api/library/inside", (c) => lib.insideAll(c.query("q")));
  app.route("GET", "/api/library/match", (c) => lib.find({ title: c.query("title"), by: c.query("by") || undefined }));
  app.route("POST", "/api/library/restore", async (c) => lib.restore(String((await c.json()).trash || "")));
  // PDF.js asks for these when a file leans on them: character maps, the standard fonts, image decoders, color profiles.
  app.route("GET", "/api/library/pdfjs/:kind/:file", (c) => {
    if (!/^(cmaps|standard_fonts|wasm|iccs)$/.test(c.params.kind)) throw new Fail(404, "No such file.");
    sendFile(c, inside(join(root, "node_modules/pdfjs-dist", c.params.kind), c.params.file), {
      "Cache-Control": "private, max-age=2592000",
    });
  });
  app.route("GET", "/api/library/:id", (c) => lib.info(id(c)));
  app.route("GET", "/api/library/:id/file", async (c) => {
    await lib.look();
    sendFile(c, lib.path(id(c)), {
      "Content-Type": "application/pdf",
      "Cache-Control": "private, max-age=31536000, immutable",
    });
  });
  app.route("GET", "/api/library/:id/pieces/:page", async (c) => {
    await lib.look();
    const had = c.query("had").split(",").map(Number).filter(Boolean).slice(-60);
    return lib.pieces(c, id(c), Number(c.params.page), had);
  });
  app.route("GET", "/api/library/:id/page/:page", (c) =>
    lib.show(c, id(c), Number(c.params.page), Number(c.query("w")) || 0),
  );
  app.route("GET", "/api/library/:id/find", (c) => lib.hits(id(c), c.query("q")));
  app.route("GET", "/api/library/:id/place", (c) =>
    lib.place(id(c), {
      section: c.query("section"),
      page: c.query("page"),
      find: c.query("find"),
      near: Number(c.query("near")) || undefined,
    }),
  );
  app.route("GET", "/api/library/:id/paper", async (c) => {
    await lib.look();
    return lib.paper(id(c));
  });
  app.route("GET", "/api/library/:id/cut/:thing", async (c) => {
    await lib.look();
    return { box: await lib.cut(id(c), Number(c.params.thing)) };
  });
  app.route("POST", "/api/library/:id/cited/:entry", (c) => lib.cited(id(c), Number(c.params.entry)));
  app.route("GET", "/api/library/:id/key", (c) => ({ password: lib.password(id(c)) }));
  app.route("POST", "/api/library/:id/key", async (c) => lib.unlock(id(c), String((await c.json()).password || "")));
  app.route("PATCH", "/api/library/:id", async (c) => {
    const o = await c.json<Partial<Kept>>();
    const change: Partial<Kept> = {};
    if (o.at) {
      change.at = o.at;
      change.opened = Date.now();
    }
    if (o.view) change.view = o.view;
    if (o.title !== undefined) change.title = o.title.trim() || undefined;
    if (o.by !== undefined) change.by = o.by.trim();
    lib.keep(id(c), change);
    if (o.title !== undefined || o.by !== undefined) app.emit("library", {});
    return { ok: true };
  });
  app.route("DELETE", "/api/library/:id", (c) => lib.remove(id(c)));
  // One mark at a time, so two windows on one book never overwrite each other.
  app.route("PUT", "/api/library/:id/marks/:mark", async (c) => {
    const m = { ...(await c.json<Highlight>()), id: c.params.mark };
    if (!m.from || !m.to || typeof m.text !== "string") throw new Fail(400, "Expected a mark.");
    lib.setMarks(id(c), (l) => [...l.filter((x) => x.id !== m.id), m]);
    return { ok: true };
  });
  app.route("DELETE", "/api/library/:id/marks/:mark", (c) => {
    lib.setMarks(id(c), (l) => l.filter((x) => x.id !== c.params.mark));
    return { ok: true };
  });
}
