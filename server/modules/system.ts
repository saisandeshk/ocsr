// This desk about itself: the machine, the version, the disk, the tools, backing up, updating, and what a laptop fetches.
// The work is done by ./ocsr, so that the page and the command line can never disagree.
import { execFile, spawn } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { cpus, homedir, hostname, totalmem, userInfo } from "node:os";
import { basename, join } from "node:path";
import type { Disk, System, Tool, Tools, Update, UpdateEnd } from "../../shared/system.ts";
import type { App } from "../app.ts";
import { cache, home, root, version } from "../config.ts";
import { Fail } from "../http.ts";
import { isAdmin } from "../libs.ts";

// A service starts with a short PATH. The folders after it are where people's own compilers usually are.
const path = [
  process.env.PATH || "/usr/bin:/bin",
  ...[".local/bin", ".cargo/bin", "go/bin"].map((d) => join(homedir(), d)),
  "/usr/local/go/bin",
  "/usr/local/bin",
].join(":");
const env = {
  ...process.env,
  PATH: path,
  OCSR_HOME: home,
  OCSR_CACHE: cache,
  GIT_TERMINAL_PROMPT: "0",
  GIT_SSH_COMMAND: "ssh -o BatchMode=yes",
  LC_ALL: "C.UTF-8",
};
/** What a command prints, or "" when it is missing, fails or takes too long. */
const say = (cmd: string, args: string[], timeout = 5000) =>
  new Promise<string>((done) =>
    execFile(cmd, args, { env, timeout, maxBuffer: 1 << 26 }, (e, out) => done(e ? "" : out.trim())),
  );
const launcher = (...args: string[]) => say("bash", [join(root, "ocsr"), ...args], 20_000);
const git = (...args: string[]) => say("git", ["-C", root, ...args], 30_000);
/** Asks once and keeps the answer for a while: several windows may look at the same time. */
function kept<T>(ms: number, ask: () => Promise<T>) {
  let at = 0;
  let value: Promise<T> | undefined;
  return (fresh = false) => {
    if (fresh || !value || Date.now() - at > ms) {
      at = Date.now();
      value = ask();
    }
    return value;
  };
}

/* ── Tools ───────────────────────────────────────────────────────────────── */

const manager = (["apt", "dnf", "pacman", "apk"] as const).find((m) =>
  path.split(":").some((d) => d && existsSync(join(d, m))),
);
const install = { apt: "sudo apt install", dnf: "sudo dnf install", pacman: "sudo pacman -S", apk: "sudo apk add" };
// The first command that answers counts. `get`: what it is called for apt, dnf, pacman and apk. `own`: when this machine has none,
// ocsr fetches it when it is first needed, under this name. Python is the exception: once ocsr made one, with numpy, that one runs.
const wanted: {
  name: string;
  sign: string;
  ask: [string, ...string[]][];
  get?: [string, string, string, string];
  own?: string;
}[] = [
  {
    name: "C",
    sign: "C",
    ask: [
      ["gcc", "--version"],
      ["clang", "--version"],
    ],
    get: ["gcc", "gcc", "gcc", "build-base"],
  },
  {
    name: "C++",
    sign: "C+",
    ask: [
      ["g++", "--version"],
      ["clang++", "--version"],
    ],
    get: ["g++", "gcc-c++", "gcc", "g++"],
  },
  { name: "Debugger", sign: "db", ask: [["gdb", "--version"]], get: ["gdb", "gdb", "gdb", "gdb"] },
  { name: "Make", sign: "mk", ask: [["make", "--version"]], get: ["make", "make", "make", "make"] },
  { name: "Python", sign: "Py", ask: [["python3", "--version"]], own: "python" },
  { name: "Rust", sign: "Rs", ask: [["rustc", "--version"]], own: "rust" },
  { name: "Go", sign: "Go", ask: [["go", "version"]], own: "go" },
  { name: "Zig", sign: "Zg", ask: [["zig", "version"]], own: "zig" },
  {
    name: "Java",
    sign: "Ja",
    ask: [["javac", "-version"]],
    get: ["default-jdk-headless", "java-latest-openjdk-devel", "jdk-openjdk", "openjdk21"],
  },
  {
    name: "C manual",
    sign: "mn",
    ask: [["man", "-w", "3", "malloc"]],
    get: ["manpages-dev", "man-pages", "man-pages", "man-pages"],
  },
];
export async function tools(): Promise<Tools> {
  const dir = join(cache, "tools");
  const list = (d: string) => {
    try {
      return readdirSync(d, { withFileTypes: true })
        .filter((e) => e.isDirectory())
        .map((e) => e.name);
    } catch {
      return [];
    }
  };
  const fetched = new Map(
    list(dir).flatMap((name) => {
      const v = list(join(dir, name))
        .filter((v) => /^\d/.test(v))
        .sort((a, b) => a.localeCompare(b, "en", { numeric: true }))
        .at(-1);
      return v ? [[name, v]] : [];
    }),
  );
  const find = async (w: (typeof wanted)[number]): Promise<Tool> => {
    const own = (w.own && fetched.get(w.own)) || "";
    if (own && w.own === "python") return { name: w.name, sign: w.sign, version: own, get: "" };
    for (const [cmd, ...args] of w.ask) {
      const out = await say(cmd, args);
      if (out)
        return {
          name: w.name,
          sign: w.sign,
          version:
            cmd === "man"
              ? "installed"
              : `${cmd} ${/\d+(\.\d+)+/.exec(out.split("\n")[0].replace(/\([^)]*\)/g, ""))?.[0] || ""}`.trim(),
          get: "",
        };
    }
    return {
      name: w.name,
      sign: w.sign,
      version: own,
      get: !w.get
        ? ""
        : manager
          ? // Who is no administrator gets the same for this account alone.
            `${manager === "apt" && !isAdmin() ? "ocsr get" : install[manager]} ${w.get[Object.keys(install).indexOf(manager)]}`
          : `Install ${w.get[0]} with this system's package manager`,
    };
  };
  return {
    tools: await Promise.all(wanted.map(find)),
    own: [...fetched]
      .filter(([name]) => !wanted.some((w) => w.own === name))
      .map(([name, version]) => ({ name, version })),
  };
}

/* ── The machine ─────────────────────────────────────────────────────────── */

const osName = () => {
  try {
    return /^PRETTY_NAME="?([^"\n]*)/m.exec(readFileSync("/etc/os-release", "utf8"))?.[1] || process.platform;
  } catch {
    return process.platform;
  }
};
const tilde = (path: string) =>
  path === homedir() || path.startsWith(homedir() + "/") ? "~" + path.slice(homedir().length) : path;
const outcomeFile = join(cache, "update.outcome");
const logFile = join(cache, "update.log");
function outcome(): UpdateEnd | null {
  try {
    const at = statSync(outcomeFile).mtimeMs;
    const [, state, text] = /^(updated|same|failed) (.*)/s.exec(readFileSync(outcomeFile, "utf8").trim())!;
    return { state: state as UpdateEnd["state"], text, at };
  } catch {
    return null;
  }
}
const size = async (...paths: string[]) => {
  const there = paths.filter((p) => existsSync(p));
  return there.length
    ? (await say("du", ["-skc", ...there], 60_000))
        .split("\n")
        .slice(-1)
        .reduce((_, l) => parseInt(l) * 1024 || 0, 0)
    : 0;
};

export default function (app: App) {
  const started = Date.now();
  const name = app.config.name || hostname().split(".")[0];
  const user = userInfo().username;
  const about = kept(5000, async () => {
    const [last, lines] = await Promise.all([git("log", "-1", "--format=%h %cI"), launcher("_lines")]);
    const [commit = "", date = ""] = last.split(" ");
    const all = lines.split("\n").map((l) => [l.slice(0, l.indexOf("=")), l.slice(l.indexOf("=") + 1)]);
    const of = (k: string) => all.filter((l) => l[0] === k).map((l) => l[1]);
    return {
      commit,
      date,
      lines: { windows: of("windows")[0], linux: of("linux")[0], tab: of("tab")[0] },
      laptops: of("laptop"),
    };
  });
  app.route("GET", "/api/system", async (): Promise<System> => {
    const end = outcome();
    const service = !!process.env.INVOCATION_ID;
    const late = !end || Date.now() - end.at > (end.state === "updated" ? 24 * 3_600_000 : 10 * 60_000);
    const changes =
      !late && end.state === "updated"
        ? (await git("log", "--no-merges", "--format=%s", end.text.replace(" ", "..")))
            .split("\n")
            .filter(Boolean)
            .slice(0, 40)
        : [];
    return {
      name,
      user,
      os: osName(),
      cores: cpus().length,
      memory: totalmem(),
      version,
      ...(await about()),
      started,
      port: app.config.port,
      home: tilde(home),
      cache: tilde(cache),
      runs: service ? "service" : "background",
      boot: service && existsSync(`/var/lib/systemd/linger/${user}`),
      updated: late ? null : { ...end, changes },
    };
  });
  const disk = kept(30_000, async (): Promise<Disk> => {
    const db = (f: string) => size(...[f, f + "-wal"].map((f) => join(home, f)));
    const [workspaces, library, history, progress, trash, rest, df] = await Promise.all([
      size(join(home, "workspaces")),
      size(join(home, "library")),
      db("history.db"),
      db("desk.db"),
      size(join(home, "trash")),
      size(cache),
      say("df", ["-Pk", home]),
    ]);
    return {
      work: { workspaces, library, history, progress, trash },
      cache: rest,
      free: (parseInt(df.split("\n")[1]?.split(/\s+/)[3]) || 0) * 1024,
    };
  });
  app.route("GET", "/api/system/disk", (c) => disk(!!c.query("again")));
  const found = kept(60_000, tools);
  app.route("GET", "/api/system/tools", (c) => found(!!c.query("again")));

  // The laptop asks for what it needs with the version it has, and gets nothing when that is still right.
  const packed = kept(60_000, () => launcher("_version"));
  app.route("GET", "/api/system/laptop", async (c) => {
    if (c.query("have") === (await packed())) return void c.res.writeHead(204).end();
    stream(c.res, ["_bundle"], { "Content-Type": "application/gzip", "Cache-Control": "no-store" });
  });
  app.route("GET", "/api/system/backup", (c) => {
    const day = new Date().toLocaleDateString("sv");
    stream(c.res, ["backup", "-"], {
      "Content-Type": "application/gzip",
      "Content-Disposition": `attachment; filename="ocsr-${name.replace(/[^\w.-]/g, "-")}-${day}.tar.gz"`,
    });
  });
  // Headers wait for the first bytes, so a failure at the start is an answer and not a broken file.
  function stream(res: import("node:http").ServerResponse, args: string[], headers: Record<string, string>) {
    const p = spawn("bash", [join(root, "ocsr"), ...args], { env, stdio: ["ignore", "pipe", "pipe"], detached: true });
    let why = "";
    p.stderr.on("data", (d) => (why += d));
    p.stdout.once("data", () => {
      if (!res.headersSent) res.writeHead(200, headers);
    });
    p.stdout.on("data", (d) => {
      if (!res.write(d)) {
        p.stdout.pause();
        res.once("drain", () => p.stdout.resume());
      }
    });
    res.on("close", () => {
      if (p.exitCode === null && p.pid)
        try {
          process.kill(-p.pid);
        } catch {}
    });
    p.on("close", (code) => {
      if (!code && res.headersSent) return void res.end();
      app.log(`ocsr ${args[0]} failed:`, why.trim());
      if (res.headersSent) res.destroy();
      else if (!res.destroyed)
        res.writeHead(500, { "Content-Type": "application/json" }).end(
          JSON.stringify({
            error: why.trim().split("\n")[0].trim() || "That did not work. The log has the details: ocsr logs",
          }),
        );
    });
  }

  /* ── Updating ─────────────────────────────────────────────────────────── */

  const look = kept(10 * 60_000, async (): Promise<Update> => {
    if (!(await git("rev-parse", "--abbrev-ref", "@{upstream}")))
      return {
        behind: 0,
        changes: [],
        why: (await git("rev-parse", "HEAD"))
          ? "This copy follows no branch on a server, so there is nothing to update from."
          : "This copy is not a git clone, so it cannot update itself.",
      };
    const ok = await new Promise<boolean>((done) =>
      execFile("git", ["-C", root, "fetch", "--quiet"], { env, timeout: 30_000 }, (e) => done(!e)),
    );
    const changes = (await git("log", "--no-merges", "--format=%s", "HEAD..@{upstream}")).split("\n").filter(Boolean);
    return {
      behind: changes.length,
      changes: changes.slice(0, 40),
      why: ok || changes.length ? "" : `${name} cannot reach the place updates come from. Is it online?`,
    };
  });
  app.route("GET", "/api/system/update", (c) => look(!!c.query("again")));

  let watching: NodeJS.Timeout | undefined;
  app.route("POST", "/api/system/update", async () => {
    if (watching) throw new Fail(409, "An update is already on its way.");
    const before = outcome()?.at || 0;
    let seen = "";
    let quiet = 0;
    await launcher("_update");
    const end = (e: UpdateEnd) => {
      clearInterval(watching);
      watching = undefined;
      look(true);
      app.emit("update", { end: e });
    };
    // It ends in one of three ways: this server is replaced by the new one, or it says it failed, or it dies without a word.
    watching = setInterval(() => {
      let log = "";
      try {
        log = readFileSync(logFile, "utf8");
      } catch {}
      if (log !== seen) {
        seen = log;
        quiet = 0;
        app.emit("update", { steps: steps(log) });
      } else quiet++;
      const e = outcome();
      if (e && e.at > before) end(e);
      else if (quiet > 900)
        end({
          state: "failed",
          text: "The update stopped without saying why. Try it on the machine: ocsr update",
          at: Date.now(),
        });
    }, 400);
    return { ok: true };
  });
  app.onClose(() => clearInterval(watching));
}
/** "  Packages   installed 12 s" → a line for the page. Everything else in the log is for the terminal. */
const steps = (log: string) =>
  log.split("\n").flatMap((l) => {
    const m = /^ {2}(Fetch|Node|Packages|App|Try|Desk) +(.*)$/.exec(l);
    return m ? [{ name: m[1], text: m[2] }] : [];
  });

// `./ocsr doctor` prints the same list.
if (import.meta.main) for (const t of (await tools()).tools) console.log([t.name, t.version, t.get].join("\x1f"));
