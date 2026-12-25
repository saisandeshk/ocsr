import { createHash } from "node:crypto";
import { existsSync, readFileSync, statSync } from "node:fs";
import { setDefaultAutoSelectFamilyAttemptTimeout } from "node:net";
import { join } from "node:path";
import { App } from "./app.ts";
import { home, loadConfig, root } from "./config.ts";
import { Fail, Http, inside, sendFile, typeOf } from "./http.ts";
import { modules } from "./modules.ts";
import { Store } from "./store.ts";

// By itself Node gives each address of a name a quarter of a second. From the other side of the world that is too short, and
// every site there that has an IPv6 address as well would seem to be down.
setDefaultAutoSelectFamilyAttemptTimeout(2500);

const config = loadConfig();
const http = new Http(config.port, config.key);
const app = new App(config, http, new Store());
for (const [name, load] of Object.entries(modules))
  try {
    await load(app);
  } catch (e) {
    console.error(`The ${name} module did not start:`, e);
  }

if (process.argv.includes("--dev")) {
  // Vite serves the client straight from its sources, with hot reload on its own port.
  const { createServer } = await import("vite");
  const vite = await createServer({
    configFile: join(root, "client/vite.config.ts"),
    server: { middlewareMode: true, hmr: { port: config.port + 1, host: "127.0.0.1" } },
    appType: "spa",
  });
  http.fallback = (c) =>
    new Promise((done) => {
      c.res.on("finish", () => done(undefined));
      vite.middlewares(c.req, c.res, () => {
        c.res.writeHead(404).end();
      });
    });
  app.onClose(() => vite.close());
} else {
  const dist = join(root, "client/dist");
  const index = join(dist, "index.html");
  // Notes, lessons and websites bring HTML of others into this page. It is cleaned, and if something ever got past that,
  // it still could not run: only the app's own scripts may. And no website can put the desk into a frame.
  const policy = () =>
    [
      "default-src 'self'",
      `script-src 'self' 'wasm-unsafe-eval' ${[...readFileSync(index, "utf8").matchAll(/<script>([\s\S]*?)<\/script>/g)]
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
  http.fallback = (c) => {
    let path = inside(dist, decodeURIComponent(c.url.pathname));
    if (!existsSync(path) || statSync(path).isDirectory()) path = index;
    if (!existsSync(path)) throw new Fail(503, "The app has not been built yet. Run ./ocsr build.");
    const hashed = c.url.pathname.startsWith("/assets/");
    const headers: Record<string, string> = {
      "Cache-Control": hashed ? "public, max-age=31536000, immutable" : "no-cache",
      Vary: "Accept-Encoding",
      ...(path === index ? { "Content-Security-Policy": policy() } : {}),
    };
    // Brotli copies are made at build time; over a tunnel they are the difference between instant and not.
    if (/\bbr\b/.test(String(c.req.headers["accept-encoding"])) && existsSync(path + ".br"))
      return void c.res
        .writeHead(200, { ...headers, "Content-Type": typeOf(path), "Content-Encoding": "br" })
        .end(readFileSync(path + ".br"));
    sendFile(c, path, headers);
  };
}

await http.listen(join(home, "desk.sock")).catch((e) => {
  console.error(
    e.code === "EADDRINUSE" ? `Port ${config.port} is in use. ocsr may already be running: ./ocsr status` : e.message,
  );
  process.exit(1);
});
console.log(`ocsr is at http://127.0.0.1:${config.port}/ and keeps your work in ${home}`);

let stopping = false;
for (const s of ["SIGINT", "SIGTERM"] as const)
  process.on(s, async () => {
    if (stopping) process.exit(1);
    stopping = true;
    await app.close();
    http.close();
    process.exit(0);
  });
process.on("unhandledRejection", (e) => console.error("Unhandled:", e));
