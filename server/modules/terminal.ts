// Shells in the workspace folder. They belong to the server, not to a window: a reload or a dropped tunnel finds them as
// they were, with what they printed. GET/POST /api/terminals/:workspace, and /ws/terminal/:workspace/:id for one of them.
import { existsSync, readFileSync, readlinkSync } from "node:fs";
import { userInfo } from "node:os";
import { basename, dirname, join, relative, resolve, sep } from "node:path";
import type { TerminalInfo } from "../../shared/types.ts";
import type { App } from "../app.ts";
import { Fail } from "../http.ts";
import { ranHere } from "../ran.ts";
import { Once } from "../once.ts";
import { venv, type Tools } from "../tools.ts";
import type { Workspaces } from "./workspaces.ts";
import { PATH } from "./run/guard.ts";
import { Show, Tape, Tty } from "./run/tty.ts";

const KEEP = { head: 0, headLines: 0, tail: 4 << 20, tailLines: 20_000 };
type Shell = {
  id: string;
  workspace: string;
  name: string;
  named: boolean;
  tty: Tty;
  began: number;
  once: Once;
  /** What runs in it now. */ busy: string;
  /** What is typed once it is ready to listen. */ held?: string;
  begins?: NodeJS.Timeout;
  looking?: NodeJS.Timeout;
};
const quote = (s: string) => (/^[\w./@+-]+$/.test(s) ? s : `'${s.replaceAll("'", `'\\''`)}'`);
/** The program that has the keyboard, or nothing while that is the shell. */
function busy({ tty }: Shell) {
  try {
    if (tty.front === tty.pid) return "";
    const name = readFileSync(`/proc/${tty.front}/comm`, "utf8").trim();
    return name.endsWith("MainThread") ? "node" : name; // what Node calls its first thread
  } catch {
    return "";
  }
}

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const shells = new Map<string, Shell>();
  let last = 0;
  const of = (workspace: string) => [...shells.values()].filter((s) => s.workspace === workspace);
  const one = (workspace: string, id: string) => {
    const s = shells.get(id);
    if (!s || s.workspace !== workspace) throw new Fail(404, "That terminal has ended.");
    return s;
  };
  const info = (s: Shell): TerminalInfo => ({ id: s.id, name: (!s.named && s.busy) || s.name, began: s.began });
  const tell = (workspace: string) => app.emit("terminals", { workspace, list: of(workspace).map(info) });

  /** What takes a shell into the workspace's own Python, which is the one that Run takes too. Typed where one sees it: the
   *  owner's own files may have put other folders first on the path by then. */
  function entering(cwd: string, shell: string, chosen?: string) {
    const python = chosen && existsSync(chosen) ? chosen : venv(cwd);
    const fish = shell === "fish";
    const first = (dir: string) => (fish ? `set -x PATH ${quote(dir)} $PATH` : `PATH=${quote(dir)}:$PATH`);
    const steps: string[] = [];
    if (python) {
      const script = join(dirname(python), fish ? "activate.fish" : "activate");
      const from = script.startsWith(cwd + sep) ? relative(cwd, script) : script;
      if (existsSync(script)) steps.push(`${fish ? "source" : "."} ${quote(from)}`);
      // One that conda made has nothing to read: its programs come first, and that is all there is to it.
      else if (python === chosen) steps.push(first(dirname(python)));
    }
    // Where the labs of a course are worked on, `lab` is the course's own program (modules/labs).
    const own = join(cwd, ".ocsr/bin");
    if (existsSync(own)) steps.push(first(own));
    return steps.length ? ` ${steps.join("; ")}\r` : undefined;
  }
  const write = (s: Shell, text: string) => {
    if (s.held === undefined) s.tty.write(text);
    else s.held += text;
  };
  const begin = (s: Shell) => {
    const text = s.held;
    s.held = undefined;
    if (text && s.tty.alive) s.tty.write(text);
  };

  function open(workspace: string, cols?: number, rows?: number): Shell {
    const cwd = spaces.dir(workspace);
    const user = userInfo();
    const shell = [process.env.SHELL, user.shell].find((s) => s && existsSync(s)) || "/bin/sh";
    const taken = new Set(of(workspace).map((s) => s.name));
    let name = basename(shell);
    for (let n = 2; taken.has(name); n++) name = `${basename(shell)} ${n}`;
    const env: Record<string, string> = {
      ...(process.env as Record<string, string>),
      PATH: [PATH, ...app.use<Tools>("tools").bins].join(":"),
      TERM: "xterm-256color",
      COLORTERM: "truecolor",
      TERM_PROGRAM: "ocsr",
      OCSR_WORKSPACE: workspace,
    };
    for (const k of ["OCSR_HOME", "OCSR_CACHE", "OCSR_PORT", "NODE_OPTIONS", "TMUX", "TMUX_PANE", "STY"]) delete env[k];
    const id = (++last).toString(36) + Math.random().toString(36).slice(2, 8);
    const s: Shell = {
      id,
      workspace,
      name,
      named: false,
      began: Date.now(),
      tty: undefined!,
      once: new Once(),
      busy: "",
      held: entering(cwd, basename(shell), spaces.get(workspace).python),
    };
    if (s.held) setTimeout(() => begin(s), 2000).unref(); // a shell that says nothing
    s.tty = new Tty({
      file: shell,
      args: ["-l"],
      cwd,
      env,
      cols,
      rows,
      show: { tape: new Tape(KEEP) },
      // Its name is what runs in it, as long as it has no other. A command prints its own line before it starts, and the
      // shell a prompt after it: a moment later is the time to look. What is over by then is not worth a name.
      onOutput: () => {
        if (s.held && !s.begins) s.begins = setTimeout(() => begin(s), 80).unref();
        s.looking ??= setTimeout(() => {
          s.looking = undefined;
          const now = busy(s);
          if (now === s.busy) return;
          s.busy = now;
          if (!s.named && shells.has(id)) tell(workspace);
        }, 400).unref();
      },
      onExit: () => {
        clearTimeout(s.looking);
        shells.delete(id);
        tell(workspace);
      },
    });
    shells.set(id, s);
    tell(workspace);
    return s;
  }
  // A shell answers SIGHUP by ending what it started. One that does not answer is killed.
  function end(s: Shell) {
    if (!s.tty.alive) return;
    const { pid } = s.tty;
    try {
      process.kill(-pid, "SIGHUP");
    } catch {}
    s.tty.kill("SIGHUP");
    setTimeout(() => {
      if (s.tty.alive) s.tty.kill("SIGKILL");
    }, 800).unref();
  }

  app.route(
    "GET",
    "/api/terminals/:workspace",
    (c) => (spaces.dir(c.params.workspace), of(c.params.workspace).map(info)),
  );
  app.route("POST", "/api/terminals/:workspace", async (c) => {
    const { cols, rows } = await c.json();
    if (of(c.params.workspace).length >= 24) throw new Fail(400, "There are 24 terminals open here. Close one first.");
    ranHere(spaces.dir(c.params.workspace));
    return info(open(c.params.workspace, cols, rows));
  });
  app.route("PATCH", "/api/terminals/:workspace/:id", async (c) => {
    const s = one(c.params.workspace, c.params.id);
    const { name, type } = await c.json();
    if (type) write(s, String(type));
    if (name === undefined) return info(s);
    s.name = String(name).trim().slice(0, 40) || s.name;
    s.named = true;
    tell(s.workspace);
    return info(s);
  });
  app.route("DELETE", "/api/terminals/:workspace/:id", (c) => {
    end(one(c.params.workspace, c.params.id));
    return { ok: true };
  });
  // Where the shell is now, inside the workspace, and what runs in it: for paths it prints, and before it is closed.
  app.route("GET", "/api/terminals/:workspace/:id", (c) => {
    const s = one(c.params.workspace, c.params.id);
    const root = spaces.dir(s.workspace);
    let cwd = "";
    try {
      const at = relative(root, readlinkSync(`/proc/${s.tty.pid}/cwd`));
      cwd = at.startsWith("..") ? "" : at;
    } catch {}
    return { ...info(s), cwd, busy: busy(s) };
  });
  // A path as a terminal prints it, relative to where the shell stands. Answers with the file inside the workspace, if it is one.
  app.route("GET", "/api/terminals/:workspace/:id/path", (c) => {
    const s = one(c.params.workspace, c.params.id);
    const root = spaces.dir(s.workspace);
    const p = c.query("p");
    let cwd = root;
    try {
      cwd = readlinkSync(`/proc/${s.tty.pid}/cwd`);
    } catch {}
    for (const base of [cwd, root]) {
      const full = resolve(base, p.replace(/^~(?=\/)/, userInfo().homedir));
      if (full.startsWith(root + "/") && existsSync(full)) return { path: relative(root, full) };
    }
    return { path: null };
  });

  app.socket("/ws/terminal/:workspace/:id", (ws, c) => {
    const s = shells.get(c.params.id);
    if (!s || s.workspace !== c.params.workspace) {
      ws.send('{"ended":true}');
      return ws.close();
    }
    const seat = s.tty.show.watch(ws);
    ws.on("message", (raw) => {
      let m: any;
      try {
        m = JSON.parse(String(raw));
      } catch {
        return;
      }
      // Said before the shell has the key: with it, the shell may leave its prompt.
      if (m.in !== undefined) s.once.take(ws, m, s.tty.prompt ? { prompt: true } : {}) && write(s, String(m.in));
      else if (m.drawn) seat.drawn(m.drawn);
      else if (m.size) s.tty.resize(m.size[0], m.size[1]);
    });
    ws.on("close", seat.leave);
  });
  app.onClose(() => {
    for (const s of shells.values()) end(s);
  });
}
