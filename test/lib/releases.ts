// A small web server in the place of GitHub's releases, for the scripts that install the app and for the app that keeps itself fresh.
import { createServer } from "node:http";
import { createReadStream, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

/** `dir`: what app/release.js has made. */
export async function releases(dir: string) {
  const asked: { path: string; range?: string }[] = [];
  const state = { dir, broken: 0, away: false };
  const server = createServer((q, r) => {
    asked.push({ path: q.url!, range: q.headers.range });
    if (state.away) return void r.writeHead(503).end();
    const [, at, name] = /^\/(latest\/download|download\/v[\d.]+|there)\/([\w.-]+)$/.exec(q.url!) ?? [];
    const file = name && join(state.dir, name);
    const size = file ? (statSync(file, { throwIfNoEntry: false })?.size ?? 0) : 0;
    if (!size) return void r.writeHead(404).end("Not Found");
    // GitHub sends on to where its files are.
    if (at !== "there") return void r.writeHead(302, { location: "/there/" + name }).end();
    const first = Number(/^bytes=(\d+)-$/.exec(q.headers.range ?? "")?.[1] ?? 0);
    r.writeHead(first ? 206 : 200, {
      "content-type": "application/octet-stream",
      "content-length": size - first,
      ...(first ? { "content-range": `bytes ${first}-${size - 1}/${size}` } : {}),
    });
    const end = state.broken && !name.endsWith(".json") ? first + state.broken - 1 : size - 1;
    createReadStream(file!, { start: first, end })
      .on("end", () => end < size - 1 && r.destroy())
      .pipe(r, { end: end === size - 1 });
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  return {
    url: `http://127.0.0.1:${(server.address() as { port: number }).port}`,
    asked,
    /** `broken`: the line drops after so many bytes of a large file. `away`: nothing is to be had. */
    state,
    latest: () => JSON.parse(readFileSync(join(state.dir, "latest.json"), "utf8")),
    close: () => (server.closeAllConnections(), server.close()),
  };
}
