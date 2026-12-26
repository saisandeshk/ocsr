// A small web server: routes, sockets, static files, and the lock on the door.
import { createHash, createHmac, timingSafeEqual } from "node:crypto";
import { chmodSync, createReadStream, existsSync, rmSync, statSync } from "node:fs";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { createServer as createConnections, type Server } from "node:net";
import { basename, extname, join, normalize, sep } from "node:path";
import type { Duplex } from "node:stream";
import { brotliCompress, constants, gzip } from "node:zlib";
import { WebSocketServer, type WebSocket } from "ws";
import { notFile } from "./plain.ts";
import { voices } from "./voices.ts";

export class Fail extends Error {
  status: number;
  /** What to type in a terminal, where only that helps. */ type?: string;
  constructor(status: number, message: string, type?: string) {
    super(message);
    this.status = status;
    this.type = type;
  }
}

/** The disk has no room, or this user's part of it. 13: how SQLite says so. */
export const full = (e: any) => ["ENOSPC", "EDQUOT"].includes(e?.code) || e?.errcode === 13;
/** What the system refused, in words, where the reader can do something about it. */
function said(e: any) {
  const name = basename(String(e?.path ?? ""));
  if (full(e)) return new Fail(507, "The disk is full, so nothing can be kept until there is room again.");
  if (notFile(e)) return new Fail(400, e.message);
  if (/^ERR_FS_CP_(FIFO_PIPE|SOCKET|UNKNOWN)$/.test(e?.code))
    return new Fail(400, "It holds a named pipe, a socket or a device, and those cannot be copied.");
  if (!name) return e;
  if (["EACCES", "EPERM"].includes(e.code))
    return new Fail(403, `The permissions of ${name} do not allow that. In the terminal, chmod u+rwX changes them.`);
  if (e.code === "ELOOP") return new Fail(400, `${name} is a link that leads back to itself.`);
  if (e.code === "ENOENT") return new Fail(404, `${name} is not there.`);
  return e;
}

export type Ctx = {
  req: IncomingMessage;
  res: ServerResponse;
  url: URL;
  params: Record<string, string>;
  query: (name: string) => string;
  json: <T = any>(limit?: number) => Promise<T>;
  bytes: (limit?: number) => Promise<Buffer>;
  /** What is at this address stays the same for good, because the address names its version: the browser need not ask again. */
  forGood: () => void;
};
/** Return a value to send it as JSON, or write to `res` yourself and return nothing. */
export type Handler = (c: Ctx) => unknown | Promise<unknown>;
export type SocketHandler = (ws: WebSocket, c: Pick<Ctx, "req" | "url" | "params" | "query">) => void;

type Route = { method: string; test: RegExp; names: string[]; handle: Handler };
type Socket = { test: RegExp; names: string[]; handle: SocketHandler };

// "/api/x/:id/files/*path" → a pattern; * takes the rest, slashes included.
function pattern(path: string) {
  const names: string[] = [];
  const source = path.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/([:*])(\w+)/g, (_, kind, name) => {
    names.push(name);
    return kind === ":" ? "([^/]+)" : "(.*)";
  });
  return { test: new RegExp("^" + source + "$"), names };
}

const types: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".webmanifest": "application/manifest+json",
  ".wasm": "application/wasm",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".pdf": "application/pdf",
  ".txt": "text/plain; charset=utf-8",
  ".md": "text/plain; charset=utf-8",
  ".mp4": "video/mp4",
  ".ttf": "font/ttf",
};
export const typeOf = (path: string) => types[extname(path).toLowerCase()] || "application/octet-stream";

/** Sends a file, with ranges (PDFs and video need them) and a validator. */
export function sendFile(c: Pick<Ctx, "req" | "res">, path: string, headers: Record<string, string> = {}) {
  if (!existsSync(path) || !statSync(path).isFile()) throw new Fail(404, "No such file.");
  const info = statSync(path);
  const etag = `"${info.size.toString(36)}-${info.mtimeMs.toString(36)}"`;
  const base = {
    "Content-Type": typeOf(path),
    "Accept-Ranges": "bytes",
    ETag: etag,
    "Cache-Control": "no-cache",
    ...headers,
  };
  if (c.req.headers["if-none-match"] === etag) return void c.res.writeHead(304, base).end();
  const range = /^bytes=(\d*)-(\d*)$/.exec(c.req.headers.range || "");
  let start = 0;
  let end = info.size - 1;
  if (range && (range[1] || range[2])) {
    start = range[1] ? Number(range[1]) : Math.max(0, info.size - Number(range[2]));
    if (range[1] && range[2]) end = Math.min(end, Number(range[2]));
    if (start > end) return void c.res.writeHead(416, { "Content-Range": `bytes */${info.size}` }).end();
    c.res.writeHead(206, {
      ...base,
      "Content-Range": `bytes ${start}-${end}/${info.size}`,
      "Content-Length": end - start + 1,
    });
  } else c.res.writeHead(200, { ...base, "Content-Length": info.size });
  if (c.req.method === "HEAD" || !info.size) return void c.res.end();
  const stream = createReadStream(path, { start, end });
  c.res.on("close", () => stream.destroy());
  stream.pipe(c.res);
}

/** Sends JSON. Large answers (the roadmap, a long lesson) are compressed, and not sent again when the browser still has them. */
function sendJson({ req, res }: Ctx, out: unknown) {
  const body = JSON.stringify(out);
  const head: Record<string, string> = { "Content-Type": "application/json", "Cache-Control": "no-store" };
  if (body.length >= 4096 && req.method === "GET") {
    head.ETag = `"${createHash("sha1").update(body).digest("base64url")}"`;
    head["Cache-Control"] = "private, no-cache";
    if (req.headers["if-none-match"] === head.ETag) return void res.writeHead(304, head).end();
  }
  const kept = res.getHeader("Cache-Control");
  if (kept) head["Cache-Control"] = String(kept);
  sendText({ req, res }, body, head);
}
/** Sends a text, small when that is worth the while. */
export function sendText({ req, res }: Pick<Ctx, "req" | "res">, body: string, head: Record<string, string>) {
  if (body.length < 1400) return void res.writeHead(200, head).end(body);
  const takes = String(req.headers["accept-encoding"]);
  const send = (how: string) => (e: Error | null, z: Buffer) =>
    void (e
      ? res.destroy(e)
      : res.writeHead(200, { ...head, "Content-Encoding": how, Vary: "Accept-Encoding" }).end(z));
  if (/\bbr\b/.test(takes)) brotliCompress(body, { params: { [constants.BROTLI_PARAM_QUALITY]: 5 } }, send("br"));
  else if (/\bgzip\b/.test(takes)) gzip(body, { level: 5 }, send("gzip"));
  else res.writeHead(200, head).end(body);
}

export class Http {
  routes: Route[] = [];
  sockets: Socket[] = [];
  key: Buffer;
  port: number;
  /** Serves the client. Set once, to the built files or to Vite while developing. */
  fallback: (c: Ctx) => unknown = () => {
    throw new Fail(404, "Nothing here.");
  };
  /** Set by the ports module: takes what is meant for a program of the owner's, by the name it was asked for. */
  aside?: {
    request: (req: IncomingMessage, res: ServerResponse) => boolean;
    upgrade: (req: IncomingMessage, socket: Duplex, head: Buffer) => boolean;
  };
  server = createServer((req, res) => void this.handle(req, res));
  // A list of a thousand names is a tenth of its size when it is packed, and most desks are at the end of a tunnel.
  wss = new WebSocketServer({ noServer: true, maxPayload: 32 << 20, perMessageDeflate: { threshold: 4096 } });

  constructor(port: number, key: string) {
    this.port = port;
    this.key = Buffer.from(key);
    // Whoever reads for a while finds the way still open. By itself Node closes it after five seconds, and every click after that
    // would first have to go to the machine and back to open another.
    this.server.keepAliveTimeout = 10 * 60_000;
    this.server.headersTimeout = 11 * 60_000;
    // Nor is a book too slow that takes more than five minutes to come from the laptop.
    this.server.requestTimeout = 0;
    // Any website and everybody on this machine can knock here. Nothing that they send may end the desk, nor a connection that breaks.
    this.server.on("upgrade", (req, socket, head) => {
      socket.on("error", () => socket.destroy());
      try {
        this.upgrade(req, socket, head);
      } catch (e) {
        console.error("A connection was refused:", e);
        socket.destroy();
      }
    });
    voices(this);
  }

  route(method: string, path: string, handle: Handler) {
    this.routes.push({ method, ...pattern(path), handle });
  }
  socket(path: string, handle: SocketHandler) {
    this.sockets.push({ ...pattern(path), handle });
  }

  async listen(socket?: string) {
    await new Promise<void>((done, fail) => {
      this.server.once("error", fail);
      this.server.listen(this.port, "127.0.0.1", () => done());
    });
    if (socket) await this.beside(socket);
  }
  private own?: Server;
  /** The same desk behind a socket in its owner's folder. On a machine that many share, anyone can listen on the port while the desk
   *  is away, and hear what its window sends. This nobody else can open, or put something in its place. The app comes in here. */
  private async beside(path: string) {
    rmSync(path, { force: true }); // left by a desk that was killed
    const own = createConnections({ allowHalfOpen: true }, (s) => void this.server.emit("connection", s));
    const there = await new Promise<boolean>((done) => {
      own.once("error", (e) => (console.error("The desk has only its port:", e.message), done(false)));
      own.listen(path, () => done(true));
    });
    if (!there) return;
    chmodSync(path, 0o600);
    this.own = own;
  }
  close() {
    this.own?.close(); // this takes the socket away as well
    this.server.close();
    this.server.closeAllConnections();
  }

  // Only this machine may connect, only under its own name (a page elsewhere cannot point a name at us),
  // and only with the key. Everything the API can do, including running code, sits behind this.
  private ours(req: IncomingMessage) {
    return /^(127\.0\.0\.1|localhost)(:\d+)?$/.test(req.headers.host || "");
  }
  private same(value: string | undefined) {
    const b = Buffer.from(value || "");
    return b.length === this.key.length && timingSafeEqual(b, this.key);
  }
  private allowed(req: IncomingMessage) {
    const cookie = /(?:^|;\s*)ocsr=([^;]+)/.exec(req.headers.cookie || "")?.[1];
    return this.same(cookie) || this.same(req.headers.authorization?.replace(/^Bearer /, ""));
  }
  private foreign(req: IncomingMessage) {
    const o = req.headers.origin;
    return !!o && o !== `http://${req.headers.host}`;
  }

  /** What a GET of this address would answer ("/workspaces"), for whoever sends it along with something else. Undefined when it is
   *  refused, or no plain answer. */
  async ask(path: string): Promise<unknown> {
    const url = new URL("/api" + path, "http://x");
    try {
      for (const r of this.routes) {
        const m = r.method === "GET" && r.test.exec(url.pathname);
        if (!m) continue;
        const c = this.ctx(nobody, nobody, url);
        r.names.forEach((n, i) => (c.params[n] = decodeURIComponent(m[i + 1])));
        return await r.handle(c);
      }
    } catch {} // the window asks for it, and hears why
  }

  /** What was done lately under a name, and what the answer was. */
  private deeds = new Map<string, Promise<unknown>>();
  /** A window that has heard no answer says it again (client/src/core/sure.ts). It is done once, and the answer is the same. */
  private once(name: string, act: () => unknown) {
    let deed = this.deeds.get(name);
    if (!deed) {
      deed = Promise.resolve().then(act);
      this.deeds.set(name, deed);
      deed.catch(() => this.deeds.delete(name));
      if (this.deeds.size > 1000) this.deeds.delete(this.deeds.keys().next().value!);
    }
    return deed;
  }

  private ctx(req: IncomingMessage, res: ServerResponse, url: URL): Ctx {
    const bytes = (limit = 64 << 20) =>
      new Promise<Buffer>((done, fail) => {
        const parts: Buffer[] = [];
        let size = 0;
        req.on("data", (d: Buffer) => {
          size += d.length;
          if (size > limit) {
            fail(new Fail(413, "That is too large."));
            req.destroy();
          } else parts.push(d);
        });
        req.on("end", () => done(Buffer.concat(parts)));
        req.on("error", fail);
      });
    return {
      req,
      res,
      url,
      params: {},
      query: (n) => url.searchParams.get(n) || "",
      bytes,
      forGood: () => res.setHeader("Cache-Control", "private, max-age=31536000, immutable"),
      json: async (limit) => {
        const b = await bytes(limit);
        try {
          return b.length ? JSON.parse(b.toString("utf8")) : {};
        } catch {
          throw new Fail(400, "Expected JSON.");
        }
      },
    };
  }

  private async handle(req: IncomingMessage, res: ServerResponse) {
    const url = URL.parse(req.url || "/", "http://x");
    if (!url) return void res.writeHead(400).end();
    if (this.aside?.request(req, res)) return;
    const c = this.ctx(req, res, url);
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("Referrer-Policy", "strict-origin-when-cross-origin");
    try {
      if (!this.ours(req)) throw new Fail(421, "This desk answers only on its own machine.");
      const key = url.searchParams.get("key");
      const opens = key !== null && this.same(key);
      if (opens) {
        // Trade the key in the address for a cookie. The page of the desk takes it out of the address by itself: to send the browser
        // there once more would take another way to the machine and back.
        res.setHeader("Set-Cookie", `ocsr=${this.key}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000`);
        url.searchParams.delete("key");
        if (url.pathname !== "/") return void res.writeHead(303, { Location: url.pathname + url.search }).end();
      }
      if (url.pathname === "/health") {
        // While the desk is away, anyone on a shared machine could listen in its place. So whoever has the key asks for a proof
        // that it is known here, instead of sending it. The port is in it: what a desk elsewhere has said is worth nothing.
        const word = url.searchParams.get("prove");
        const proof = createHmac("sha256", this.key).update(`desk ${this.port} ${word}`).digest("hex");
        return sendJson(c, { ok: true, app: "ocsr", ...(word && { port: this.port, proof }) });
      }
      if (!opens && !this.allowed(req)) {
        if (url.pathname.startsWith("/api/")) throw new Fail(401, "This desk is locked.");
        return void res.writeHead(401, { "Content-Type": "text/html; charset=utf-8" }).end(locked);
      }
      if (this.foreign(req) && req.method !== "GET" && req.method !== "HEAD")
        throw new Fail(403, "That request came from another site.");
      const method = req.method === "HEAD" ? "GET" : req.method;
      for (const r of this.routes) {
        const m = r.method === method && r.test.exec(url.pathname);
        if (!m) continue;
        r.names.forEach((n, i) => (c.params[n] = decodeURIComponent(m[i + 1])));
        const name = method !== "GET" && String(req.headers["x-ocsr-once"] ?? "");
        const out = await (name ? this.once(name, () => r.handle(c)) : r.handle(c));
        if (out !== undefined && !res.headersSent) sendJson(c, out);
        return;
      }
      if (url.pathname.startsWith("/api/")) throw new Fail(404, "No such address.");
      await this.fallback(c);
    } catch (e: any) {
      if (!(e instanceof Fail)) e = said(e);
      const status = e instanceof Fail ? e.status : 500;
      if (status === 500) console.error(`${req.method} ${url.pathname}`, e);
      if (res.headersSent) return void res.destroy();
      res.writeHead(status, { "Content-Type": "application/json" }).end(
        JSON.stringify({
          error: status === 500 ? "Something went wrong on the server. Its log has the details." : e.message,
          type: e instanceof Fail ? e.type : undefined,
        }),
      );
    }
  }

  /** Hands a socket to the module that is meant by this address. Says whether there is one. */
  speak(ws: WebSocket, req: IncomingMessage, path: string) {
    const url = new URL(path, "http://x");
    for (const s of this.sockets) {
      const m = s.test.exec(url.pathname);
      if (!m) continue;
      const params = Object.fromEntries(s.names.map((n, i) => [n, decodeURIComponent(m[i + 1])]));
      s.handle(ws, { req, url, params, query: (n) => url.searchParams.get(n) || "" });
      return true;
    }
    return false;
  }
  private upgrade(req: IncomingMessage, socket: Duplex, head: Buffer) {
    if (this.aside?.upgrade(req, socket, head)) return;
    const url = new URL(req.url || "/", "http://x");
    if (!this.ours(req) || this.foreign(req) || !this.allowed(req))
      return void socket.end("HTTP/1.1 401 Unauthorized\r\n\r\n");
    if (this.sockets.some((s) => s.test.test(url.pathname)))
      return void this.wss.handleUpgrade(req, socket, head, (ws) => {
        ws.on("error", () => ws.close());
        this.speak(ws, req, req.url!);
      });
    if (!this.server.listeners("upgrade").some((l) => l !== this.server.listeners("upgrade")[0]))
      socket.end("HTTP/1.1 404 Not Found\r\n\r\n");
  }
}

/** Who asks when nobody does: a route that wants to know, or to write by itself, is no plain answer. */
const nobody: any = new Proxy({}, { get: () => fails() });
const fails = () => {
  throw new Fail(400, "There is nobody here.");
};

/** Joins a path the client sent onto a folder and refuses to leave that folder. */
export function inside(folder: string, path: string) {
  const full = normalize(join(folder, path));
  if (full !== folder && !full.startsWith(folder.endsWith(sep) ? folder : folder + sep))
    throw new Fail(400, "That path leaves its folder.");
  return full;
}

const locked = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ocsr is locked</title><style>body{margin:0;height:100vh;display:grid;place-items:center;background:#09090b;color:#c9c9d0;font:15px/1.6 system-ui}main{max-width:30rem;padding:2rem}h1{color:#f4f4f5;font-size:1.3rem}code{background:#18181b;padding:.15em .45em;border-radius:5px}</style><main><h1>This desk is locked</h1><p>Open it from the ocsr icon on your laptop. Or run <code>./ocsr open</code> on the machine it runs on, and use the address it prints.</p></main>`;
