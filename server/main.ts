import { existsSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { App } from "./app.ts";
import { home, loadConfig, root } from "./config.ts";
import { Fail, Http, inside, sendFile, typeOf } from "./http.ts";
import { modules } from "./modules.ts";
import { Store } from "./store.ts";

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
  http.fallback = (c) => {
    let path = inside(dist, decodeURIComponent(c.url.pathname));
    if (!existsSync(path) || statSync(path).isDirectory()) path = join(dist, "index.html");
    if (!existsSync(path)) throw new Fail(503, "The app has not been built yet. Run ./ocsr build.");
    const hashed = c.url.pathname.startsWith("/assets/");
    const headers: Record<string, string> = {
      "Cache-Control": hashed ? "public, max-age=31536000, immutable" : "no-cache",
      Vary: "Accept-Encoding",
    };
    // Brotli copies are made at build time; over a tunnel they are the difference between instant and not.
    if (/\bbr\b/.test(String(c.req.headers["accept-encoding"])) && existsSync(path + ".br"))
      return void c.res
        .writeHead(200, { ...headers, "Content-Type": typeOf(path), "Content-Encoding": "br" })
        .end(readFileSync(path + ".br"));
    sendFile(c, path, headers);
  };
}

await http.listen().catch((e) => {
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
    process.exit(0);
  });
process.on("unhandledRejection", (e) => console.error("Unhandled:", e));
