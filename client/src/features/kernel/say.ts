// What a program asked of the kernel, in sentences. A sentence is made of pieces: words, names set like code, and bytes that went
// in or out. For most calls it is one thing said in three ways: it was done, it could not be done and why, it is still waiting.
import {
  about,
  sets,
  bare,
  bytes,
  cause,
  crashes,
  fd,
  field,
  items,
  locks,
  mild,
  polls,
  reads,
  result,
  sort,
  text,
  waits,
  writes,
  type Call,
  type Cause,
  type Fold,
  type Open,
} from "../../../../shared/kernel.ts";
import { amount, took } from "../run/words.ts";
import type { Story } from "./story.ts";

export type Part = string | { code: string } | { pid: number } | { data: string; more: boolean } | { err: string };
type Bit = Part | Part[] | number | undefined;

const say = (t: TemplateStringsArray, ...x: Bit[]): Part[] =>
  t.flatMap((s, i) => {
    const b = x[i];
    return [s, ...(b === undefined ? [] : Array.isArray(b) ? b : [typeof b === "number" ? String(b) : b])];
  });
const code = (s: string): Part => ({ code: s });
/** The same without marks: to be searched, and to be read out. */
export const plain = (p: Part[]) =>
  p
    .map((x) =>
      typeof x === "string"
        ? x
        : "code" in x
          ? x.code
          : "pid" in x
            ? x.pid
            : "err" in x
              ? ` (${x.err})`
              : x.data + (x.more ? " …" : ""),
    )
    .join("");
const many = (n: number, one: string, more = one + "s") => `${n.toLocaleString("en")} ${n === 1 ? one : more}`;
const size = (n: number) => (n < 10_000 ? many(n, "byte") : amount(n));
const first = (p: Part[]): Part[] =>
  typeof p[0] === "string" && p[0] ? [p[0][0].toUpperCase() + p[0].slice(1), ...p.slice(1)] : p;

/* ── Names ───────────────────────────────────────────────────────────────── */

/** A path as one would say it: from the folder of the program, or from home. */
export function short(path: string, w: Story) {
  const dir = w.run?.dir ?? "/";
  return path === dir
    ? "./"
    : path.startsWith(dir + "/")
      ? path.slice(dir.length + 1)
      : path.replace(/^\/(?:home\/[^/]+|root)(?=\/)/, "~");
}
/** What was typed into the desk's box is a file for the program. */
const BOX = /\/run\/[^/]+\.in$/;
const peer = (name: string) => /->(?:127\.0\.0\.1|\[::1\])?(.+?)(?:,.*)?\]$/.exec(name)?.[1];
/** What a descriptor stands for. `out`: it is written to. */
export function thing(name: string, w: Story, out?: boolean): Part[] {
  const kind = sort(name);
  if (kind === "terminal") return [out === undefined ? "the terminal" : out ? "the terminal" : "the keyboard"];
  if (kind === "file") return BOX.test(name) ? ["the input box"] : [code(short(name, w))];
  if (kind === "pipe") return [w.pipe(name)];
  if (kind === "socket") {
    const path = /"(.*)"/.exec(name)?.[1];
    if (/^UNIX/.test(name)) return path ? ["the socket ", code(path)] : ["a local socket"];
    const to = peer(name);
    const at = /\[(.+:\d+)\]$/.exec(name)?.[1].replace(/^(?:0\.0\.0\.0|\[::\]|127\.0\.0\.1)(?=:)/, "");
    return to ? ["the connection with ", code(to)] : at ? ["the socket at ", code(at)] : ["the socket"];
  }
  if (kind === "events")
    return [
      /eventpoll/.test(name)
        ? "the watch list"
        : /timerfd/.test(name)
          ? "the timer"
          : /signalfd/.test(name)
            ? "the signals"
            : /inotify/.test(name)
              ? "the changes to files"
              : "the counter",
    ];
  return name ? [code(name)] : ["something"];
}
/** The same with the end of a pipe that is meant. */
export const held = (o: Open, w: Story): Part[] =>
  o.name === ""
    ? ["not used yet"]
    : o.end && sort(o.name) === "pipe"
      ? [ends[o.end], ...thing(o.name, w)]
      : thing(o.name, w, o.end === "w");
const ends = { r: "the reading end of ", w: "the writing end of " };

function on(c: Call, w: Story, out?: boolean): Part[] {
  const f = about(c);
  if (!f) return [`descriptor ${c.args[0]}`];
  const to = thing(f.name, w, out);
  return out && f.n === 2 && sort(f.name) === "terminal" ? [...to, " (errors)"] : to;
}
/** A path as the program wrote it, unless it is a long one of the reader's own. */
function file(s: string | undefined, w: Story, folder?: string): Part {
  const p = text(s) ?? s ?? "";
  const base = fd(folder)?.name;
  if (p === ".") return code("./");
  return code(base && p[0] !== "/" ? short(p ? `${base}/${p}` : base, w) : p[0] === "/" ? short(p, w) : p);
}
export function who(pid: number, w: Story, id = Infinity): Part[] {
  const p = w.procs.get(pid);
  if (p?.of !== undefined) return [w.thread(pid)];
  const child = w.child(pid, id);
  if (child) return [`child ${child} `, { pid }];
  const name = w.name(pid, id);
  return p && name ? [code(name), " ", { pid }] : [`process ${pid}`];
}
const DATA = 72;
/** What went through, as text where it is text. */
function data(s: string | undefined, most = DATA): Part[] {
  if (!s || s[0] !== '"') return [];
  const { bytes: b, cut } = bytes(s);
  if (!b.length) return [];
  let t = new TextDecoder().decode(new Uint8Array(b));
  if (cut) t = t.replace(/\ufffd$/, "");
  const odd = [...t].filter((x) => /[\x00-\x08\x0e-\x1a\x1c-\x1f\x7f\ufffd]/.test(x)).length;
  if (odd > t.length / 4) {
    const n = Math.floor(most / 3);
    const hex = b.slice(0, n).map((x) => x.toString(16).padStart(2, "0"));
    return [": bytes ", { data: hex.join(" "), more: cut || b.length > n }];
  }
  const shown = t.replace(/[\x00-\x1f\x7f]/g, (x) => signs[x] ?? "\\x" + x.charCodeAt(0).toString(16).padStart(2, "0"));
  return [": ", { data: shown.slice(0, most), more: cut || shown.length > most }];
}
const signs: Record<string, string> = { "\n": "\\n", "\t": "\\t", "\r": "\\r", "\0": "\\0", "\x1b": "\\e" };
/** Several buffers in one call are one text. */
const buffers = (s: string | undefined) => {
  const all = items(s).map((v) => field(v, "iov_base") ?? "");
  return all.length ? '"' + all.map((x) => x.replace(/^"|"(?:\.\.\.)?$/g, "")).join("") + '"' : undefined;
};
const payload = (c: Call) =>
  /msg$/.test(c.name) ? buffers(field(c.args[1], "msg_iov")) : /v2?$/.test(c.name) ? buffers(c.args[1]) : c.args[1];

const PLACE = /htons\((\d+)\).*?"([^"]+)"/;
/** Where a socket address leads. */
function address(s: string | undefined): Part {
  const m = PLACE.exec(s ?? "");
  const path = text(field(s, "sun_path"));
  if (path) return code(path);
  if (!m) return "an address";
  return code(/^(?:127\.0\.0\.1|0\.0\.0\.0|::1?)$/.test(m[2]) ? ":" + m[1] : `${m[2]}:${m[1]}`);
}
/** A command as one types it. */
export function command(argv: string | undefined, w: Story, path?: string) {
  const all = items(argv).map((x) => text(x) ?? x);
  const own = path ? short(path, w) : all[0]?.startsWith("/") ? all[0].split("/").pop()! : (all[0] ?? "");
  return [own, ...all.slice(1).map((x) => short(x, w))]
    .map((x) => (/^[^\s"'$|&;<>()*?]+$/.test(x) ? x : `'${x}'`))
    .join(" ");
}

/* ── Why not ─────────────────────────────────────────────────────────────── */

const reasons: Record<string, string> = {
  E2BIG: "the arguments are too long",
  EACCES: "it is not allowed",
  EADDRINUSE: "another program has this address",
  EADDRNOTAVAIL: "this machine does not have that address",
  EAFNOSUPPORT: "this kind of address does not belong to the socket",
  EAGAIN: "not now",
  EBADF: "it is not open, or not for this",
  EBUSY: "it is in use",
  ECHILD: "there is no child left",
  ECONNABORTED: "the other side gave up",
  ECONNREFUSED: "nobody listens there",
  ECONNRESET: "the other side has cut the connection",
  EDEADLK: "it would wait for itself",
  EDESTADDRREQ: "it does not say to whom",
  EEXIST: "it is there already",
  EFAULT: "an address it gave is not its memory",
  EFBIG: "the file would be too large",
  EHOSTUNREACH: "no way leads there",
  EINTR: "a signal came in between",
  EINVAL: "the kernel does not take it like this",
  EIO: "the device failed",
  EISCONN: "it is connected already",
  EISDIR: "it is a folder",
  ELOOP: "its links lead in a circle",
  EMFILE: "the process has as many files open as it may",
  EMSGSIZE: "the message is too long",
  ENAMETOOLONG: "the name is too long",
  ENETUNREACH: "no way leads there",
  ENFILE: "the machine has as many files open as it can",
  ENODEV: "there is no such device",
  ENOENT: "it is not there",
  ENOEXEC: "it is not a program",
  ENOMEM: "there is not enough memory",
  ENOSPC: "the disk is full",
  ENOSYS: "this kernel does not know the call",
  ENOTCONN: "it is not connected",
  ENOTDIR: "a part of the path is not a folder",
  ENOTEMPTY: "it is not empty",
  ENOTSOCK: "it is not a socket",
  ENOTTY: "it is not a terminal",
  ENXIO: "nobody is at the other end",
  EOPNOTSUPP: "it cannot do that",
  EPERM: "only the owner or the administrator may",
  EPIPE: "nobody reads from it any more",
  EPROTONOSUPPORT: "there is no such protocol",
  EROFS: "nothing can be written there",
  ESPIPE: "it has no position to go to",
  ESRCH: "there is no such process",
  ETIMEDOUT: "the time was up",
  ETXTBSY: "that program is running",
  EXDEV: "it lies on another disk",
};
/** What to look at when it fails like this, for the one who wrote the line. */
const advice: Record<string, string> = {
  EACCES: "The rights of the file, or of a folder on the way to it, do not give this to you. `ls -l` shows them.",
  EADDRINUSE:
    "A server that has just ended keeps its address for a minute. `SO_REUSEADDR`, set before `bind`, takes it at once.",
  EBADF: "Often a descriptor that was closed too early, or closed twice, or one that never was opened.",
  ECONNREFUSED: "The machine is there, but no program has called `listen` at this address.",
  EFAULT: "Often a pointer that was never set, or a length that is larger than the buffer.",
  EINVAL: "One of the arguments is out of range, or two of them do not go together. The manual page says which.",
  EMFILE: "Something is opened again and again and never closed. The table below shows what is open.",
  ENOENT: "A path that does not begin with `/` is looked for in the folder where the program runs.",
  ENOEXEC: "A script needs a first line that names its program, like `#!/bin/sh`.",
  EPIPE:
    "Everybody who could read has closed the other end. The kernel also sends `SIGPIPE`, which ends a program that does not expect it.",
};

/* ── One call ────────────────────────────────────────────────────────────── */

/** "Opened" · "open" · what · and what came of it. */
type Act = [did: string, to: string, what: Part[], so?: Part[]];
type Tell = (c: Call, w: Story, a: string[]) => Act;
const list = (f: Tell, names: string): Record<string, Tell> => Object.fromEntries(names.split(" ").map((n) => [n, f]));
const flag = (s: string | undefined, f: string) => new RegExp(`\\b${f}\\b`).test(s ?? "");
const number = (c: Call): Part[] => (fd(c.back) ? [`: descriptor ${fd(c.back)!.n}`] : []);
const long = (c: Call) => (c.took ?? 0) >= 0.1;
/** "Waited 1.2 ms", when it did. */
const waited = (c: Call) => `Waited ${took(c.took!)}`;
const signal = (s: string) => code(/^SIG/.test(s) ? s : "SIG" + s);
const seconds = (s: string | undefined) =>
  Number(field(s, "tv_sec") ?? 0) * 1000 +
  Number(field(s, "tv_nsec") ?? 0) / 1e6 +
  Number(field(s, "tv_usec") ?? 0) / 1e3;

function opened(c: Call, w: Story, path: Part, flags: string): Act {
  const how = flag(flags, "O_RDWR") ? "reading and writing" : flag(flags, "O_WRONLY") ? "writing" : "reading";
  if (flag(flags, "O_DIRECTORY")) return ["Opened", "open", say`the folder ${path}`, number(c)];
  if (flag(flags, "O_TMPFILE")) return ["Made", "make", say`a file without a name in ${path}`, number(c)];
  const rest = flag(flags, "O_APPEND")
    ? " at its end"
    : flag(flags, "O_TRUNC") && how !== "reading"
      ? ", emptied first"
      : "";
  const is = fd(c.back)?.name;
  if (is && sort(is) === "terminal") return ["Opened", "open", say`the terminal for ${how}`, number(c)];
  return flag(flags, "O_EXCL")
    ? ["Created", "create", say`${path} for ${how}${rest}`, number(c)]
    : ["Opened", "open", say`${path} for ${how}${rest}`, number(c)];
}
function looked(c: Call, w: Story, what: Part[], st: string | undefined): Act {
  const mode = field(st, "st_mode") ?? "";
  const kind = /S_IFDIR/.test(mode)
    ? "a folder"
    : /S_IFLNK/.test(mode)
      ? "a link"
      : /S_IFCHR/.test(mode)
        ? "a device"
        : /S_IFIFO/.test(mode)
          ? "a pipe"
          : /S_IFSOCK/.test(mode)
            ? "a socket"
            : "";
  const n = Number(field(st, "st_size") ?? 0);
  return ["Looked at", "look at", what, mode ? [": ", kind || size(n)] : []];
}
const rights = (s: string | undefined) =>
  ["READ", "WRITE", "EXEC"]
    .map((r, i) => (s?.includes(r) ? ["read", "write", "run"][i] : ""))
    .filter(Boolean)
    .join(", ") || "nothing";
const events = (s: string) =>
  /IN|RDHUP/.test(s)
    ? "has something to read"
    : /OUT/.test(s)
      ? "takes something to write"
      : /HUP/.test(s)
        ? "has reached its end"
        : "has failed";
const options: Record<string, string> = {
  SO_REUSEADDR: "its address can be used again at once",
  SO_REUSEPORT: "several programs may listen at its address",
  SO_KEEPALIVE: "it notices when the other side is gone",
  TCP_NODELAY: "small pieces are sent at once",
  SO_ERROR: "whether something went wrong",
  SO_RCVTIMEO: "how long a read may wait",
  SO_SNDTIMEO: "how long a write may wait",
  SO_RCVBUF: "how much may wait to be read",
  SO_SNDBUF: "how much may wait to be sent",
};
const terminals: Record<string, [string, string, string]> = {
  TCGETS: ["Asked for", "ask for", "the settings of the terminal"],
  TCGETS2: ["Asked for", "ask for", "the settings of the terminal"],
  TCSETS: ["Changed", "change", "the settings of the terminal"],
  TCSETSW: ["Changed", "change", "the settings of the terminal"],
  TCSETSF: ["Changed", "change", "the settings of the terminal"],
  TCSETS2: ["Changed", "change", "the settings of the terminal"],
  TCSETSW2: ["Changed", "change", "the settings of the terminal"],
  TIOCGPGRP: ["Asked", "ask", "which group of processes has the terminal"],
  TIOCSCTTY: ["Took", "take", "the terminal as its own"],
  TIOCNOTTY: ["Let go of", "let go of", "the terminal"],
};

const acts: Record<string, Tell> = {
  ...list((c, w) => ["Read", "read", say`from ${on(c, w, false)}`], [...reads].join(" ")),
  ...list((c, w) => ["Wrote", "write", say`to ${on(c, w, true)}`], [...writes].join(" ")),
  open: (c, w, a) => opened(c, w, file(a[0], w), a[1]),
  creat: (c, w, a) => ["Created", "create", say`${file(a[0], w)} for writing`, number(c)],
  ...list((c, w, a) => opened(c, w, file(a[1], w, a[0]), a[2]), "openat openat2"),
  close: (c, w, a) => {
    const f = fd(a[0]);
    const o = f && w.table(c.pid, c.id).get(f.n);
    return f
      ? ["Closed", "close", say`${f.n}, ${o && sort(o.name) === "pipe" ? held(o, w) : thing(f.name, w)}`]
      : ["Closed", "close", [a[0] ?? ""]];
  },
  close_range: (_, __, a) => ["Closed", "close", [`every descriptor from ${a[0]} on`]],
  lseek: (c, w, a) => {
    const end = a[2] === "SEEK_END" && a[1] === "0";
    if (a[2] === "SEEK_CUR" && a[1] === "0")
      return [
        "Asked",
        "ask",
        say`where it is in ${on(c, w)}`,
        [`: at byte ${Number(result(c) ?? 0).toLocaleString("en")}`],
      ];
    return [
      "Went",
      "go",
      say`to ${a[1] === "0" && !end ? "the beginning" : end ? "the end" : `byte ${(result(c) ?? 0).toLocaleString("en")}`} of ${on(c, w)}`,
    ];
  },
  ...list((c, w, a) => looked(c, w, [file(a[0], w)], a[1]), "stat lstat"),
  fstat: (c, w, a) => looked(c, w, on(c, w), a[1]),
  newfstatat: (c, w, a) => looked(c, w, text(a[1]) ? [file(a[1], w, a[0])] : thing(fd(a[0])?.name ?? "", w), a[2]),
  statx: (c, w, a) =>
    looked(c, w, text(a[1]) ? [file(a[1], w, a[0])] : thing(fd(a[0])?.name ?? "", w), a[4]?.replaceAll("stx_", "st_")),
  access: (c, w, a) => allowed(file(a[0], w), a[1]),
  ...list((c, w, a) => allowed(file(a[1], w, a[0]), a[2]), "faccessat faccessat2"),
  chdir: (c, w, a) => ["Went", "go", say`to the folder ${file(a[0], w)}`],
  fchdir: (c, w) => ["Went", "go", say`to the folder ${on(c, w)}`],
  getcwd: (c, w, a) => [
    "Asked",
    "ask",
    ["which folder it is in"],
    say`: ${code(short(text(a[0]) ?? "", w).replace(/^\.\/$/, text(a[0]) ?? ""))}`,
  ],
  mkdir: (c, w, a) => ["Made", "make", say`the folder ${file(a[0], w)}`],
  mkdirat: (c, w, a) => ["Made", "make", say`the folder ${file(a[1], w, a[0])}`],
  rmdir: (c, w, a) => ["Removed", "remove", say`the folder ${file(a[0], w)}`],
  unlink: (c, w, a) => ["Removed", "remove", [file(a[0], w)]],
  unlinkat: (c, w, a) => [
    "Removed",
    "remove",
    say`${flag(a[2], "AT_REMOVEDIR") ? "the folder " : ""}${file(a[1], w, a[0])}`,
  ],
  rename: (c, w, a) => ["Renamed", "rename", say`${file(a[0], w)} to ${file(a[1], w)}`],
  ...list(
    (c, w, a) => ["Renamed", "rename", say`${file(a[1], w, a[0])} to ${file(a[3], w, a[2])}`],
    "renameat renameat2",
  ),
  link: (c, w, a) => ["Gave", "give", say`${file(a[0], w)} a second name, ${file(a[1], w)}`],
  linkat: (c, w, a) => ["Gave", "give", say`${file(a[1], w, a[0])} a second name, ${file(a[3], w, a[2])}`],
  symlink: (c, w, a) => ["Made", "make", say`the link ${file(a[1], w)}, which leads to ${file(a[0], w)}`],
  symlinkat: (c, w, a) => ["Made", "make", say`the link ${file(a[2], w, a[1])}, which leads to ${file(a[0], w)}`],
  readlink: (c, w, a) => ["Asked", "ask", say`where the link ${file(a[0], w)} leads`, say`: to ${file(a[1], w)}`],
  readlinkat: (c, w, a) => [
    "Asked",
    "ask",
    say`where the link ${file(a[1], w, a[0])} leads`,
    say`: to ${file(a[2], w)}`,
  ],
  chmod: (c, w, a) => ["Set", "set", say`the rights of ${file(a[0], w)} to ${code(a[1])}`],
  fchmod: (c, w, a) => ["Set", "set", say`the rights of ${on(c, w)} to ${code(a[1])}`],
  ...list(
    (c, w, a) => ["Set", "set", say`the rights of ${file(a[1], w, a[0])} to ${code(a[2])}`],
    "fchmodat fchmodat2",
  ),
  ...list(
    (c, w, a) => ["Gave", "give", say`${a[0][0] === '"' ? [file(a[0], w)] : on(c, w)} to another owner`],
    "chown lchown fchown",
  ),
  truncate: (c, w, a) => ["Cut", "cut", say`${file(a[0], w)} to ${size(Number(a[1]))}`],
  ftruncate: (c, w, a) => ["Cut", "cut", say`${on(c, w)} to ${size(Number(a[1]))}`],
  ...list((c, w) => ["Made sure", "make sure", say`that all of ${on(c, w)} is on the disk`], "fsync fdatasync"),
  flock: (c, w, a) =>
    flag(a[1], "LOCK_UN")
      ? ["Unlocked", "unlock", on(c, w)]
      : ["Locked", "lock", say`${on(c, w)}${flag(a[1], "LOCK_SH") ? " together with others who read" : ""}`],
  getdents64: (c, w, a) => {
    const n = Number(/(\d+) entries/.exec(a[1] ?? "")?.[1] ?? 0);
    return n || !c.back
      ? ["Read", "read", say`the names in ${on(c, w)}`, [`: ${n}`]]
      : ["Reached", "read", say`the end of the names in ${on(c, w)}`];
  },
  umask: (_, __, a) => ["Set", "set", say`which rights new files do not get: ${code(a[0])}`],
  ...list((c, w, a) => {
    const end = (i: number) => thing(fd(a[i])?.name ?? "", w);
    const [from, to] = c.name === "sendfile" ? [1, 0] : [0, c.name === "tee" ? 1 : 2];
    const n = c.sum ?? result(c) ?? 0;
    if (!n && !c.err && c.back) return ["Reached", "reach", say`the end of ${end(from)}`];
    return ["Copied", "copy", say`from ${end(from)} to ${end(to)} within the kernel`, [`: ${size(n)}`]];
  }, "sendfile copy_file_range splice tee"),
  ioctl: (c, w, a) => {
    if (a[1] === "TIOCGWINSZ")
      return ["Asked", "ask", ["how large the terminal is"], [`: ${field(a[2], "ws_col")} × ${field(a[2], "ws_row")}`]];
    if (a[1] === "TIOCSPGRP") return ["Gave", "give", say`the terminal to the group ${a[2]?.replace(/[[\]]/g, "")}`];
    if (a[1] === "FIONBIO")
      return [
        "Told",
        "tell",
        say`${on(c, w)} ${/\[0\]/.test(a[2]) ? "to wait when there is nothing" : "never to wait"}`,
      ];
    const t = terminals[a[1]];
    return t ? [t[0], t[1], [t[2]]] : ["Asked", "ask", say`${on(c, w)} for ${code(a[1] ?? "")}`];
  },
  fcntl: (c, w, a) => {
    const n = fd(a[0])?.n ?? a[0];
    if (a[1] === "F_SETFL")
      return [
        "Told",
        "tell",
        say`${on(c, w)} ${flag(a[2], "O_NONBLOCK") ? "never to wait" : "to wait when there is nothing"}`,
      ];
    if (a[1] === "F_GETFL")
      return [
        "Asked",
        "ask",
        say`how ${on(c, w)} was opened`,
        say`: ${code(/flags (.*)\)/.exec(c.back ?? "")?.[1] ?? "")}`,
      ];
    if (a[1] === "F_SETFD")
      return [
        "Told",
        "tell",
        say`${n} ${flag(a[2], "FD_CLOEXEC") ? "to close when another program begins" : "to stay open when another program begins"}`,
      ];
    if (/^F_DUPFD/.test(a[1] ?? ""))
      return ["Made", "make", say`another descriptor for what ${n} is`, say`: ${fd(c.back)?.n}, ${on(c, w)}`];
    if (/LK/.test(a[1] ?? "")) return ["Locked", "lock", say`a part of ${on(c, w)}`];
    return ["Asked", "ask", say`about ${n}`];
  },

  pipe: made,
  pipe2: made,
  dup: (c, w, a) => [
    "Made",
    "make",
    say`another descriptor for what ${fd(a[0])?.n} is`,
    say`: ${fd(c.back)?.n}, ${stands(c, w, fd(c.back)?.n)}`,
  ],
  ...list((c, w, a) => {
    const to = fd(a[1])?.n ?? Number.parseInt(a[1]);
    return ["Made", "make", say`${to} the same as ${fd(a[0])?.n ?? a[0]}`, say`: ${stands(c, w, to)}`];
  }, "dup2 dup3"),

  ...list((c, w) => {
    const n = result(c);
    const thread = /CLONE_THREAD/.test(c.args.join());
    return [
      "Started",
      "start",
      [
        n && n > 0
          ? thread
            ? w.thread(n)
            : `${w.child(n, 0) ? `child ${w.child(n, 0)}, ` : ""}process ${n}`
          : thread
            ? "a thread"
            : "a process",
      ],
    ];
  }, "fork vfork clone clone3"),
  ...list((c, w, a) => {
    const at = a.find((x) => x[0] === '"');
    const argv = a.find((x) => x[0] === "[");
    if (c.id === 1) return ["Began", "begin", say`as ${code(command(argv, w))}`];
    return ["Became", "become", [code(c.err ? short(text(at) ?? "", w) : command(argv, w, text(at) ?? ""))]];
  }, "execve execveat"),
  kill: (c, w, a) => sent(c, w, a[0], a[1]),
  tkill: (c, w, a) => sent(c, w, a[0], a[1]),
  tgkill: (c, w, a) => sent(c, w, a[1], a[2]),
  rt_sigaction: (_, __, a) => {
    if (a[1] === "NULL") return ["Asked", "ask", say`what happens at ${signal(a[0])}`];
    const h = field(a[1], "sa_handler") ?? "";
    return [
      "Set",
      "set",
      say`what happens at ${signal(a[0])}`,
      [h === "SIG_IGN" ? ": nothing" : h === "SIG_DFL" ? ": the usual" : ": a function of its own"],
    ];
  },
  rt_sigprocmask: (_, __, a) => {
    const all = (a[1] ?? "")
      .replace(/[~[\]]/g, "")
      .split(" ")
      .filter(Boolean);
    if (a[1] === "NULL" || (!all.length && a[0] !== "SIG_SETMASK"))
      return ["Asked", "ask", ["which signals it holds back"]];
    const which =
      a[1][0] === "~"
        ? ["all signals"]
        : all.length > 3
          ? [`${all.length} signals`]
          : all.flatMap((x, i) => [i ? ", " : "", signal(x)]);
    return a[0] === "SIG_UNBLOCK"
      ? ["Let", "let", say`${which} through again`]
      : all.length
        ? ["Held", "hold", say`${which} back`]
        : ["Let", "let", ["every signal through again"]];
  },
  rt_sigreturn: () => ["Went", "go", ["back to where the signal had come in between"]],
  setsid: () => ["Began", "begin", ["a session of its own, without a terminal"]],
  setpgid: (c, w, a) => [
    "Put",
    "put",
    say`${a[0] === "0" ? ["itself"] : who(Number(a[0]), w, c.id)} into ${a[1] === "0" ? "a group of its own" : `the group ${a[1]}`}`,
  ],
  ...asked({
    getpid: "its own number",
    gettid: "the number of the thread",
    getppid: "the number of its parent",
    getuid: "whose process it is",
    geteuid: "with whose rights it runs",
    getgid: "its group",
    getegid: "with the rights of which group it runs",
    getpgrp: "its group of processes",
    getpgid: "a group of processes",
    getsid: "its session",
    uname: "the name of the system",
    sysinfo: "the state of the machine",
    getrusage: "how much it has used",
    times: "how much time it has used",
    clock_gettime: "the time",
    gettimeofday: "the time",
    time: "the time",
    getrlimit: "a limit",
    getrandom: "random bytes",
    sched_getaffinity: "the processors it may use",
    capget: "its rights",
  }),
  prlimit64: (_, __, a) =>
    a[2] === "NULL" ? ["Asked", "ask", say`for the limit ${code(a[1])}`] : ["Set", "set", say`the limit ${code(a[1])}`],
  prctl: (_, __, a) => ["Set", "set", say`something about itself: ${code(a[0])}`],
  sched_yield: () => ["Let", "let", ["the others go first"]],
  setitimer: (_, __, a) => alarm(seconds(field(a[1], "it_value"))),
  alarm: (_, __, a) => alarm(Number(a[0]) * 1000),
  timerfd_settime: (_, __, a) => {
    const again = seconds(field(a[2], "it_interval"));
    const ms = seconds(field(a[2], "it_value"));
    return ms
      ? ["Set", "set", [`the timer to ${took(ms)}${again ? `, then every ${took(again)}` : ""}`]]
      : ["Stopped", "stop", ["the timer"]];
  },
  timerfd_create: (c) => ["Made", "make", ["a timer"], number(c)],
  ...list((c) => ["Made", "make", ["a counter for events"], number(c)], "eventfd eventfd2"),
  ...list((c) => ["Made", "make", ["a descriptor that signals are read from"], number(c)], "signalfd signalfd4"),
  ...list(
    (c) => ["Made", "make", ["a descriptor that tells of changes to files"], number(c)],
    "inotify_init inotify_init1",
  ),
  inotify_add_watch: (c, w, a) => ["Asked", "ask", say`to hear of changes to ${file(a[1], w)}`],
  memfd_create: (c) => ["Made", "make", ["a file that is only in memory"], number(c)],

  brk: (c, w, a) => {
    if (a[0] === "NULL") return ["Asked", "ask", ["where its heap ends"]];
    const by = w.growth(c);
    return by
      ? ["Made", "make", [`the heap ${amount(Math.abs(by))} ${by > 0 ? "larger" : "smaller"}`]]
      : ["Moved", "move", ["the end of the heap"]];
  },
  mmap: (c, w, a) => {
    const f = fd(a[4]);
    const n = amount(Number(a[1]));
    if (f)
      return [
        "Mapped",
        "map",
        say`${thing(f.name, w)} into memory, to ${rights(a[2])}${flag(a[3], "MAP_SHARED") && flag(a[2], "PROT_WRITE") ? " the file itself" : ""}`,
        [`: ${n}`],
      ];
    return [
      "Got",
      "get",
      [
        n,
        " of memory",
        flag(a[3], "MAP_STACK") ? " for the stack of a thread" : flag(a[3], "MAP_SHARED") ? " that children share" : "",
      ],
    ];
  },
  munmap: (_, __, a) => ["Gave", "give", [`${amount(Number(a[1]))} of memory back`]],
  mprotect: (_, __, a) => ["Set", "set", say`what may be done with ${amount(Number(a[1]))} of memory: ${rights(a[2])}`],
  mremap: (_, __, a) => ["Changed", "change", [`${amount(Number(a[1]))} of memory to ${amount(Number(a[2]))}`]],
  madvise: (_, __, a) => [
    "Told",
    "tell",
    say`the kernel what it does with ${amount(Number(a[1]))} of memory: ${code(a[2])}`,
  ],
  msync: (_, __, a) => ["Made sure", "make sure", [`that ${amount(Number(a[1]))} of memory are in the file`]],

  socket: (c, _, a) => {
    const kind = /UNIX|LOCAL/.test(a[0])
      ? "a local socket"
      : /DGRAM/.test(a[1])
        ? "a UDP socket"
        : /STREAM/.test(a[1])
          ? "a TCP socket"
          : "a socket";
    return ["Made", "make", [kind + (/INET6/.test(a[0]) ? " for IPv6" : "")], number(c)];
  },
  socketpair: (c, _, a) => [
    "Made",
    "make",
    ["two sockets that are connected with each other"],
    [
      `: ${items(a[3])
        .map((x) => fd(x)?.n)
        .join(" and ")}`,
    ],
  ],
  bind: (c, w, a) => [
    "Gave",
    "give",
    say`the socket ${/htons\(0\)/.test(a[1]) ? "any free port" : say`the address ${address(a[1])}`}`,
  ],
  listen: (c, w, a) => ["Began", "begin", say`to listen at ${where(c)}, where ${a[1]} may wait`],
  ...list((c, w) => {
    const name = fd(c.back)?.name ?? "";
    return [
      "Accepted",
      "accept",
      say`a connection${c.back && peer(name) ? [" from ", code(peer(name)!)] : ""}`,
      number(c),
    ];
  }, "accept accept4"),
  connect: (c, w, a) => ["Connected", "connect", say`to ${address(a[1])}`],
  shutdown: (c, w, a) => [
    "Said",
    "say",
    say`to ${on(c, w)} that ${a[1] === "SHUT_RD" ? "it reads no more" : a[1] === "SHUT_WR" ? "nothing more is coming" : "it is done with it"}`,
  ],
  setsockopt: (c, _, a) => [
    "Set",
    "set",
    say`${code(a[2])}${options[a[2]] ? ` for the socket: ${options[a[2]]}` : " for the socket"}`,
  ],
  getsockopt: (c, _, a) => [
    "Asked",
    "ask",
    options[a[2]] ? [`the socket ${options[a[2]]}`] : say`the socket for ${code(a[2])}`,
  ],
  getsockname: (c, w, a) => ["Asked", "ask", ["for the address of the socket"], say`: ${address(a[1])}`],
  getpeername: (c, w, a) => ["Asked", "ask", ["who is at the other end"], say`: ${address(a[1])}`],
  ...list((c) => ["Made", "make", ["a watch list for many descriptors"], number(c)], "epoll_create epoll_create1"),
  epoll_ctl: (c, w, a) => {
    const what = thing(fd(a[2])?.name ?? "", w);
    const e = field(a[3], "events") ?? "";
    if (a[1] === "EPOLL_CTL_DEL") return ["Took", "take", say`${what} off the watch list`];
    const why = `${/EPOLLIN/.test(e) ? "something to read" : ""}${/IN.*OUT|OUT.*IN/.test(e) ? " and " : ""}${/OUT/.test(e) ? "room to write" : ""}`;
    return [
      a[1] === "EPOLL_CTL_MOD" ? "Changed" : "Put",
      a[1] === "EPOLL_CTL_MOD" ? "change" : "put",
      say`${what} ${a[1] === "EPOLL_CTL_MOD" ? "" : "on "}the watch list${why ? `, for ${why}` : ""}${/ET/.test(e) ? ", told once" : ""}`,
    ];
  },
};
function asked(what: Record<string, string>): Record<string, Tell> {
  return Object.fromEntries(
    Object.entries(what).map(([name, s]): [string, Tell] => [
      name,
      (c) => ["Asked", "ask", ["for " + s], /^get.*(?:id|pgrp)$/.test(name) ? [`: ${result(c)}`] : []],
    ]),
  );
}
function allowed(path: Part, how: string | undefined): Act {
  const to = ["R_OK", "W_OK", "X_OK"].flatMap((f, i) => (flag(how, f) ? [["read", "write to", "run"][i]] : []));
  return to.length
    ? ["Asked", "ask", say`whether it may ${to.join(" and ")} ${path}`, [": yes"]]
    : ["Asked", "ask", say`whether there is a ${path}`, [": yes"]];
}
function made(c: Call, w: Story, a: string[]): Act {
  const [r, o] = items(a[0]).map((x) => fd(x));
  return [
    "Made",
    "make",
    [w.pipe(r?.name ?? "").replace(/^the pipe$/, "a pipe")],
    r && o ? [`: reads from ${r.n}, writes to ${o.n}`] : [],
  ];
}
/** What a descriptor is from this call on. */
function stands(c: Call, w: Story, n: number | undefined): Part[] {
  const o = c.fds?.find(([f]) => f === n)?.[1];
  return o ? held(o, w) : thing(fd(c.back)?.name ?? "", w, true);
}
function sent(c: Call, w: Story, to: string, what: string): Act {
  const pid = Number(to);
  const own = w.main(c.pid) === pid;
  const whom = own
    ? ["itself"]
    : pid > 0
      ? who(pid, w, c.id)
      : pid === 0 || pid === -w.main(c.pid)
        ? ["its whole group"]
        : [`the group ${-pid}`];
  return what === "0"
    ? ["Asked", "ask", say`whether ${whom} is there`, [": yes"]]
    : ["Sent", "send", say`${signal(what)} to ${whom}`];
}
const alarm = (ms: number): Act =>
  ms ? ["Asked", "ask", say`for ${signal("ALRM")} in ${took(ms)}`] : ["Called", "call", ["the alarm off"]];
const where = (c: Call): Part => {
  const at = /\[(?:.*?)(:\d+)\]/.exec(c.args[0])?.[1];
  return at
    ? code(at)
    : text(/"[^"]*"/.exec(c.args[0])?.[0])
      ? code(text(/"[^"]*"/.exec(c.args[0])![0])!)
      : "the socket";
};

/** What is waited for: "Waits ‹for the keyboard›". */
function patience(c: Call, w: Story): Part[] {
  const { name, args: a } = c;
  if (waits.has(name)) {
    const pid = Number(name === "waitid" ? a[1]?.split("<")[0] : a[0]?.split("<")[0]);
    return pid > 0 ? say`for ${who(pid, w, c.id)} to end` : ["for a child to end"];
  }
  if (c.whom) return [`for ${w.thread(c.whom)} to end`];
  if (locks.has(name)) return ["for another thread"];
  if (/^accept/.test(name)) return say`for somebody to connect to ${where(c)}`;
  if (name === "connect") return say`for the connection to ${address(a[1])}`;
  if (polls.has(name)) {
    const all = sets(c).flat();
    if (all.length === 1) return say`for ${thing(fd(all[0])?.name ?? "", w, false)}`;
    return [
      cause(c) === "keyboard"
        ? "for the keyboard"
        : all.length
          ? `for one of ${all.length} descriptors`
          : "for something to happen",
    ];
  }
  if (reads.has(name)) {
    const s = sort(about(c)?.name ?? "");
    return s === "terminal"
      ? ["for the keyboard"]
      : s === "events"
        ? say`for ${on(c, w)}`
        : say`for something to read from ${on(c, w)}`;
  }
  if (writes.has(name)) return say`for room in ${on(c, w)}`;
  if (cause(c) === "signal") return ["for a signal"];
  if (cause(c) === "clock") return ["for its time to be up"];
  const act = acts[name]?.(c, w, a);
  return act ? say`to ${act[1]} ${act[2]}` : say`in ${code(name)}`;
}

/** Those that cannot be said as one thing done. */
function special(c: Call, w: Story): Part[] | undefined {
  const { name, args: a } = c;
  if (name === "signal") return arrived(c, w);
  if (name === "end") return ended(c, w);
  const n = result(c) ?? 0;
  if (c.took === undefined) return say`Waits ${patience(c, w)}`;
  if (c.back?.[0] === "?" && !c.err) return say`${waited(c)} ${patience(c, w)}, and was ended there`;
  if (/^(?:EINTR|ERESTART)/.test(c.err ?? ""))
    return cause(c) === "signal"
      ? [`${waited(c)} until a signal came`]
      : say`${waited(c)} ${patience(c, w)}, until a signal came`;
  if (reads.has(name) || writes.has(name)) {
    const out = writes.has(name);
    const at = on(c, w, out);
    const s = sort(about(c)?.name ?? "");
    if (c.err === "EAGAIN") return out ? say`No room in ${at} just now` : say`Nothing to read from ${at} just now`;
    if (c.err) return;
    if (!n && !out && a[2] !== "0" && !c.sum)
      return s === "pipe"
        ? say`Learned that nobody writes to ${at} any more: this is its end`
        : s === "socket"
          ? say`Learned that ${at} has no more to say: this is its end`
          : s === "terminal"
            ? ["Learned that nothing more is typed: Ctrl+D"]
            : say`Reached the end of ${at}`;
    const all = c.times && c.sum !== undefined ? c.sum : n;
    const each = c.times && c.sum === n * c.times ? `, ${size(n)} each` : "";
    const where = /^p(?:read|write)/.test(name) ? `, from byte ${a[3]} on` : "";
    const got = c.times ? [` in ${many(c.times, "call")}${each}`] : data(payload(c));
    if (s === "events") return out ? say`Told ${at} that something happened` : say`Heard from ${at}`;
    return out ? say`Wrote ${size(all)} to ${at}${where}${got}` : say`Read ${size(all)} from ${at}${where}${got}`;
  }
  if (waits.has(name)) {
    if (c.err === "ECHILD") return ["No child is left to wait for"];
    if (c.err) return;
    const st = name === "waitid" ? a[2] : a[1];
    const pid = name === "waitid" ? Number(field(a[2], "si_pid")) : n;
    if (!pid) return ["Asked whether a child has ended: not yet"];
    const x = /WEXITSTATUS\(s\) == (\d+)|si_status=(\d+)/.exec(st ?? "");
    const sig = /WTERMSIG\(s\) == (\w+)|WSTOPSIG\(s\) == (\w+)/.exec(st ?? "");
    const how = sig
      ? sig[1]
        ? say`${signal(sig[1])} ended it`
        : say`${signal(sig[2])} stopped it`
      : x
        ? [`it ended with ${x[1] ?? x[2]}`]
        : w.procs.get(pid)?.code !== undefined
          ? [`it ended with ${w.procs.get(pid)!.code}`] // the program did not ask, but it is known
          : ["it ended"];
    return long(c)
      ? say`${waited(c)} for ${who(pid, w)}: ${how}`
      : say`Collected ${who(pid, w)}, which was over: ${how}`;
  }
  if (locks.has(name)) {
    if (/_WAKE|UNLOCK/.test(a[1] ?? ""))
      return [n ? `Woke ${many(n, "thread")} that waited` : "Said that it is done; nobody was waiting"];
    if (c.err === "EAGAIN") return ["Did not have to wait for another thread: it was done already"];
    if (c.err === "ETIMEDOUT") return [`${waited(c)} for another thread: the time was up`];
    if (c.err || !/_WAIT/.test(a[1] ?? "")) return;
    return c.whom
      ? [long(c) ? `${waited(c)} for ${w.thread(c.whom)} to end` : `Saw that ${w.thread(c.whom)} has ended`]
      : [`${waited(c)} for another thread`];
  }
  if (cause(c) === "clock" && !reads.has(name) && !c.err) return [`Slept ${took(c.took / (c.times ?? 1))}`];
  if (polls.has(name)) {
    if (c.err) return;
    if (!n)
      return long(c)
        ? say`${waited(c)} ${patience(c, w)}: nothing came`
        : ["Asked whether something has happened: not yet"];
    return ready(c, w);
  }
  if (/^accept/.test(name) && c.err === "EAGAIN") return ["Nobody else wants to connect just now"];
  if (name === "connect" && c.err === "EINPROGRESS")
    return say`Began to connect to ${address(a[1])}, without waiting for it`;
  if (c.err === "ENOTTY") return say`Asked whether ${on(c, w)} is a terminal: it is not`;
  if (cause(c) === "signal" && !c.err) return say`${waited(c)} ${patience(c, w)}`;
}
/** Which of those it asked about have something. */
function ready(c: Call, w: Story): Part[] {
  const n = result(c) ?? 0;
  const [f, e] = c.ready?.[0] ?? [];
  const what =
    n === 1 && f
      ? say`${thing(fd(f)?.name ?? "", w, false)} ${asks(f, e ?? "")}`
      : [n === 1 ? "one descriptor is ready" : `${n} descriptors are ready`];
  return long(c) ? say`${waited(c)} until ${what}` : say`Saw that ${what}`;
}
const asks = (f: string, e: string) =>
  sort(fd(f)?.name ?? "") === "socket" && !fd(f)!.name.includes("->") ? "has somebody who wants to connect" : events(e);

const arrivals: Record<string, string> = {
  SIGABRT: "the program gives up",
  SIGALRM: "the time it had set is up",
  SIGBUS: "it touched memory that has nothing behind it",
  SIGCHLD: "a child has changed",
  SIGCONT: "it goes on",
  SIGFPE: "it divided by zero",
  SIGHUP: "its terminal is gone",
  SIGILL: "it came to something that is no instruction",
  SIGINT: "somebody pressed Ctrl+C",
  SIGPIPE: "it wrote where nobody reads",
  SIGQUIT: "somebody pressed Ctrl+\\",
  SIGTERM: "it is asked to end",
  SIGTRAP: "it came to a stop that was set",
  SIGTSTP: "somebody pressed Ctrl+Z",
  SIGTTIN: "it read from the terminal while another program had it",
  SIGTTOU: "it wrote to the terminal while another program had it",
  SIGWINCH: "the terminal has another size",
};
function arrived(c: Call, w: Story): Part[] {
  const [what, info] = c.args;
  const by = Number(field(info, "si_pid"));
  const at = field(info, "si_addr");
  if (what === "SIGSEGV" && /^(?:NULL|0x[\da-f]{1,3})$/.test(at ?? ""))
    return say`${signal(what)} arrived: it followed a null pointer, to the address ${code(at === "NULL" ? "0" : at!)}`;
  if (what === "SIGSEGV")
    return say`${signal(what)} arrived: it touched the address ${code(at ?? "?")}, ${/ACCERR/.test(info) ? "where it may not do that" : "which is not its memory"}`;
  if (what === "SIGCHLD" && by) return say`${signal(what)} arrived: ${who(by, w)} has ended`;
  if (!/^SIG/.test(what)) return say`${signal(what)} stopped it`;
  const own = arrivals[what];
  const from = by && w.procs.has(by) ? (w.main(c.pid) === by ? ["itself"] : who(by, w)) : undefined;
  if (from && !/PIPE/.test(what))
    return say`${signal(what)} arrived, from ${from}${own && !/pressed/.test(own) && from[0] !== "itself" ? `: ${own}` : ""}`;
  return own && !(/pressed/.test(own) && /SI_USER/.test(info))
    ? say`${signal(what)} arrived: ${own}`
    : say`${signal(what)} arrived`;
}
function ended(c: Call, w: Story): Part[] {
  const [n, sig, core] = c.args;
  const p = w.procs.get(c.pid);
  if (p?.of !== undefined) return [sig ? `The thread was ended by ${sig}` : "The thread ended"];
  const left = w.left(c);
  const open: Part[] = left.length
    ? say`. Still open: ${left.slice(0, 3).flatMap(([n, o], i) => [i ? ", " : "", `${n} (`, ...held(o, w), ")"])}${left.length > 3 ? ` and ${left.length - 3} more` : ""}`
    : [];
  return sig
    ? say`Ended by ${signal(sig)}${core ? ", and its memory was kept" : ""}${open}`
    : say`Ended with ${n}${open}`;
}

/** What a call was, what came of it, or why it failed. */
export function tell(c: Call, w: Story): Part[] {
  const s = special(c, w) ?? done(c, w);
  const times =
    c.times && c.sum === undefined && !(cause(c) === "clock")
      ? `, ${c.times.toLocaleString("en")} times`
      : c.times && cause(c) === "clock"
        ? `, ${c.times.toLocaleString("en")} times`
        : "";
  return [...s, times, ...(c.err && !/^ERESTART/.test(c.err) ? [{ err: c.err }] : [])].filter((x) => x !== "");
}
function done(c: Call, w: Story): Part[] {
  const [did, to, what, so] = acts[c.name]?.(c, w, c.args) ?? [
    "Called",
    "call",
    [code(c.name)],
    result(c) ? [`: ${result(c)}`] : [],
  ];
  if (!c.err) return say`${did} ${what}${so}`;
  if (c.err === "ENOENT") {
    const path = c.args.find((a) => a[0] === '"');
    const no = missing(c, w, path);
    if (no) return no;
  }
  if (did === "Asked" && so?.[0] === ": yes")
    return say`Asked ${what}: ${c.err === "EACCES" ? "no" : (reasons[c.err] ?? "no")}`;
  return say`Could not ${to} ${what}: ${reasons[c.err] ?? /\((.*)\)/.exec(c.back ?? "")?.[1].toLowerCase()}`;
}
function missing(c: Call, w: Story, path: string | undefined): Part[] | undefined {
  if (c.name === "connect") return say`There is no socket ${address(c.args[1])}`;
  if (!path) return;
  const at = /at2?$/.test(c.name) ? file(path, w, c.args[0]) : file(path, w);
  if (c.tries) {
    // A long path is cut off, and then the name is missing.
    const name = (path.endsWith("...") ? text(items(c.args[1])[0]) : text(path))?.split("/").pop() ?? "";
    return say`There is no program ${code(name)} in the ${c.tries} folders of PATH`;
  }
  if (/^exec/.test(c.name)) return say`There is no program ${at}`;
  const up = (text(path) ?? "").replace(/\/[^/]*$/, "");
  if (/O_CREAT/.test(c.args.join()) || /^(?:creat|mkdir)/.test(c.name))
    return up && up !== text(path)
      ? say`There is no folder ${file(JSON.stringify(up), w)} to put ${code((text(path) ?? "").split("/").pop()!)} into`
      : undefined;
  if (/^(?:rename|link|symlink)/.test(c.name)) return;
  return say`There is no ${at}`;
}
/** Whether it went wrong in a way the reader should look at. */
export const failed = (c: Call) =>
  (!!c.err && !mild.has(c.err)) ||
  (c.name === "end" && crashes.has(c.args[1])) ||
  (c.name === "signal" && crashes.has(c.args[0]));
/** What helps with it, with `code` in it. */
export function hint(c: Call, w: Story): string | undefined {
  const f = about(c);
  // The classic of everybody who writes a shell: a reader waits for the end, and somebody still holds the other end.
  if (reads.has(c.name) && f && sort(f.name) === "pipe" && (c.took === undefined || c.back?.[0] === "?")) {
    const all = w.writers(f.name, w.calls.at(-1)?.id ?? c.id);
    if (all.length)
      return `The end comes only when nobody can write any more. The writing end is still open: ${all
        .slice(0, 4)
        .map((x) => `${x.fd} in ${plain(who(x.pid, w))}`)
        .join(", ")}.`;
  }
  if (c.err === "ENOENT" && text(c.args.find((a) => a[0] === '"'))?.[0] === "/") return;
  return failed(c) && c.err ? advice[c.err] : undefined;
}

/* ── The rest ────────────────────────────────────────────────────────────── */

const runtimes: Record<string, string> = {
  python: "Python",
  node: "Node",
  javascript: "Node",
  typescript: "Node",
  bash: "The shell",
  sh: "The shell",
  dash: "The shell",
  java: "Java",
  make: "Make",
};
export function folded(f: Fold, w: Story): Part[] {
  const n = many(f.calls, "call");
  const own = w.procs.get(f.pid)?.parent === undefined;
  const name = own ? (w.run?.lang ?? "") : w.name(f.pid, f.first).replace(/[\d.]+$/, "");
  if (f.what === "end") return say`After ${code("main")} the C library cleaned up, ${n}`;
  if (f.what === "start") return say`${runtimes[name] ?? [code(name)]} got itself ready, ${n}`;
  return f.libs.length
    ? [`The loader opened ${many(f.libs.length, "library", "libraries")}, ${n}`]
    : [`The loader got it ready, ${n}`];
}
export const skipped = (calls: number): Part[] => [
  `${calls.toLocaleString("en")} calls in between are not kept: only the oldest and the newest are`,
];

const waitings: Record<Cause, string> = {
  keyboard: "waiting for the keyboard",
  child: "waiting for another process to end",
  clock: "asleep",
  lock: "waiting for another thread",
  network: "waiting for the network",
  pipe: "waiting for a pipe",
  signal: "waiting for a signal",
  thread: "waiting for a thread to end",
};
/** "3 processes, 212 calls, most of the time waiting for the keyboard." */
export function whole(w: Story): string {
  const all = [...w.procs.values()];
  const own = all.filter((p) => p.of === undefined).length;
  const threads = all.filter((p) => p.of !== undefined && !p.house).length;
  const { calls, failed, ms, waits } = w.sum;
  const [why, most] = (Object.entries(waits) as [Cause, number][]).sort((a, b) => b[1] - a[1])[0] ?? [];
  const share = most ? most / Math.max(ms, 1) : 0;
  const now = w.run?.done ? undefined : w.calls.findLast((c) => c.took === undefined && w.main(c.pid) === all[0]?.pid);
  const pending = now && cause(now);
  const { signal, code } = all[0] ?? {};
  return (
    [
      many(own, "process", "processes") + (threads ? ` with ${many(threads, "more thread")}` : ""),
      many(calls, "call"),
      failed ? `${failed.toLocaleString("en")} failed` : "",
      pending
        ? `now ${waitings[pending]}`
        : share > 0.5
          ? `most of the time ${waitings[why!]}`
          : share > 0.1
            ? `${took(most!)} of ${took(ms)} ${waitings[why!]}`
            : "",
      signal ? `ended by ${signal}` : code ? `ended with ${code}` : "",
    ]
      .filter(Boolean)
      .join(", ") + "."
  );
}

/** What the arguments are called in the manual. */
const names: Record<string, string> = Object.fromEntries(
  `open path flags mode|creat path mode|openat dirfd path flags mode|close fd|read fd buf count|write fd buf count|pread64 fd buf count offset|pwrite64 fd buf count offset|readv fd iov iovcnt|writev fd iov iovcnt|lseek fd offset whence|stat path statbuf|lstat path statbuf|fstat fd statbuf|newfstatat dirfd path statbuf flags|statx dirfd path flags mask statxbuf|access path mode|faccessat dirfd path mode|faccessat2 dirfd path mode flags|chdir path|fchdir fd|getcwd buf size|mkdir path mode|mkdirat dirfd path mode|rmdir path|unlink path|unlinkat dirfd path flags|rename oldpath newpath|renameat olddirfd oldpath newdirfd newpath|renameat2 olddirfd oldpath newdirfd newpath flags|link oldpath newpath|symlink target linkpath|readlink path buf bufsiz|chmod path mode|fchmod fd mode|ftruncate fd length|truncate path length|fsync fd|flock fd operation|getdents64 fd dirp count|umask mask|ioctl fd request argp|fcntl fd cmd arg|pipe pipefd|pipe2 pipefd flags|dup oldfd|dup2 oldfd newfd|dup3 oldfd newfd flags|clone3 cl_args size|execve path argv envp|wait4 pid status options rusage|waitid idtype id infop options rusage|kill pid sig|tkill tid sig|tgkill tgid tid sig|rt_sigaction signum act oldact sigsetsize|rt_sigprocmask how set oldset sigsetsize|setpgid pid pgid|brk addr|mmap addr length prot flags fd offset|munmap addr length|mprotect addr len prot|madvise addr length advice|futex uaddr futex_op val timeout uaddr2 val3|nanosleep duration rem|clock_nanosleep clockid flags duration rem|poll fds nfds timeout|ppoll fds nfds timeout sigmask|pselect6 nfds readfds writefds exceptfds timeout sigmask|select nfds readfds writefds exceptfds timeout|socket domain type protocol|socketpair domain type protocol sv|bind sockfd addr addrlen|listen sockfd backlog|accept sockfd addr addrlen|accept4 sockfd addr addrlen flags|connect sockfd addr addrlen|shutdown sockfd how|sendto sockfd buf len flags dest_addr addrlen|recvfrom sockfd buf len flags src_addr addrlen|sendmsg sockfd msg flags|recvmsg sockfd msg flags|setsockopt sockfd level optname optval optlen|getsockopt sockfd level optname optval optlen|getsockname sockfd addr addrlen|getpeername sockfd addr addrlen|epoll_create1 flags|epoll_ctl epfd op fd event|epoll_wait epfd events maxevents timeout|epoll_pwait epfd events maxevents timeout sigmask|eventfd2 initval flags|timerfd_create clockid flags|timerfd_settime fd flags new_value old_value|setitimer which new_value old_value|sendfile out_fd in_fd offset count|prlimit64 pid resource new_limit old_limit|exit_group status`
    .split("|")
    .map((s) => [s.split(" ")[0], s]),
);
/** The arguments with their names, without what strace adds to a descriptor. */
export const given = (c: Call): [name: string, value: string][] => {
  const all = names[c.name]?.split(" ").slice(1) ?? [];
  return c.args.map((a, i) => [all[i] ?? "", bare(a)]);
};
/** What came back, in the same way. */
export const answer = (c: Call) => c.back?.replace(/^(\d+)<.*>(?:\(deleted\))?$/s, "$1") ?? "";
