// Looks at an address for the app: whether a page may be shown in a frame, and what a video is called and made of.
// The server stands inside the reader's network, so an address from the web must never lead it to a private one: every
// name is looked up here, checked, and connected to at the very address that was checked, again for each redirect.
import { lookup as resolve } from "node:dns";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import http, { type IncomingHttpHeaders } from "node:http";
import https from "node:https";
import { BlockList, isIP, isIPv4 } from "node:net";
import { join } from "node:path";
import { createBrotliDecompress, createGunzip } from "node:zlib";
import {
  clipOf,
  clipUrl,
  seconds,
  type Chapter,
  type Clip,
  type ListItem,
  type Look,
  type Transcript,
  type VideoFacts,
  filmsIn,
} from "../../shared/web.ts";
import { decoded, lastOf } from "../../shared/pdf.ts";
import type { App } from "../app.ts";
import { cache } from "../config.ts";
import { foundChapters } from "./chapters.ts";
import { Fail } from "../http.ts";

/* ── Reading from the web, safely ────────────────────────────────────────── */

const closed = new BlockList();
const open6 = new BlockList();
open6.addSubnet("2000::", 3, "ipv6");
for (const [a, n] of [
  ["0.0.0.0", 8],
  ["10.0.0.0", 8],
  ["100.64.0.0", 10],
  ["127.0.0.0", 8],
  ["169.254.0.0", 16],
  ["172.16.0.0", 12],
  ["192.0.0.0", 24],
  ["192.0.2.0", 24],
  ["192.88.99.0", 24],
  ["192.168.0.0", 16],
  ["198.18.0.0", 15],
  ["198.51.100.0", 24],
  ["203.0.113.0", 24],
  ["224.0.0.0", 3],
] as const)
  closed.addSubnet(a, n, "ipv4");
// Addresses that carry another one inside (Teredo, 6to4), and those kept for examples.
for (const [a, n] of [
  ["2001::", 23],
  ["2001:db8::", 32],
  ["2002::", 16],
  ["3fff::", 20],
] as const)
  closed.addSubnet(a, n, "ipv6");
/** Whether an address is one that only this machine or its network can reach. */
export const isPrivate = (ip: string) =>
  isIPv4(ip) ? closed.check(ip, "ipv4") : !open6.check(ip, "ipv6") || closed.check(ip, "ipv6");

type Options = {
  limit?: number;
  ms?: number;
  /** Which kinds of answers are worth reading. */ want?: RegExp;
  may?: (ip: string) => boolean;
};
// Tests keep their web on this machine; nothing else sets this.
const allowed = process.env.OCSR_ALLOW_PRIVATE === "1" ? () => true : (ip: string) => !isPrivate(ip);
type Got = { url: string; status: number; headers: IncomingHttpHeaders; type: string; body: Buffer };
const inward = () => new Fail(403, "That address is on a private network. The desk only looks at pages on the web.");

function once(url: URL, { limit = 512 << 10, want = /./, may = allowed }: Options, signal: AbortSignal) {
  return new Promise<Got>((done, fail) => {
    if (!/^https?:$/.test(url.protocol)) throw new Fail(400, "Only web addresses can be looked at.");
    const ip = url.hostname.replace(/^\[|\]$/g, "");
    if (isIP(ip) && !may(ip)) throw inward();
    url.username = url.password = "";
    const lookup = (name: string, o: any, found: (e: Error | null, ...a: any[]) => void) =>
      resolve(name, { ...o, all: true as const }, (e, list: { address: string; family: number }[]) => {
        if (e) return found(e);
        const ok = list.filter((x) => may(x.address));
        if (!ok.length) found(inward());
        else if (o.all) found(null, ok);
        else found(null, ok[0].address, ok[0].family);
      });
    const how = {
      agent: false as const,
      signal,
      lookup,
      headers: {
        "User-Agent": "ocsr/1.0",
        Accept: "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en",
        "Accept-Encoding": "gzip, br",
      },
    };
    const req = (url.protocol === "https:" ? https : http).get(url, how, (res) => {
      const { statusCode: status = 0, headers } = res;
      const type = (headers["content-type"] || "").split(";")[0].trim().toLowerCase();
      const parts: Buffer[] = [];
      let size = 0;
      const end = () => {
        done({ url: url.href, status, headers, type, body: Buffer.concat(parts).subarray(0, limit) });
        req.destroy();
      };
      if ((status >= 300 && status < 400 && headers.location) || !want.test(type)) return end();
      const packed = headers["content-encoding"];
      const body =
        packed === "gzip" ? res.pipe(createGunzip()) : packed === "br" ? res.pipe(createBrotliDecompress()) : res;
      // What arrived before a page broke off is still worth reading.
      body
        .on("data", (d: Buffer) => {
          parts.push(d);
          if ((size += d.length) >= limit) end();
        })
        .on("end", end)
        .on("error", end);
      res.on("error", end).on("aborted", end);
    });
    req.on("error", fail);
  });
}
export async function get(href: string, o: Options = {}): Promise<Got> {
  const signal = AbortSignal.timeout(o.ms ?? 6000);
  let url: URL;
  try {
    url = new URL(href);
  } catch {
    throw new Fail(400, "That is not an address.");
  }
  for (let hop = 0; hop < 6; hop++) {
    const r = await once(url, o, signal).catch((e) => {
      throw e instanceof Fail
        ? e
        : new Fail(
            502,
            e?.name === "AbortError" || e?.name === "TimeoutError"
              ? `${url.hostname} takes too long to answer.`
              : `${url.hostname} could not be reached.`,
          );
    });
    const to = r.status >= 300 && r.status < 400 && r.headers.location;
    if (!to) return r;
    try {
      url = new URL(to, url);
    } catch {
      break;
    }
  }
  throw new Fail(502, `${url.hostname} keeps sending us elsewhere.`);
}

/** What the site calls a file that it sends, when it says so. */
export function nameIn(h: IncomingHttpHeaders) {
  const said = String(h["content-disposition"] ?? "");
  const [, exact, plain] =
    /filename\*=(?:utf-8|iso-8859-1)?''([^;]+)/i.exec(said) ?? /()filename="?([^";]+)/i.exec(said) ?? [];
  return decoded((exact || plain || "").trim());
}

/* ── A page ──────────────────────────────────────────────────────────────── */

/** Whether a browser would show this answer inside a page of ours, which is on plain http. Several policies must all agree. */
export function mayFrame(h: IncomingHttpHeaders) {
  const rules = String(h["content-security-policy"] || "")
    .split(",")
    .flatMap((p) =>
      p
        .split(";")
        .map((d) => d.trim().toLowerCase().split(/\s+/))
        .filter(([n]) => n === "frame-ancestors")
        .slice(0, 1),
    );
  // With frame-ancestors present, browsers do not read the older header at all.
  return rules.length
    ? rules.every(([, ...from]) => from.some((s) => s === "*" || s === "http:" || s === "http://*"))
    : !/deny|sameorigin/i.test(String(h["x-frame-options"] || ""));
}
const names: Record<string, string> = {
  amp: "&",
  lt: "<",
  gt: ">",
  quot: '"',
  apos: "'",
  nbsp: " ",
  ndash: "–",
  mdash: "—",
  middot: "·",
  bull: "•",
  laquo: "«",
  raquo: "»",
  hellip: "…",
  rsquo: "’",
  lsquo: "‘",
  ldquo: "“",
  rdquo: "”",
};
const plain = (s: string) =>
  s
    .replace(/&(?:#(\d+)|#x([\da-f]+)|(\w+));/gi, (all, d, x, n) =>
      d || x
        ? String.fromCodePoint(Math.min(0x10ffff, d ? Number(d) : parseInt(x, 16)) || 0xfffd)
        : (names[n.toLowerCase()] ?? all),
    )
    .replace(/\s+/g, " ")
    .trim();
const attrs = (tag: string) =>
  Object.fromEntries(
    [...tag.matchAll(/(?<![\w:-])([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g)].map((m) => [
      m[1].toLowerCase(),
      plain(m[2] ?? m[3] ?? m[4]),
    ]),
  );
/** What stands in the tags of this name. Behind the last ">" there is no whole one, and from every "<" there to look for its end takes
 *  minutes in a page that is made of them. */
export const tagsOf = (html: string, name: "link" | "meta") =>
  [...html.slice(0, html.lastIndexOf(">") + 1).matchAll(new RegExp(`<${name}\\b[^>]*>`, "gi"))].map((m) => attrs(m[0]));
/** The title and the icon a page gives itself. */
export function readPage(html: string, base: string) {
  const icons = tagsOf(html, "link").filter((a) => a.href && /(^|\s)icon(\s|$)/i.test(a.rel || ""));
  const best =
    icons.find((a) => /svg/.test((a.type || "") + a.href)) ||
    icons.find((a) => /32|48|64/.test(a.sizes || "")) ||
    icons[0];
  let icon = "";
  try {
    icon = new URL(best?.href || "/favicon.ico", base).href;
  } catch {}
  const og = tagsOf(html, "meta").find((a) => (a.property || a.name) === "og:title")?.content;
  const at = html.search(/<title\b/i);
  const title = at < 0 ? "" : /^[^>]*>([^<]*)/.exec(html.slice(at))?.[1];
  return { title: (plain(title || "") || og || "").slice(0, 300), icon };
}
export const text = (r: Pick<Got, "headers" | "body">) => {
  const set =
    /charset=["']?([\w-]+)/i.exec(r.headers["content-type"] || "")?.[1] ||
    /<meta[^>]+charset=["']?([\w-]+)/i.exec(r.body.subarray(0, 2048).toString("latin1"))?.[1];
  try {
    return new TextDecoder(set || "utf-8").decode(r.body);
  } catch {
    return r.body.toString("utf8");
  }
};

export async function look(href: string, o: Options = {}): Promise<Look> {
  const r = await get(href, { ...o, want: /html/ });
  const html = /html/.test(r.type) ? text(r) : "";
  const { title, icon } = readPage(html, r.url);
  const films = r.status < 400 ? filmsIn(html, r.url).slice(0, 20) : [];
  const p =
    icon && /html/.test(r.type)
      ? await get(icon, { ...o, ms: 3000, limit: 64 << 10, want: /^image\// }).catch(() => null)
      : null;
  // An error page, or a check for robots, does not speak for the page behind it.
  return {
    frame: mayFrame(r.headers) ? "yes" : "no",
    // A file is known by its name.
    title: r.status >= 400 ? "" : /html/.test(r.type) ? title : nameIn(r.headers) || lastOf(new URL(r.url)),
    type: r.type,
    ...(films.length ? { films } : {}),
    icon:
      p?.status === 200 && p.body.length && p.body.length < 64 << 10
        ? `data:${p.type};base64,${p.body.toString("base64")}`
        : "",
  };
}

/* ── A video ─────────────────────────────────────────────────────────────── */

/** Every value kept under `key`, however deep. */
function* under(o: any, key: string): Generator<any> {
  if (o && typeof o === "object")
    for (const [k, v] of Object.entries(o)) {
      if (k === key) yield v;
      yield* under(v, key);
    }
}
const said = (o: any): string => o?.simpleText ?? o?.content ?? (o?.runs || []).map((r: any) => r.text).join("");
const data = (html: string, name: string) => {
  try {
    return JSON.parse(new RegExp(name + " = (\\{.*?\\});(?:var |</script>)", "s").exec(html)?.[1] || "");
  } catch {
    return null;
  }
};

/** Chapters written into a description: at least three lines with a time, the first at 0:00, in order. That is YouTube's own rule. */
export function chaptersIn(description: string): Chapter[] {
  const out: Chapter[] = [];
  for (const line of description.split("\n")) {
    const m = /^\W*((?:\d+:)?\d?\d:\d\d)\W+(.+)|^(.+?)\W+((?:\d+:)?\d?\d:\d\d)\W*$/.exec(line.trim());
    const at = m && seconds(m[1] || m[4]);
    if (m && at !== undefined && at !== null) out.push({ at, title: (m[2] || m[3]).trim() });
  }
  return out.length > 2 && out[0].at === 0 && out.every((c, i) => !i || c.at > out[i - 1].at) ? out : [];
}
/** What YouTube's own pages say. Nothing here is promised by anybody, so every part may be missing and the rest still counts. */
export function readWatch(html: string) {
  const d = data(html, "ytInitialData");
  const v = data(html, "ytInitialPlayerResponse")?.videoDetails;
  const marks = new Map<number, string>();
  for (const m of under(d, "macroMarkersListItemRenderer")) {
    const at = m?.onTap?.watchEndpoint?.startTimeSeconds ?? seconds(said(m?.timeDescription));
    const title = said(m?.title);
    if (at !== undefined && title && !marks.has(at)) marks.set(at, title);
  }
  return {
    title: (v?.title || "") as string,
    by: (v?.author || "") as string,
    seconds: Number(v?.lengthSeconds) || undefined,
    about: String(v?.shortDescription || "").slice(0, 12_000),
    apart: /"playableInEmbed":false/.test(html),
    chapters:
      marks.size > 1
        ? [...marks].map(([at, title]) => ({ at, title })).sort((a, b) => a.at - b.at)
        : chaptersIn(v?.shortDescription || ""),
  };
}
/** `all`: how many it has, also those that nobody can watch and those that are not on this page. */
export function readList(html: string): { title: string; items: ListItem[]; all: number } {
  const d = data(html, "ytInitialData");
  const items: ListItem[] = [];
  for (const v of under(d, "lockupViewModel")) {
    const id = v?.contentId;
    const title = said(v?.metadata?.lockupMetadataViewModel?.title);
    if (/^[\w-]{11}$/.test(id || "") && title && !items.some((i) => i.id === id))
      items.push({
        id,
        title,
        seconds: [...under(v, "thumbnailBadgeViewModel")].map((b) => seconds(b?.text)).find((n) => n),
      });
  }
  for (const v of under(d, "playlistVideoRenderer"))
    if (v?.videoId && !items.some((i) => i.id === v.videoId))
      items.push({ id: v.videoId, title: said(v.title), seconds: Number(v.lengthSeconds) || undefined });
  const all = [...under(d?.header, "metadataParts")]
    .flat()
    .map((p) => /^([\d,.]+) videos?$/.exec(said(p?.text))?.[1])
    .find((n) => n);
  return {
    title: String(d?.metadata?.playlistMetadataRenderer?.title || ""),
    items,
    all: Number(all?.replace(/\D/g, "")) || items.length,
  };
}
/** A playlist as it stands beside one of its videos. */
export function readPanel(html: string): ListItem[] {
  const p = data(html, "ytInitialData")?.contents?.twoColumnWatchNextResults?.playlist;
  return [...under(p, "playlistPanelVideoRenderer")].flatMap((v) =>
    v?.videoId ? [{ id: v.videoId, title: said(v.title), seconds: seconds(said(v.lengthText)) }] : [],
  );
}
/** The playlists on the page that a channel has for them. */
export function readShelf(html: string): { id: string; title: string }[] {
  return [...under(data(html, "ytInitialData"), "lockupViewModel")].flatMap((v) => {
    const title = said(v?.metadata?.lockupMetadataViewModel?.title);
    return title && /^PL[\w-]{8,}$/.test(v?.contentId || "") ? [{ id: v.contentId as string, title }] : [];
  });
}
const big = { limit: 6 << 20, ms: 9000, want: /html/ };
async function page<T>(url: string, read: (html: string) => T) {
  const r = await get(url, big).catch(() => null);
  return r?.status === 200 ? read(text(r)) : null;
}
/** The page of a playlist has its first hundred videos. The others stand beside a video of it, some hundred at a time. Adds them, and
 *  says how many it could not get. */
async function further({ items, all }: ReturnType<typeof readList>, list: string) {
  const had = new Set(items.map((i) => i.id));
  for (let n = 0; n < 8 && items.length < all; n++) {
    const at = `v=${items.at(-1)!.id}&list=${list}&index=${items.length}`;
    const next = (await page(`https://www.youtube.com/watch?${at}&hl=en`, readPanel))?.filter((i) => !had.has(i.id));
    // What does not stand there either is hidden, and missed by nobody.
    if (next && !next.length) return 0;
    if (!next) break;
    for (const i of next) (had.add(i.id), items.push(i));
  }
  return Math.max(0, all - items.length);
}
/** About one video, or about a playlist when no video of it is named. Null when nobody will say anything: it is gone, or private. */
async function facts(c: Clip): Promise<VideoFacts | null> {
  if (c.on === "file") return { title: "", by: "", chapters: [] };
  const home =
    c.on === "youtube" ? "https://www.youtube.com/oembed?format=json&url=" : "https://vimeo.com/api/oembed.json?url=";
  const yt = c.on === "youtube";
  const [o, w, l] = await Promise.all([
    get(home + encodeURIComponent(clipUrl(c)), { want: /json/ })
      .then((r) => (r.status === 200 ? JSON.parse(r.body.toString()) : null))
      .catch(() => null),
    yt && c.id ? page(`https://www.youtube.com/watch?v=${c.id}&hl=en`, readWatch) : null,
    yt && !c.id ? page(`https://www.youtube.com/playlist?list=${c.list}&hl=en`, readList) : null,
  ]);
  if (!o && !w?.title && !l?.items.length) return null;
  const missing = l && l.items.length && l.all >= 100 ? await further(l, c.list!) : undefined;
  return {
    title: o?.title || w?.title || l?.title || "",
    by: o?.author_name || w?.by || "",
    shape:
      o?.width && o?.height && c.id
        ? Math.abs(o.width / o.height - 16 / 9) < 0.03
          ? 16 / 9
          : o.width / o.height
        : undefined,
    seconds: w?.seconds || o?.duration,
    chapters: w?.chapters || [],
    ...(w ? { about: w.about } : o?.description ? { about: String(o.description).slice(0, 12_000) } : {}),
    ...(w?.apart ? { apart: true } : {}),
    items: l?.items,
    ...(missing === undefined ? {} : { missing }),
  };
}

export default function (app: App) {
  /** Answers are kept for a while; a failure is asked again. */
  const known = new Map<string, { at: number; look: Promise<Look> }>();
  const dir = join(cache, "video");
  const day = 864e5;
  mkdirSync(dir, { recursive: true });
  app.route("GET", "/api/web/look", (c) => {
    const url = c.query("url");
    const old = known.get(url);
    if (old && Date.now() - old.at < 6e5) return old.look;
    const now = look(url);
    known.delete(url);
    known.set(url, { at: Date.now(), look: now });
    now.catch(() => known.delete(url));
    if (known.size > 300) known.delete(known.keys().next().value!);
    return now;
  });
  const read = (file: string) => {
    try {
      return JSON.parse(readFileSync(file, "utf8"));
    } catch {
      return null;
    }
  };
  /** What is known of a video or a playlist. A week later it is asked again. */
  const about = async (url: string): Promise<VideoFacts | null> => {
    const clip = clipOf(url);
    if (!clip) throw new Fail(400, "That is not a video.");
    if (clip.on === "file") return facts(clip);
    if (clip.id) delete clip.list;
    const file = join(dir, `${clip.on}-${clip.id || clip.list}.json`);
    const old = existsSync(file) ? (read(file) as VideoFacts | null) : null;
    // One that was kept before descriptions were is asked for again, and so is a long playlist of which only a part is here.
    const kept = clip.id ? old?.about !== undefined : old?.missing !== undefined || (old?.items?.length ?? 0) < 90;
    const whole = old && (clip.on !== "youtube" || kept);
    const long = old?.missing ? day / 24 : 7 * day;
    const parted = (f: VideoFacts | null) =>
      f && clip.on === "youtube" && clip.id && !f.chapters.length ? { ...f, chapters: foundChapters(clip.id) } : f;
    if (whole && Date.now() - statSync(file).mtimeMs < long) return parted(old);
    const now = await facts(clip);
    if (now) writeFileSync(file, JSON.stringify(now));
    return parted(now ?? old);
  };
  app.offer("video", about);
  app.offer("shelf", async (channel: string) => (await page(`${channel}/playlists?hl=en`, readShelf)) ?? []);
  app.route("GET", "/api/web/video", (c) => about(c.query("url")));
  // A transcript is read once by the reader's own player (see helper/site.js), and is here the next time.
  const lines = (id: string) => {
    if (!/^[\w-]{11}$/.test(id)) throw new Fail(400, "That is not a video.");
    return join(dir, id + ".lines.json");
  };
  app.route("GET", "/api/web/lines/:id", (c) => read(lines(c.params.id)));
  app.route("PUT", "/api/web/lines/:id", async (c) => {
    const file = lines(c.params.id);
    const t = await c.json<Transcript>(4 << 20);
    const ok =
      Array.isArray(t.lines) &&
      t.lines.length &&
      t.lines.every((l) => Number.isFinite(l?.at) && Number.isFinite(l.for) && typeof l.text === "string");
    if (!ok) throw new Fail(400, "Expected the lines of a transcript.");
    writeFileSync(
      file,
      JSON.stringify({
        lang: String(t.lang),
        lines: t.lines.map(({ at, for: long, text }) => ({ at, for: long, text })),
      }),
    );
    return {};
  });
}
