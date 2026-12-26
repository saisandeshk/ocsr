// The page of the desk. Most of the time it is asked for over a long way, so it brings along all that would be asked for next: the
// answers themselves (along.ts), and the names of the files, which are fetched then before the first of them has been read.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import type { Ahead } from "../client/chunks.ts";
import { enc } from "../shared/next.ts";
import type { WorkspaceCard } from "../shared/types.ts";
import { first } from "./along.ts";
import { type Ctx, type Http, sendText } from "./http.ts";

/** The letters that every page begins with. */
const FONTS = /^(inter-latin-opsz|jetbrains-mono-latin-wght)-normal-.*\.woff2$/;

export function pageOf(http: Http, dist: string) {
  const index = join(dist, "index.html");
  // Notes, lessons and websites bring HTML of others into this page. It is cleaned, and if something ever got past that,
  // it still could not run: only the app's own scripts may. And no website can put the desk into a frame.
  const policy = (html: string) =>
    [
      "default-src 'self'",
      `script-src 'self' 'wasm-unsafe-eval' ${[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
        .map((m) => `'sha256-${createHash("sha256").update(m[1]).digest("base64")}'`)
        .join(" ")}`,
      "style-src 'self' 'unsafe-inline'",
      "font-src 'self' data:",
      "img-src * data: blob:",
      "media-src * data: blob:",
      "frame-src * data: blob:",
      "connect-src 'self' data: blob: ws://127.0.0.1:* ws://localhost:*",
      "worker-src 'self' blob:",
      "object-src 'none'",
      "base-uri 'none'",
      "form-action 'self'",
      "frame-ancestors 'self' chrome-extension://* ocsr://window", // the helper's page, in a browser or in the app
    ].join("; ");
  /** `?at=`: where in the desk it opens. */
  return async (c: Ctx) => {
    const at = c.query("at");
    const has = await first(http, at);
    // Read each time: a new version may be built while the desk runs.
    const html = readFileSync(index, "utf8");
    const list = join(dist, "ahead.json");
    const ahead: Partial<Ahead> = existsSync(list) ? JSON.parse(readFileSync(list, "utf8")) : {};
    const work = at.startsWith("/w/");
    const now = ahead[work ? "work" : "front"];
    // Three quarters of a megabyte, for whoever has a book lying open somewhere.
    const all = (has["/workspaces"] ?? []) as WorkspaceCard[];
    const reads = all.some((w) => w.sources.some((s) => s.kind === "pdf"));
    const later = [ahead[work ? "front" : "work"], ahead.panels, reads ? ahead.book : []].flat();
    const { v } = (has["/atlas/version"] ?? {}) as { v?: string };
    const links = [
      ...(now ?? []).map((f) =>
        f.endsWith(".css")
          ? `<link rel="preload" as="style" crossorigin href="/${f}">`
          : `<link rel="modulepreload" crossorigin href="/${f}">`,
      ),
      ...readdirSync(join(dist, "assets"))
        .filter((f) => FONTS.test(f))
        .map((f) => `<link rel="preload" as="font" type="font/woff2" crossorigin href="/assets/${f}">`),
      ...(v && !work ? [`<link rel="preload" as="fetch" crossorigin href="/api/atlas?v=${v}">`] : []),
      // Fetched when all is done, while the reader looks around: the first workspace opens as fast as the tenth.
      ...later.flatMap((f) => (f && !now?.includes(f) ? [`<link rel="prefetch" crossorigin href="/${f}">`] : [])),
    ];
    const answers = JSON.stringify(has).replaceAll("<", "\\u003c");
    const more = `${links.join("")}<script type="application/json" id="along">${answers}</script></head>`;
    sendText(
      c,
      html.replace("</head>", () => more),
      {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store",
        "Content-Security-Policy": policy(html),
      },
    );
    // Most likely the reader goes on where they were. The first lesson of a day takes its time to be put together: that is now.
    const last = all[0]?.sources.find((s) => s.id === all[0].active);
    if (!work && last?.ref && /^(lesson|exercise|problem)$/.test(last.kind))
      setTimeout(() => void http.ask("/doc/" + enc(last.ref!)), 300).unref();
  };
}
