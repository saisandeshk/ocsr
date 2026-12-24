// Addresses from the web: what the server found out about one, and which of them are videos.
import type { Line } from "./helper.ts";

export type Look = {
  /** Whether the page lets itself be shown inside another one. */
  frame: "yes" | "no";
  title: string;
  /** A small picture, as a data address. */
  icon: string;
  /** "text/html", "application/pdf", … */
  type: string;
};

export type Chapter = { at: number; title: string };
export type ListItem = { id: string; title: string; seconds?: number };
export type VideoFacts = {
  title: string;
  by: string;
  /** Width over height. */ shape?: number;
  seconds?: number;
  chapters: Chapter[];
  /** The videos of a playlist. */ items?: ListItem[];
};
export type Transcript = { lang: string; lines: Line[] };

/** A video, wherever it lives. A YouTube playlist without a chosen video has an empty `id`. */
export type Clip = {
  on: "youtube" | "vimeo" | "file";
  id: string;
  list?: string;
  /** Seconds. */ start?: number;
  /** Vimeo's key to an unlisted video. */ hash?: string;
  tall?: boolean;
};

/** "90", "90s", "1h2m3s" or "1:02:03", in seconds. */
export function seconds(text: string | null | undefined) {
  const t = (text || "").trim();
  if (/^\d+(\.\d+)?s?$/.test(t)) return parseFloat(t);
  if (/^(\d+:){1,2}\d\d$/.test(t)) return t.split(":").reduce((n, x) => n * 60 + Number(x), 0);
  const m = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$/.exec(t);
  return m && t ? Number(m[1] || 0) * 3600 + Number(m[2] || 0) * 60 + Number(m[3] || 0) : undefined;
}

export function clipOf(href: string | URL): Clip | null {
  let u: URL;
  try {
    u = new URL(href);
  } catch {
    return null;
  }
  if (!/^https?:$/.test(u.protocol)) return null;
  const host = u.hostname.replace(/^(www|m|music)\./, "");
  const parts = u.pathname.split("/").filter(Boolean);
  const start = seconds(u.searchParams.get("t") || u.searchParams.get("start") || /^#t=([\dhms]+)/.exec(u.hash)?.[1]);
  const when = start ? { start } : {};
  if (host === "youtu.be" || host === "youtube.com" || host === "youtube-nocookie.com") {
    // Mixes and "Watch later" belong to one signed-in reader and do not play for anybody else.
    const [first, second] = parts;
    const l = u.searchParams.get("list");
    const list = l && /^(PL|UU|OL|FL)[\w-]{8,}$/.test(l) ? { list: l } : {};
    const id =
      host === "youtu.be"
        ? first
        : first === "watch"
          ? u.searchParams.get("v")
          : /^(shorts|live|embed|v)$/.test(first)
            ? second
            : "";
    if (id && /^[\w-]{11}$/.test(id))
      return { on: "youtube", id, ...list, ...when, ...(first === "shorts" ? { tall: true } : {}) };
    return "list" in list && (first === "playlist" || first === "watch" || first === "embed")
      ? { on: "youtube", id: "", ...list }
      : null;
  }
  if (host === "vimeo.com" || host === "player.vimeo.com") {
    const i = parts.findIndex((p) => /^\d{6,}$/.test(p));
    if (i < 0 || (/^(album|showcase|user)/.test(parts[0]) && !parts.includes("video"))) return null;
    const hash = u.searchParams.get("h") || (/^[0-9a-f]{8,}$/.test(parts[i + 1] || "") ? parts[i + 1] : "");
    return { on: "vimeo", id: parts[i], ...(hash ? { hash } : {}), ...when };
  }
  return /\.(mp4|m4v|webm|ogv)$/i.test(u.pathname)
    ? { on: "file", id: u.origin + u.pathname + u.search, ...when }
    : null;
}

/** The one address a video is kept under, however it was linked. With `at`, one that opens at that second. */
export function clipUrl(c: Clip, at = 0) {
  const t = Math.floor(at);
  if (c.on === "youtube")
    return !c.id
      ? `https://www.youtube.com/playlist?list=${c.list}`
      : c.tall && !t
        ? `https://www.youtube.com/shorts/${c.id}`
        : `https://www.youtube.com/watch?v=${c.id}${c.list ? "&list=" + c.list : ""}${t ? `&t=${t}s` : ""}`;
  return c.on === "vimeo"
    ? `https://vimeo.com/${c.id}${c.hash ? "/" + c.hash : ""}${t ? `#t=${t}s` : ""}`
    : c.id + (t ? "#t=" + t : "");
}
