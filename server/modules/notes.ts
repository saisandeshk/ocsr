// All notes together: finding things in them, naming what a note can link to, and taking them out. Each workspace's
// notes are its own notes.md and are read and written like any other file; nothing about them is kept elsewhere.
import { existsSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { crc32 } from "node:zlib";
import { blocksOf, exported, type NoteBlock, type NoteGroup, type NoteLink } from "../../shared/notes.ts";
import type { Atlas, WorkspaceCard } from "../../shared/types.ts";
import type { App } from "../app.ts";
import { Fail, inside } from "../http.ts";
import { tree } from "./files.ts";
import type { Workspaces } from "./workspaces.ts";

const wordsOf = (q: string) => q.toLowerCase().split(/\s+/).filter(Boolean);
/** How well a title answers: 0 when a word is missing, more when words start it or start a word in it. */
function score(title: string, words: string[]) {
  const t = title.toLowerCase();
  let s = 1;
  for (const w of words) {
    const i = t.indexOf(w);
    if (i < 0) return 0;
    s += i === 0 ? 6 : /\W/.test(t[i - 1]) ? 4 : 1;
  }
  return s / Math.sqrt(t.length + 1);
}

/** What `[[` offers, best first. The roadmap and the lessons come from the content module when it is there. */
export function links(
  q: string,
  o: { workspaces: WorkspaceCard[]; here?: string; files: string[]; atlas?: Atlas },
): NoteLink[] {
  const words = wordsOf(q);
  const out: { s: number; l: NoteLink }[] = [];
  const seen = new Set<string>();
  const add = (more: number, l: NoteLink) => {
    const s = score(l.title, words);
    if (s && !seen.has(l.href)) {
      seen.add(l.href);
      out.push({ s: s + more, l });
    }
  };
  for (const f of o.files) {
    const name = f.split("/").pop()!;
    add(0.3, {
      title: name,
      note: f === name ? "File" : f.slice(0, -name.length - 1),
      kind: "code",
      href: f
        .split("/")
        .map(encodeURIComponent)
        .join("/")
        .replace(/[()]/g, (c) => "%" + c.charCodeAt(0).toString(16)),
    });
  }
  for (const w of o.workspaces)
    if (w.id !== o.here)
      add(0.2, { title: w.name, note: "Workspace", kind: "workspace", href: `../${w.id}/`, path: w.path });
  if (words.length && o.atlas)
    for (const t of Object.values(o.atlas.topics)) {
      add(0.4, { title: t.title, note: "Topic", kind: "topic", href: `ocsr:topic/${t.id}`, path: t.paths[0] });
      for (const p of t.parts)
        for (const l of p.lessons)
          add(0, {
            title: l.title,
            note: `${p.courseTitle} ${l.no}`,
            kind: "lesson",
            href: `ocsr:lesson/${l.ref}`,
            path: t.paths[0],
          });
    }
  return out
    .sort((a, b) => b.s - a.s)
    .slice(0, 40)
    .map((x) => x.l);
}

/** A zip with its files stored as they are. Pictures do not get smaller and it needs nothing but this. */
export function zip(files: { name: string; data: Buffer }[]) {
  const parts: Buffer[] = [];
  const index: Buffer[] = [];
  let at = 0;
  for (const { name, data } of files) {
    const n = Buffer.from(name);
    const h = Buffer.alloc(30);
    const c = Buffer.alloc(46);
    const sum = crc32(data);
    h.writeUInt32LE(0x04034b50);
    h.writeUInt16LE(20, 4);
    h.writeUInt16LE(0x800, 6);
    h.writeUInt16LE(0x21, 12);
    h.writeUInt32LE(sum, 14);
    h.writeUInt32LE(data.length, 18);
    h.writeUInt32LE(data.length, 22);
    h.writeUInt16LE(n.length, 26);
    c.writeUInt32LE(0x02014b50);
    c.writeUInt16LE(20, 4);
    h.copy(c, 6, 4, 28);
    c.writeUInt32LE(at, 42);
    parts.push(h, n, data);
    index.push(c, n);
    at += 30 + n.length + data.length;
  }
  const size = index.reduce((s, b) => s + b.length, 0);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(size, 12);
  end.writeUInt32LE(at, 16);
  return Buffer.concat([...parts, ...index, end]);
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const cut = new Map<string, { at: number; size: number; blocks: NoteBlock[] }>();
  function notesOf(id: string) {
    const f = join(spaces.dir(id), "notes.md");
    const s = statSync(f, { throwIfNoEntry: false });
    if (!s?.isFile() || !s.size || s.size > 8 << 20) return null;
    const old = cut.get(id);
    if (old && old.at === s.mtimeMs && old.size === s.size) return old;
    const fresh = { at: s.mtimeMs, size: s.size, blocks: blocksOf(readFileSync(f, "utf8")) };
    cut.set(id, fresh);
    return fresh;
  }
  // Every workspace that has notes, newest first. `q` keeps the blocks with all its words, `kind` those that came from
  // one kind of source, each with what was written right under it. `counts` says how many there are of each kind.
  app.route("GET", "/api/notes", (c) => {
    const words = wordsOf(c.query("q"));
    const kind = c.query("kind");
    const limit = Number(c.query("limit")) || 5;
    const only = c.query("workspace");
    const counts: Record<string, number> = {};
    const groups: NoteGroup[] = [];
    for (const w of spaces.list()) {
      const n = notesOf(w.id);
      if (!n?.blocks.length) continue;
      const named = words.length > 0 && words.every((x) => w.name.toLowerCase().includes(x));
      const hits: NoteBlock[] = [];
      n.blocks.forEach((b, i) => {
        const under = n.blocks[i + 1];
        const all =
          b.kind !== "text" && b.kind !== "head" && under?.kind === "text"
            ? { ...b, text: b.text + "\n\n" + under.text }
            : b;
        if (words.length && !named && !words.every((x) => all.text.toLowerCase().includes(x))) return;
        if (b.kind !== "text" && b.kind !== "head") counts[b.kind] = (counts[b.kind] || 0) + 1;
        if (only && only !== w.id) return;
        if (kind ? b.kind === kind : !(words.length && b.kind === "text" && hits.at(-1)?.text.endsWith(b.text)))
          hits.push(
            kind || (words.length && all !== b && !words.every((x) => b.text.toLowerCase().includes(x))) ? all : b,
          );
      });
      if (!hits.length) continue;
      const first = hits.slice(0, only ? undefined : limit);
      if (first.length > 1 && first.length < hits.length && first.at(-1)!.kind === "head") first.pop();
      groups.push({ id: w.id, name: w.name, path: w.path, at: n.at, total: hits.length, blocks: first });
    }
    groups.sort((a, b) => b.at - a.at);
    return c.query("counts") ? { groups, counts } : groups;
  });
  app.route("GET", "/api/notes/links", async (c) => {
    const here = c.query("workspace");
    const files: string[] = [];
    const walk = (list: ReturnType<typeof tree>) =>
      list.forEach((e) => (e.dir ? walk(e.children || []) : files.push(e.path)));
    if (here) walk(tree(spaces.dir(here)));
    let atlas: Atlas | undefined;
    try {
      const offered = app.use("content").atlas;
      atlas = await (typeof offered === "function" ? offered() : offered);
    } catch {}
    return links(c.query("q"), { workspaces: spaces.list(), here, files, atlas });
  });
  // One file when that is all there is; with pictures, a zip that holds both.
  app.route("GET", "/api/notes/:id/export", (c) => {
    const dir = spaces.dir(c.params.id);
    const f = join(dir, "notes.md");
    if (!existsSync(f)) throw new Fail(404, "There are no notes here yet.");
    const name =
      spaces
        .get(c.params.id)
        .name.replace(/[\\/:*?"<>|\s\x00-\x1f]+/g, " ")
        .trim() || c.params.id;
    const text = exported(readFileSync(f, "utf8"));
    const pictures = [
      ...new Set(
        [...text.matchAll(/!\[(?:\\.|[^\]\\])*\]\(([^()\s]+)\)/g)].map((m) => {
          try {
            return decodeURIComponent(m[1]).replace(/^\.\//, "");
          } catch {
            return "";
          }
        }),
      ),
    ].filter((p) => {
      try {
        return p && !/^[a-z]+:/i.test(p) && statSync(inside(dir, p)).isFile();
      } catch {
        return false;
      }
    });
    const file = `${name}.${pictures.length ? "zip" : "md"}`;
    const body = pictures.length
      ? zip([
          { name: `${name}/${name}.md`, data: Buffer.from(text) },
          ...pictures.map((p) => ({ name: `${name}/${p}`, data: readFileSync(inside(dir, p)) })),
        ])
      : Buffer.from(text);
    c.res
      .writeHead(200, {
        "Content-Type": pictures.length ? "application/zip" : "text/markdown; charset=utf-8",
        "Content-Length": body.length,
        "Content-Disposition": `attachment; filename*=UTF-8''${encodeURIComponent(file)}`,
      })
      .end(body);
  });
}
