// Repositories behind addresses, as GitHub has them: git's own server, a program that is started for each request.
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { dirname, join } from "node:path";

export const git = (cwd: string, ...a: string[]) =>
  execFileSync("git", ["-c", "user.name=T", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", ...a], {
    cwd,
    stdio: "pipe",
  });
/** Everything under `root`: "o/r.git" is at `${url}/o/r.git`. */
export async function forge(root: string) {
  const server = createServer((q, r) => {
    const u = new URL(q.url!, "http://x");
    const p = spawn("git", ["http-backend"], {
      env: {
        ...process.env,
        GIT_PROJECT_ROOT: root,
        GIT_HTTP_EXPORT_ALL: "1",
        PATH_INFO: u.pathname,
        QUERY_STRING: u.search.slice(1),
        REQUEST_METHOD: q.method!,
        CONTENT_TYPE: q.headers["content-type"] ?? "",
        HTTP_CONTENT_ENCODING: String(q.headers["content-encoding"] ?? ""),
        GIT_PROTOCOL: String(q.headers["git-protocol"] ?? ""),
      },
    });
    q.pipe(p.stdin);
    let head = Buffer.alloc(0);
    let open = false;
    p.stdout.on("data", (b: Buffer) => {
      if (open) return void r.write(b);
      head = Buffer.concat([head, b]);
      const i = head.indexOf("\r\n\r\n");
      if (i < 0) return;
      open = true;
      const h = Object.fromEntries(
        head
          .subarray(0, i)
          .toString()
          .split("\r\n")
          .map((l) => l.split(": ")),
      );
      r.writeHead(Number(h.Status?.slice(0, 3)) || 200, h);
      r.write(head.subarray(i + 4));
    });
    p.stdout.on("end", () => r.end());
  }).listen(0, "127.0.0.1");
  await new Promise((go) => server.on("listening", go));
  return {
    url: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    /** Puts a folder there, as a repository with one commit, or as the one it is already. */
    host(from: string, name: string, first?: string) {
      if (first) {
        git(from, "init", "-q");
        git(from, "add", ".");
        git(from, "commit", "-qm", first);
      }
      const bare = join(root, name);
      mkdirSync(dirname(bare), { recursive: true });
      git(from, "clone", "-q", "--bare", from, bare);
      git(bare, "config", "uploadpack.allowFilter", "true");
      git(bare, "config", "uploadpack.allowAnySHA1InWant", "true");
      return bare;
    },
    close() {
      server.closeAllConnections();
      server.close();
    },
  };
}
