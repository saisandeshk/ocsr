// A machine and a laptop for the setup tests: two empty homes, a PATH with only basic tools, and a real sshd between them.
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import {
  chmodSync,
  cpSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { createServer } from "node:net";
import { homedir, userInfo } from "node:os";
import { dirname, join } from "node:path";
import { findBrowser, patience, root } from "./desk.ts";
import { scratch } from "./scratch.ts";
export { patience };

export const free = () =>
  new Promise<number>((done) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const p = (s.address() as any).port;
      s.close(() => done(p));
    });
  });
export const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
export async function until<T>(what: string, ask: () => T | Promise<T>, ms = 12_000): Promise<NonNullable<T>> {
  const end = Date.now() + ms * patience;
  const late = new Promise<undefined>((r) => setTimeout(r, ms * patience).unref());
  for (; ; await wait(100)) {
    const v = await Promise.race([ask(), late]);
    if (v) return v;
    if (Date.now() >= end) throw new Error(`Waited in vain: ${what}`);
  }
}
/** A tool from the PATH, or from OCSR_TOOLS, a folder with shellcheck/, pwsh/ and pssa/. */
export const box = process.env.OCSR_TOOLS || join(homedir(), ".cache/ocsr-work/setup");
const tool = (name: string) => (existsSync(join(box, name, name)) ? join(box, name, name) : at(name));
const at = (tool: string) => {
  try {
    return execFileSync("sh", ["-c", `command -v ${tool}`], {
      encoding: "utf8",
      env: { ...process.env, PATH: process.env.PATH + ":/usr/sbin" },
    }).trim();
  } catch {
    return "";
  }
};

export const shellcheck = tool("shellcheck");
export const pwsh = tool("pwsh");

/** Ends every process whose command line contains all of these. */
export function end(...words: string[]) {
  for (const p of readdirSync("/proc"))
    if (/^\d+$/.test(p) && Number(p) !== process.pid)
      try {
        const line = readFileSync(`/proc/${p}/cmdline`, "utf8").replaceAll("\0", " ");
        if (words.every((w) => line.includes(w))) process.kill(Number(p));
      } catch {}
}

export type Ran = { code: number | null; out: string; err: string; all: string };
export function run(env: Record<string, string>, cmd: string, args: string[], cwd = env.HOME) {
  return new Promise<Ran>((done) => {
    let out = "";
    let err = "";
    const p = spawn(cmd, args, { env, cwd, stdio: ["ignore", "pipe", "pipe"] });
    const late = setTimeout(() => {
      err += `\n(still running after ${20 * patience} s: ${cmd} ${args.join(" ")})`;
      p.kill("SIGKILL");
    }, 60_000 * patience);
    p.stdout.on("data", (d) => (out += d));
    p.stderr.on("data", (d) => (err += d));
    p.on("error", (e) => {
      clearTimeout(late);
      done({ code: -1, out, err: String(e), all: String(e) });
    });
    p.on("exit", (code) => {
      clearTimeout(late);
      setTimeout(() => done({ code, out, err, all: out + err }), 30);
    });
  });
}
/** A home and a PATH with nothing in it but what `tools` names. Its systemctl refuses, whatever else a test puts on the PATH
 *  behind it: the real one belongs to whoever runs the tests, and would restart their own desk. */
export function place(dir: string, tools: string) {
  const home = join(dir, "home");
  const bin = join(dir, "bin");
  mkdirSync(home, { recursive: true });
  mkdirSync(bin, { recursive: true });
  for (const t of `bash sh env cat cp mv rm ln ls mkdir mktemp chmod touch cut head tail tr sort paste wc tee stat du df date id uname hostname readlink realpath dirname basename sleep sha256sum base64 cmp curl grep sed awk find xargs flock setsid nohup ps tar gzip ${tools}`.split(
    " ",
  )) {
    const p = at(t);
    if (p && !existsSync(join(bin, t))) symlinkSync(p, join(bin, t));
  }
  for (const t of ["systemctl", "systemd-run", "loginctl"]) script(join(bin, t), "exit 1");
  return {
    home,
    bin,
    env: {
      HOME: home,
      PATH: bin,
      LANG: "C.UTF-8",
      USER: userInfo().username,
      TERM: "dumb",
      OCSR_FETCH: "later",
    } as Record<string, string>,
  };
}

/** This working tree as a clone somewhere else, with a server ("origin") it can update from. */
export function clone(dir: string) {
  const origin = join(dir, "origin");
  const here = join(dir, "clone");
  mkdirSync(origin, { recursive: true });
  for (const f of execFileSync("git", ["-C", root, "ls-files", "-co", "--exclude-standard"], {
    encoding: "utf8",
  }).split("\n"))
    if (f && existsSync(join(root, f))) {
      mkdirSync(dirname(join(origin, f)), { recursive: true });
      cpSync(join(root, f), join(origin, f));
    }
  const git = (where: string, ...a: string[]) =>
    execFileSync("git", ["-C", where, "-c", "user.name=t", "-c", "user.email=t@example.com", ...a], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    }).trim();
  git(origin, "init", "-q", "-b", "main");
  git(origin, "add", "-A");
  git(origin, "commit", "-qm", "First");
  execFileSync("git", ["clone", "-q", origin, here]);
  symlinkSync(join(root, "node_modules"), join(here, "node_modules"));
  cpSync(join(root, "client/dist"), join(here, "client/dist"), { recursive: true });
  return {
    origin,
    here,
    git,
    publish: (message: string, files: Record<string, string>) => {
      for (const [f, t] of Object.entries(files)) writeFileSync(join(origin, f), t);
      git(origin, "add", "-A");
      git(origin, "commit", "-qm", message);
    },
  };
}

export async function world() {
  const dir = scratch("ocsr-setup");
  const code = clone(dir);
  const port = await free();
  const sshPort = await free();
  const debug = await free();
  const children: ChildProcess[] = [];
  const m = place(join(dir, "machine"), "git node npm gcc make python3 ssh");
  const l = place(join(dir, "laptop"), "ssh-keygen pkill");
  mkdirSync(join(m.home, "ocsr"), { mode: 0o700 });
  writeFileSync(join(m.home, "ocsr/config.json"), `{ "port": ${port} }\n`);
  const machine = { ...m, port, ocsr: (...a: string[]) => run(m.env, join(code.here, "ocsr"), a) };

  const keygen = (f: string) => execFileSync("ssh-keygen", ["-q", "-t", "ed25519", "-N", "", "-f", f]);
  keygen(join(dir, "host"));
  keygen(join(dir, "old-key"));
  mkdirSync(join(m.home, ".ssh"), { mode: 0o700 });
  writeFileSync(join(m.home, ".ssh/authorized_keys"), readFileSync(join(dir, "old-key.pub"), "utf8").trim(), {
    mode: 0o600,
  }); // no newline at the end, as people leave it
  writeFileSync(
    join(dir, "sshd"),
    `Port ${sshPort}\nListenAddress 127.0.0.1\nHostKey ${dir}/host\nPidFile none\nAuthorizedKeysFile ${m.home}/.ssh/authorized_keys\nStrictModes no\nUsePAM no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nSetEnv ${Object.entries(
      m.env,
    )
      .map(([k, v]) => `"${k}=${v}"`)
      .join(" ")}\n`,
  );
  let sshd: ChildProcess | undefined;
  const net = {
    up: async () => {
      sshd = spawn(at("sshd"), ["-D", "-e", "-f", join(dir, "sshd")], { stdio: "ignore", detached: true });
      sshd.unref();
      children.push(sshd);
      await until("sshd", () =>
        run(m.env, "bash", ["-c", `exec 3<>/dev/tcp/127.0.0.1/${sshPort}`]).then((r) => r.code === 0),
      );
    },
    /** The network goes away: the server and every connection it holds. */
    down: async () => {
      sshd?.kill();
      end("ssh ", dir, " -N -L");
      await wait(100);
    },
  };
  // ssh reads ~/.ssh from the password file, not from $HOME, so the laptop's ssh is told where its own files are.
  writeFileSync(
    join(dir, "ssh_config"),
    `Host *\n  UserKnownHostsFile ${l.home}/known_hosts\n  StrictHostKeyChecking accept-new\n  IdentityFile ${dir}/old-key\n  LogLevel ERROR\n`,
  );
  script(join(l.bin, "ssh"), `exec ${at("ssh")} -F ${dir}/ssh_config "$@"`);
  // Without a desktop the browser would wait for a keyring that nobody unlocks, and load nothing.
  script(
    join(l.bin, "brave-browser"),
    `exec ${findBrowser()} --headless=new --no-sandbox --password-store=basic --remote-debugging-port=${debug} "$@"`,
  );
  const share = join(l.home, ".local/share/ocsr");
  const laptop = {
    ...l,
    share,
    debug,
    address: `${userInfo().username}@127.0.0.1:${sshPort}`,
    first: (...a: string[]) => run(l.env, "bash", [join(code.here, "laptop/browser.sh"), ...a]),
    ocsr: (...a: string[]) => run(l.env, join(l.home, ".local/bin/ocsr"), a),
    state: () => {
      try {
        return readFileSync(join(share, "state"), "utf8").trim();
      } catch {
        return "";
      }
    },
  };
  const close = async () => {
    await laptop.ocsr("stop").catch(() => {});
    end(`user-data-dir=${share}`);
    await machine.ocsr("down");
    await net.down().catch(() => {});
    children.forEach((c) => c.kill());
    await wait(300);
    rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  };
  return { dir, code, machine, laptop, net, close };
}
export function script(file: string, body: string) {
  writeFileSync(file, `#!/bin/bash\n${body}\n`);
  chmodSync(file, 0o755);
}
