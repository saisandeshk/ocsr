// Web servers that the owner writes or runs on this machine, beside their code: what comes for p8080.localhost is passed on to
// port 8080 here (see shared/ports.ts), and a program that begins to listen is announced.
import { createHmac, timingSafeEqual } from "node:crypto";
import { readdirSync, readFileSync, readlinkSync } from "node:fs";
import http, { type IncomingHttpHeaders, type IncomingMessage, type ServerResponse } from "node:http";
import https from "node:https";
import { basename } from "node:path";
import type { Duplex } from "node:stream";
import { named, portOf, through, type Port } from "../../shared/ports.ts";
import type { App } from "../app.ts";
import { Fail } from "../http.ts";

/** Ports on which something listens here, and the number of the socket. Asked of the system, because knocking would disturb a
    server that takes one visitor and ends. */
export function listening(own = false) {
  const out = new Map<number, string>();
  const me = String(process.getuid?.());
  for (const f of ["tcp", "tcp6"]) {
    let text = "";
    try {
      text = readFileSync("/proc/net/" + f, "latin1");
    } catch {}
    for (const l of text.split("\n").slice(1)) {
      const [, at, , state, , , , uid, , socket] = l.trim().split(/\s+/);
      if (state === "0A" && (!own || uid === me)) out.set(parseInt(at.split(":")[1], 16), socket);
    }
  }
  return out;
}
/** What its owner calls a program: server.py and not python3, http.server for "python3 -m http.server". */
export function called([first, ...args]: string[]) {
  const name = basename(first);
  if (!/^(python|node|deno|bun|ruby|perl|php|java|bash|sh)[\d.]*$/.test(name)) return name;
  for (const a of args)
    if (/^(-e|-c|-p|--eval|--print)$/.test(a))
      break; // what follows is a program, not the name of one
    else if (a && a[0] !== "-") return basename(a);
  return name;
}
/** The program that holds a socket, when it was started in a workspace: its terminals and runs carry the workspace's name. */
function holder(socket: string) {
  const want = `socket:[${socket}]`;
  for (const pid of readdirSync("/proc").filter((p) => /^\d+$/.test(p)))
    try {
      const env = readFileSync(`/proc/${pid}/environ`, "utf8");
      const workspace = /(?:^|\0)OCSR_WORKSPACE=([^\0]+)/.exec(env)?.[1];
      if (!workspace) continue;
      const dir = `/proc/${pid}/fd/`;
      if (readdirSync(dir).some((n) => readlinkSync(dir + n) === want))
        return { workspace, by: called(readFileSync(`/proc/${pid}/cmdline`, "utf8").split("\0")) };
    } catch {}
  return null;
}
/** Ports where one expects a page. A name server or a game on another port is nobody's website. */
const pages = /^(80|3\d{3}|4200|4321|5000|5001|5173|5174|6006|7860|8\d{3}|9000|9090)$/;

export default function (app: App) {
  const pass = createHmac("sha256", app.config.key).update("ports").digest("base64url");
  const same = (v: unknown, what = pass) =>
    typeof v === "string" && v.length === what.length && timingSafeEqual(Buffer.from(v), Buffer.from(what));
  const cookie = /(?:^|;\s*)ocsr-port=([^;]+)/;
  // The helper brings the desk's key itself, where the browser would leave a cookie out.
  const may = (req: IncomingMessage) =>
    same(req.headers["x-ocsr-pass"]) ||
    same(req.headers["x-ocsr-pass"], app.config.key) ||
    same(cookie.exec(req.headers.cookie ?? "")?.[1]);
  const text = (p: Port) => `localhost:${p.port}`;
  const base = (p: Port) => `http${p.secure ? "s" : ""}://${text(p)}`;

  // The program sees a visitor who came to it directly.
  function inward(req: IncomingMessage, p: Port) {
    const own = "http://" + req.headers.host;
    const headers: IncomingHttpHeaders = { ...req.headers, host: text(p) };
    delete headers["x-ocsr-pass"];
    const left = (headers.cookie ?? "").split(/;\s*/).filter((c) => c && !c.startsWith("ocsr-port="));
    if (left.length) headers.cookie = left.join("; ");
    else delete headers.cookie;
    // A page that calls another program is sent on here by the helper, and the browser then keeps back who asks.
    const page = headers.origin === "null" && URL.parse(headers.referer ?? "");
    if (page && named(page.host)) headers.origin = page.origin;
    for (const h of ["origin", "referer"] as const) {
      const said = headers[h];
      const from = said && URL.parse(said);
      const it = from && named(from.host);
      if (it) headers[h] = base(it) + (h === "referer" ? said.slice(from.origin.length) : "");
      else if (said?.startsWith(own)) headers[h] = base(p) + said.slice(own.length);
    }
    return headers;
  }
  /** What it answers, as the browser at the other end of the tunnel has to read it. */
  function outward(r: IncomingMessage, req: IncomingMessage) {
    const desk = "http://" + req.headers.host;
    const out: Record<string, string | string[]> = {};
    for (const [k, v] of Object.entries(r.headers)) {
      if (
        v === undefined ||
        /^(connection|keep-alive|transfer-encoding|proxy-.*|trailer|upgrade|x-frame-options)$/.test(k)
      )
        continue;
      out[k] = v;
    }
    if (r.headers.location) {
      const to = URL.parse(r.headers.location);
      if (to && portOf(to)) out.location = through(to.href, desk);
    }
    const from = r.headers["access-control-allow-origin"];
    if (from && portOf(from))
      out["access-control-allow-origin"] = req.headers.origin === "null" ? "null" : new URL(through(from, desk)).origin;
    if (r.headers["set-cookie"])
      out["set-cookie"] = r.headers["set-cookie"].map((c) => c.replace(/;\s*domain=[^;]*/i, ""));
    // The frame around it is the desk's own doing, not something the program has to allow.
    const policy = r.headers["content-security-policy"];
    if (policy)
      out["content-security-policy"] = String(policy)
        .split(";")
        .map((x) => x.trim())
        .filter((x) => x && !/^frame-ancestors\b/i.test(x))
        .join("; ");
    return out;
  }
  const ask = (req: IncomingMessage, p: Port, more: IncomingHttpHeaders) =>
    (p.secure ? https : http).request({
      port: p.port,
      method: req.method,
      path: req.url,
      headers: { ...inward(req, p), ...more },
      agent: false,
      // Some listen on one of the two addresses only.
      lookup: (_, __, done: any) =>
        done(null, [
          { address: "127.0.0.1", family: 4 },
          { address: "::1", family: 6 },
        ]),
      autoSelectFamily: true,
      rejectUnauthorized: false, // a certificate the owner made for themselves is the usual one here
    } as https.RequestOptions);

  function request(req: IncomingMessage, res: ServerResponse) {
    const p = named(req.headers.host);
    if (!p) return false;
    const url = new URL(req.url || "/", "http://x");
    const say = (status: number, title: string, words: string, again = false) =>
      res
        .writeHead(status, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" })
        .end(page(text(p), title, words, app.store.get("prefs", "main")?.theme ?? "dark", again));
    if (url.pathname === "/.ocsr/in" && same(url.searchParams.get("pass"))) {
      const to = url.searchParams.get("to") || "/";
      res
        .writeHead(303, {
          Location: /^\/(?!\/)/.test(to) ? to : "/",
          "Set-Cookie": `ocsr-port=${pass}; Path=/; HttpOnly; Secure; SameSite=None; Partitioned`,
          "Referrer-Policy": "no-referrer",
        })
        .end();
      return true;
    }
    // Before a page may call another program, the browser asks that program by itself, and leaves out everything that would
    // tell who is asking. The question carries nothing and changes nothing. Only programs of the owner's hear it.
    const question =
      req.method === "OPTIONS" && !!req.headers["access-control-request-method"] && listening(true).has(p.port);
    if (!may(req) && !question) {
      say(401, "This desk is locked", "Open the page from inside ocsr.");
      return true;
    }
    if (url.pathname === "/.ocsr/up") {
      res.writeHead(200, { "Cache-Control": "no-store" }).end(listening().has(p.port) ? "yes" : "no");
      return true;
    }
    if (p.port === app.config.port) {
      say(400, "This is the desk itself", "It is open around this page already.");
      return true;
    }
    // Another site in the browser may show a program of yours, but not send it orders in your name.
    if (
      !question &&
      req.headers["sec-fetch-site"] === "cross-site" &&
      req.method !== "GET" &&
      req.method !== "HEAD" &&
      !req.headers["x-ocsr-pass"]
    ) {
      res.writeHead(403).end();
      return true;
    }
    const out = ask(req, p, { connection: "close" });
    out.on("response", (r) => {
      res.writeHead(r.statusCode!, r.statusMessage, outward(r, req));
      res.flushHeaders();
      r.pipe(res);
      r.on("error", () => res.destroy());
    });
    out.on("error", (e: NodeJS.ErrnoException) => {
      if (res.headersSent) return void res.destroy();
      if (!listening().has(p.port))
        return void say(
          502,
          `Nothing answers at ${text(p)} yet`,
          "Start your program. The page opens here when it does.",
          true,
        );
      say(
        502,
        `${text(p)} did not answer with a page`,
        /EPROTO|SSL|Parse Error|HPE_/i.test(`${e.code} ${e.message}`)
          ? "Something listens there, but it does not speak HTTP. If it speaks HTTPS, put https:// in front."
          : "It took the connection and closed it without an answer.",
      );
    });
    res.on("close", () => out.destroy());
    req.pipe(out);
    return true;
  }
  function upgrade(req: IncomingMessage, socket: Duplex, head: Buffer) {
    const p = named(req.headers.host);
    if (!p) return false;
    socket.on("error", () => socket.destroy());
    if (!may(req) || p.port === app.config.port) {
      socket.end("HTTP/1.1 401 Unauthorized\r\n\r\n");
      return true;
    }
    const out = ask(req, p, { connection: "Upgrade", upgrade: req.headers.upgrade });
    const line = (r: IncomingMessage) => {
      let s = `HTTP/1.1 ${r.statusCode} ${r.statusMessage}\r\n`;
      for (let i = 0; i < r.rawHeaders.length; i += 2) s += `${r.rawHeaders[i]}: ${r.rawHeaders[i + 1]}\r\n`;
      return s + "\r\n";
    };
    out.on("upgrade", (r, there, first) => {
      there.on("error", () => socket.destroy());
      socket.write(line(r));
      if (first.length) socket.write(first);
      if (head.length) there.write(head);
      there.pipe(socket).pipe(there);
    });
    out.on("response", (r) => {
      socket.write(line(r));
      r.pipe(socket);
    });
    out.on("error", () => socket.end("HTTP/1.1 502 Bad Gateway\r\n\r\n"));
    socket.on("close", () => out.destroy());
    out.end();
    return true;
  }
  app.http.aside = { request, upgrade };

  // Reached with the desk's own key, like everything under /api. Only from here does the way lead in.
  app.route("GET", "/api/ports/go", (c) => {
    const to = URL.parse(c.query("to"));
    if (!to || !portOf(to)) throw new Fail(400, "That address is not on this machine.");
    const at = new URL(through(to.href, "http://" + c.req.headers.host));
    const way = `${at.origin}/.ocsr/in?pass=${pass}&to=${encodeURIComponent(at.pathname + at.search)}`;
    c.res.writeHead(303, { Location: way, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" }).end();
  });
  /** What the owner's programs offer right now, whatever the port. */
  const offered = () =>
    [...listening(true)]
      .map(([port, socket]) => ({ port, ...holder(socket) }))
      .filter((x): x is { port: number; workspace: string; by: string } => "workspace" in x);
  app.route("GET", "/api/ports", () => offered());

  // While someone is there to be told. A program that is started again is announced again.
  let known: Map<number, string> | null = null;
  const look = setInterval(() => {
    if (!app.watched) return void (known = null);
    const now = listening(true);
    const before = known;
    known = now;
    if (!before) return;
    for (const [port, socket] of now)
      if (before.get(port) !== socket && pages.test(String(port)) && port !== app.config.port) {
        const by = holder(socket);
        if (by) app.emit("port", { port, ...by });
      }
  }, 1200).unref();
  app.onClose(() => clearInterval(look));
}

/** Said in the frame, in the desk's own clothes. */
function page(name: string, title: string, words: string, theme: string, again: boolean) {
  const look = {
    dark: "color-scheme:dark;background:#09090b;color:#a1a1aa;--ink:#f4f4f5",
    light: "color-scheme:light;background:#fff;color:#52525b;--ink:#18181b",
  };
  const css =
    theme === "light" || theme === "dark"
      ? `:root{${look[theme]}}`
      : `:root{${look.light}}@media(prefers-color-scheme:dark){:root{${look.dark}}}`;
  return `<!doctype html><meta charset="utf-8"><title>${name}</title><style>${css}body{margin:0;min-height:100vh;display:grid;place-items:center;font:14.5px/1.6 Inter,system-ui,sans-serif}main{max-width:26rem;padding:2rem;text-align:center}h1{margin:0 0 .4rem;color:var(--ink);font-size:1.15rem;font-weight:600}p{margin:0}</style><main><h1>${title}</h1><p>${words}</p></main>${
    again
      ? `<script>setInterval(()=>fetch("/.ocsr/up").then(r=>r.text()).then(t=>t==="yes"&&location.reload(),()=>{}),700)</script>`
      : ""
  }`;
}
