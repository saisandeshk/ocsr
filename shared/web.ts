// Addresses from the web: what the server found out about one, and which of them are videos.
import type { Line } from "./helper.ts";

export type Look = {
  /** Whether the page lets itself be shown inside another one. */
  frame: "yes" | "no";
  /** The addresses of the films that stand in it. */ films?: string[];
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
  /** What its maker wrote under it. */ about?: string;
  /** Its owner lets it play on YouTube's own page and nowhere else. */ apart?: boolean;
  /** The videos of a playlist. */ items?: ListItem[];
  /** How many more a very long playlist has. */ missing?: number;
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
    // "videoseries" stands where a player shows a whole playlist.
    if (id && /^[\w-]{11}$/.test(id) && id !== "videoseries")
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

/** The films that stand in a page, by its HTML: in a frame, in a player of its own, or as a file. What plays without end is decoration. */
export function filmsIn(html: string, base: string): string[] {
  const out = new Map<string, string>();
  const add = (href?: string) => {
    const url = href && URL.parse(href.replaceAll("&amp;", "&").replaceAll("\\/", "/"), base);
    const c = url ? clipOf(url) : null;
    if (c?.id) out.set(c.id, clipUrl({ ...c, list: undefined }));
  };
  // Behind the last end of a comment there is none, and behind the last ">" no tag: nobody looks for them there from every "<".
  const said = html.lastIndexOf("-->") + 3;
  const shown = html.slice(0, said).replace(/<!--[^]*?-->/g, "") + html.slice(said);
  for (const [tag, kind] of shown
    .slice(0, shown.lastIndexOf(">") + 1)
    .matchAll(/<(iframe|video|video-js|source|lite-youtube)\b[^>]*>/gi)) {
    const of = (name: string) =>
      new RegExp(`\\s${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`, "i").exec(tag)?.slice(1).find(Boolean);
    if (/\sloop\b/i.test(tag)) continue;
    const id = /^lite/i.test(kind) && of("videoid");
    if (id) add("https://www.youtube.com/watch?v=" + id);
    add(of("src") ?? of("data-src"));
    // Some players are told in their own words what to show.
    add(/"src"\s*:\s*"([^"]+)"/.exec(of("data-setup")?.replaceAll("&quot;", '"') ?? "")?.[1]);
  }
  return [...out.values()];
}
/** The one that a page was made for, such as that of a lecture. Beside a film from YouTube, files are its small moving pictures. */
export function filmOf(films: string[]): string {
  const apart = films.filter((f) => clipOf(f)?.on !== "file");
  const of = apart.length ? apart : films;
  return of.length === 1 ? of[0] : "";
}

/** One address for the same thing: whatever list is around a video, and whatever place on a page it leads to. */
export function addressOf(url: string) {
  const u = URL.parse(url);
  if (!u) return url;
  const clip = clipOf(u);
  if (clip?.id) return clipUrl({ on: clip.on, id: clip.id, ...(clip.hash ? { hash: clip.hash } : {}) });
  // A paper on arXiv is one, whether as its page or as its PDF.
  const paper =
    /(^|\.)arxiv\.org$/.test(u.hostname) && /^\/(?:abs|pdf|html)\/(.+?)(?:v\d+)?(?:\.pdf)?\/?$/.exec(u.pathname)?.[1];
  if (paper) return "https://arxiv.org/abs/" + paper;
  // Some pages say behind the # what they show (#/lecture/2). That is no place on them.
  if (!/^#[!/]/.test(u.hash)) u.hash = "";
  return u.href
    .replace(/^http:/, "https:")
    .replace(/^https:\/\/www\./, "https://")
    .replace(/\/(index\.html?)?$/, "");
}

/** A place in a video where something is said. */
export type SaidAt = { id: string; title: string; at: number; text: string };
/** A link somebody wrote under a video, and what it is. */
export type Linked = { url: string; title: string; kind: "code" | "notebook" | "paper" | "video" | "page" };
/** What one could use, of the links in a description: with the words that stand before them, and without the maker's other pages. */
export function linksIn(about: string): Linked[] {
  const out: Linked[] = [];
  let head = "";
  for (const line of about.split("\n")) {
    const urls = [...line.matchAll(/https?:\/\/[^\s<>"'\])]+/g)];
    if (!urls.length) {
      if (line.trim()) head = line.trim();
      else head = "";
      continue;
    }
    for (const [i, m] of urls.entries()) {
      let u: URL;
      try {
        u = new URL(m[0].replace(/[.,;:!?]+$/, ""));
      } catch {
        continue;
      }
      const at = u.hostname.replace(/^www\./, "");
      const path = u.pathname.replace(/\/+$/, "");
      if (
        /(^|\.)(twitter|x|facebook|instagram|linkedin|tiktok|patreon|discord|discordapp|twitch|reddit|t|paypal|ko-fi|buymeacoffee|threads|bsky|mastodon|amzn|amazon|spotify|teespring|nordvpn|brilliant|skillshare|snapchat|soundcloud|quora|gitter|slack|bandcamp|creativecommons|scrimba)\.\w+$/.test(
          at,
        ) ||
        /discord\.gg|geni\.us|bit\.ly|goo\.gl|ow\.ly/.test(at) ||
        /\/(slack|comments|terms|donate|support|subscribe)$/.test(path) ||
        (/youtube\.com$/.test(at) && !/^\/(watch|playlist)/.test(path)) ||
        out.some((x) => x.url === u.href)
      )
        // prettier-ignore
        continue;
      const kind = /\.ipynb$|colab\.research\.google|kaggle\.com\/code/.test(u.href)
        ? "notebook"
        : /^(gist\.)?(github\.com|gitlab\.com|codeberg\.org|huggingface\.co)$/.test(at)
          ? "code"
          : /arxiv\.org|openreview\.net|\.pdf$|aclanthology|doi\.org/.test(at + path)
            ? "paper"
            : /youtu\.be|youtube\.com|vimeo\.com/.test(at)
              ? "video"
              : "page";
      const before = line.slice(i ? urls[i - 1].index + urls[i - 1][0].length : 0, m.index);
      const words = (before.trim() ? before : i || line.slice(m.index + m[0].length).trim() ? "" : head)
        .replace(/^[\s\-–—•*►▶→>()\[\]\d.]+|[\s:\-–—•→>([]+$/g, "")
        .replace(/[\s,:]+(visit|see|at|here|on|is|via|go to)$/i, "")
        .trim();
      const name = at + (path.length > 1 ? path : "");
      out.push({ url: u.href, title: words && words.length < 110 ? words : name.slice(0, 80), kind });
    }
  }
  const order = ["notebook", "code", "paper", "page", "video"];
  return out.sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind)).slice(0, 24);
}
