// Notes are plain Markdown. This is the part that knows where things came from: how a capture is written down,
// and how a link in a note names an exact place. A place on the web is its ordinary address (a video with its second,
// a page with its passage) and a file is a relative link, so notes work in any other program. Only what lives inside
// ocsr gets an address of its own: `ocsr:lesson/computer-systems/linked-structures?anchor=traverse`.
import type { SourceKind } from "./types.ts";

/** What other parts send with `emit("capture", …)`. `at` is a second for a video, or whatever the source needs to return;
 *  `label` is the page as it is printed, `note` a thought that came with it. */
export type Capture = {
  kind: SourceKind | "output";
  title: string;
  text?: string;
  note?: string;
  url?: string;
  ref?: string;
  page?: number;
  label?: string;
  at?: number | Record<string, any>;
  image?: string;
  lang?: string;
  /** Written into the notes as it is. */ markdown?: string;
};
/** Where a link leads. `at.find` is a passage to look for, `at.seconds`, `at.page` and `at.line` are what they say. */
export type Place = { kind: SourceKind | "workspace"; url?: string; ref?: string; at: Record<string, any> };
/** A piece of a note: a paragraph, a heading, a list, or something captured with the words around it. */
export type NoteBlock = { line: number; kind: "text" | "head" | Place["kind"]; text: string };
/** One workspace's notes as the list of all notes shows them. `total` counts what matched, `blocks` has the first of it. */
export type NoteGroup = { id: string; name: string; path?: string; at: number; total: number; blocks: NoteBlock[] };
export type NoteLink = { title: string; note?: string; kind: Place["kind"]; href: string; path?: string };

export const clock = (s: number) => {
  const t = Math.max(0, Math.floor(s));
  const h = Math.floor(t / 3600);
  const m = Math.floor(t / 60) % 60;
  const two = (n: number) => String(n).padStart(2, "0");
  return h ? `${h}:${two(m)}:${two(t % 60)}` : `${m}:${two(t % 60)}`;
};
const video = (u: URL) =>
  /(^|\.)(youtube\.com|youtube-nocookie\.com|youtu\.be|vimeo\.com)$/.test(u.hostname) ||
  /\.(mp4|webm|m4v|mov)$/i.test(u.pathname);
const seconds = (t: string) => {
  const m = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s?)?$/.exec(t);
  return m && t ? Number(m[1] || 0) * 3600 + Number(m[2] || 0) * 60 + Number(m[3] || 0) : undefined;
};
const plain = (v: string) => (/^-?\d+(\.\d+)?$/.test(v) && v.length < 16 ? Number(v) : v);
/** Safe inside the brackets of a Markdown link. */
const address = (s: string) =>
  s.replace(/[()<>\s\\]/g, (c) => "%" + c.charCodeAt(0).toString(16).toUpperCase().padStart(2, "0"));
const words = (s: string) => s.replace(/\s+/g, " ").trim();
const start = (s: string, n = 80) => {
  const t = words(s);
  return t.length <= n ? t : t.slice(0, n).replace(/\s+\S*$/, "");
};

export function placeOf(href: string): Place | null {
  if (/^ocsr:/.test(href)) {
    const m = /^ocsr:([a-z]+)\/([^?]+)(?:\?(.*))?$/.exec(href);
    return (
      m && {
        kind: m[1] as Place["kind"],
        ref: decode(m[2]),
        at: Object.fromEntries([...new URLSearchParams(m[3] || "")].map(([k, v]) => [k, plain(v)])),
      }
    );
  }
  if (/^https?:/i.test(href)) {
    let u: URL;
    try {
      u = new URL(href);
    } catch {
      return null;
    }
    if (video(u)) {
      const t = seconds(
        u.searchParams.get("t") || u.searchParams.get("start") || /[#&]t=([^&]+)/.exec(u.hash)?.[1] || "",
      );
      return { kind: "video", url: href, at: t === undefined ? {} : { seconds: t } };
    }
    if (/\.pdf$/i.test(u.pathname) || (/(^|\.)arxiv\.org$/.test(u.hostname) && u.pathname.startsWith("/pdf/"))) {
      const p = /[#&]page=(\d+)/.exec(u.hash);
      return { kind: "pdf", url: href, at: p ? { page: Number(p[1]) } : {} };
    }
    const f = /:~:text=([^&]+)/
      .exec(u.hash)?.[1]
      .split(",")
      .filter((x) => !x.endsWith("-") && !x.startsWith("-"))[0];
    return { kind: "site", url: href, at: f ? { find: decode(f) } : {} };
  }
  if (/^[a-z][a-z0-9+.-]*:|^[#/\\]|^$/i.test(href)) return null;
  const up = /^\.\.\/([a-z0-9][a-z0-9-]*)\/?$/.exec(href);
  if (up) return { kind: "workspace", ref: up[1], at: {} };
  const [path, hash = ""] = href.split("#");
  const l = /^L(\d+)(?:-L?(\d+))?$/.exec(hash);
  return {
    kind: "code",
    ref: decode(path.replace(/^\.\//, "")),
    at: l ? { line: Number(l[1]), endLine: Number(l[2] || l[1]) } : {},
  };
}
function decode(s: string) {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
}

export function hrefOf(c: Capture): string {
  const at: Record<string, any> = typeof c.at === "number" ? { seconds: c.at } : { ...c.at };
  if (c.kind === "code" || c.kind === "output")
    return (
      address((c.ref || "").split("/").map(encodeURIComponent).join("/")) +
      (at.line ? `#L${at.line}${at.endLine > at.line ? `-L${at.endLine}` : ""}` : "")
    );
  if (c.url && !(c.kind === "pdf" && c.ref)) {
    let u: URL;
    try {
      u = new URL(c.url);
    } catch {
      return address(c.url);
    }
    if (c.kind === "video") {
      const t = Math.floor(at.seconds ?? at.t ?? at.time ?? 0);
      if (t) {
        if (/youtu/.test(u.hostname)) u.searchParams.set("t", String(t));
        else u.hash = "t=" + t;
      }
      return address(u.href);
    }
    if (c.kind === "pdf") {
      if (c.page) u.hash = "page=" + c.page;
      return address(u.href);
    }
    return address(
      c.text && !u.hash.includes(":~:") ? `${u.href}${u.hash ? "" : "#"}:~:text=${fragment(c.text)}` : u.href,
    );
  }
  const q = new URLSearchParams();
  if (c.page) q.set("page", String(c.page));
  for (const [k, v] of Object.entries(at))
    if (v !== undefined && v !== null && typeof v !== "object" && !q.has(k)) q.set(k, String(v));
  if (c.text && !q.has("find")) q.set("find", start(c.text));
  return address(
    `ocsr:${c.kind}/${(c.ref || "").split("/").map(encodeURIComponent).join("/")}${q.size ? "?" + q : ""}`,
  );
}
/** The browser's own way to point at a passage. A long one is named by how it starts and how it ends. */
export function fragment(text: string) {
  const part = (s: string) => encodeURIComponent(s).replace(/-/g, "%2D");
  const lines = text.trim().split(/\n+/);
  const w = words(text).split(" ");
  if (w.length <= 12 && lines.length === 1) return part(w.join(" "));
  const first = words(lines[0]).split(" ");
  const last = words(lines.at(-1)!).split(" ");
  return part(first.slice(0, 6).join(" ")) + "," + part(last.slice(-6).join(" "));
}

export function labelOf(c: Capture): string {
  const at: Record<string, any> = typeof c.at === "number" ? { seconds: c.at } : c.at || {};
  const title = words(c.title || c.ref || c.url || "Untitled");
  const t = at.seconds ?? at.t ?? at.time;
  const name = (c.ref || title).split("/").pop()!;
  const l =
    c.kind === "video" && t !== undefined
      ? `▸ ${clock(t)} · ${title}`
      : c.kind === "pdf" && (c.page ?? at.page)
        ? `p. ${c.label || (c.page ?? at.page)} · ${title}`
        : c.kind === "output"
          ? `Output of ${name}`
          : c.kind === "code" && at.line
            ? `${name}:${at.line}${at.endLine > at.line ? `–${at.endLine}` : ""}`
            : title;
  return l.replace(/[\\[\]]/g, "\\$&");
}
/** Takes a label apart for showing: the moment or the page, and the title. */
export const readLabel = (label: string) => {
  const m = /^(?:▸ )?((?:\d+:)?\d?\d:\d\d|p\. \S+) · ([^]+)$/.exec(label);
  return m ? { where: m[1], title: m[2] } : { where: "", title: label };
};

/** Someone else's words, written so that Markdown shows them as they were. Escapes only what would change them. */
export const verbatim = (text: string) =>
  text
    .replace(/\\(?=[!-/:-@[-`{-~])/g, "\\\\")
    .replace(
      /(^|[^\w\\])([*_~]+)(?=\S)|(?<=\S)([*_~]+)(?=\W|$)/gm,
      (_, before, a, b) => (before ?? "") + [...(a || b)].map((c) => "\\" + c).join(""),
    )
    .replace(/<(?=[a-z/!?])/gi, "\\<")
    .replace(/\[(?=[^\]\n]*\][([:])/g, "\\[")
    .replace(/\$(?=\S)/g, "\\$")
    .replace(/^(\s*)(#{1,6}(?=\s)|[-+>](?=\s|$)|\|)/gm, "$1\\$2")
    .replace(/^(\s*\d+)([.)])(?=\s)/gm, "$1\\$2");

/** A capture as Markdown: the passage, then one line that leads back to it, then what was thought about it. */
export const blockOf = (c: Capture) => captured(c) + (c.note?.trim() ? "\n\n" + c.note.trim() : "");
function captured(c: Capture): string {
  if (c.markdown) return c.markdown.trim();
  const link = `[${labelOf(c)}](${hrefOf(c)})`;
  const text = (c.text || "")
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t]+$/gm, "")
    .replace(/^\n+|\n+$/g, "");
  const out: string[] = [];
  if (c.image) out.push(`![${words(c.title).replace(/[\\[\]]/g, "\\$&")}](${address(c.image)})`, "");
  if (text && (c.kind === "code" || c.kind === "output" || c.lang)) {
    const lines = text.split("\n");
    const pad = Math.min(...lines.filter((l) => l.trim()).map((l) => /^[ \t]*/.exec(l)![0].length));
    const fence = "`".repeat(Math.max(3, ...[...text.matchAll(/`+/g)].map((m) => m[0].length + 1)));
    return [
      ...out,
      fence + (c.kind === "output" ? "text" : c.lang || ""),
      ...lines.map((l) => l.slice(pad)),
      fence,
      link,
    ].join("\n");
  }
  if (text)
    return [
      ...out,
      ...verbatim(text.replace(/\n{3,}/g, "\n\n"))
        .split("\n")
        .map((l) => (l ? "> " + l : ">")),
      ">",
      "> " + link,
    ].join("\n");
  return [...out, link].join("\n");
}

const only = /^(?:>\s?)*\s*\[((?:\\.|[^\]\\])+)\]\(([^()\s]+)\)\s*$/;
/** The link of a line that holds nothing else: this is how a reference looks. */
export const referenceOf = (line: string) => {
  const m = only.exec(line);
  const place = m && placeOf(m[2]);
  return place ? { label: m[1].replace(/\\([\\[\]])/g, "$1"), href: m[2], place } : null;
};

/** Cuts a note into blocks. A capture is one block: its passage or code, and the line that leads back. */
export function blocksOf(text: string): NoteBlock[] {
  const lines = text.split(/\r\n?|\n/);
  const out: NoteBlock[] = [];
  let i = 0;
  while (i < lines.length) {
    if (!lines[i].trim()) {
      i++;
      continue;
    }
    const from = i;
    const fence = /^\s*(`{3,}|~{3,})/.exec(lines[i])?.[1];
    let kind: NoteBlock["kind"] = "text";
    if (fence) {
      i++;
      while (
        i < lines.length &&
        !(lines[i].trim().startsWith(fence) && !lines[i].trim().slice(fence.length).replaceAll(fence[0], ""))
      )
        i++;
      i++;
      if (i < lines.length && referenceOf(lines[i])) i++;
    } else if (/^#{1,6}\s/.test(lines[i])) {
      kind = "head";
      i++;
    } else
      while (i < lines.length && lines[i].trim() && !(i > from && /^(#{1,6}\s|\s{0,3}(`{3,}|~{3,}))/.test(lines[i])))
        i++;
    i = Math.min(i, lines.length);
    if (kind === "text") kind = referenceOf(lines[i - 1])?.place.kind ?? "text";
    // A picture stands apart from the reference under it.
    const last = out.at(-1);
    if (kind !== "text" && kind !== "head" && last?.kind === "text" && /^!\[[^\n]*\)$/.test(last.text)) {
      last.text += "\n\n" + lines.slice(from, i).join("\n");
      last.kind = kind;
    } else out.push({ line: from + 1, kind, text: lines.slice(from, i).join("\n") });
  }
  return out;
}

/** The note for other programs: links that only mean something inside the desk become their words. */
export function exported(text: string): string {
  let fence = "";
  return text
    .split("\n")
    .map((l) => {
      const f = /^\s*(?:>\s?)*(`{3,}|~{3,})/.exec(l)?.[1];
      if (fence) {
        if (f?.startsWith(fence)) fence = "";
        return l;
      }
      if (f) {
        fence = f;
        return l;
      }
      return l.replace(/(!?)\[((?:\\.|[^\]\\])*)\]\(([^()\s]+)\)/g, (all, image, label, href) =>
        image || /^(https?|mailto):|^#/i.test(href) ? all : label,
      );
    })
    .join("\n");
}
