// What a program asked of the kernel: the calls as the server hands them to the window, and how to read their arguments, which stay
// as strace wrote them. The server makes them (server/modules/kernel), the window puts them into words (features/kernel/say.ts).

/** A line of the reader's own: file, line, function. */
export type Spot = [path: string, line: number, name: string];
/** One call, or several alike that stand as one. Also what happens to a process: a signal that arrives, and its end. */
export type Call = {
  /** Counts up in the order in which things began, over all processes. */ id: number;
  pid: number;
  /** Milliseconds since the start of the program. */ at: number;
  /** The name of the call. For what happens to a process: "signal" with its name and details as arguments, or "end". */
  name: string;
  args: string[];
  /** How long it took, in milliseconds. Missing while it has not returned. */ took?: number;
  /** What came back, as strace writes it: "13", "3</etc/hosts>", "1 ([{fd=4, revents=POLLIN}])". */ back?: string;
  /** Why it failed: "ENOENT". */ err?: string;
  /** Which of the places it came from. */ place?: number;
  /** Begins a program or ends it: number of the fold it lies in. */ fold?: number;
  /** The library's own business, which nobody asked for by name. */ house?: true;
  /** Several alike: how many, what they brought together, and the last of them. */ times?: number;
  sum?: number;
  last?: { args: string[]; back?: string };
  /** The last thing that began anywhere before this one returned. */ until?: number;
  /** What it was waiting for: the write whose bytes it got, the end of the process, the `kill`. */ from?: number;
  /** The thread whose end it waits for. */ whom?: number;
  /** For an `execve` that failed: how many folders were looked in for the program. */ tries?: number;
  /** For `poll`, `select` and `epoll_wait`: the descriptors that have something, and what. */
  ready?: [fd: string, events: string][];
  /** What it did to the table of open files: a number, and what it stands for from now on, or null. */ fds?: Change[];
};
/** `end`: of a pipe, which one. */
export type Open = { name: string; end?: "r" | "w"; by: number; exec?: true };
export type Change = [fd: number, open: Open | null];
export type Proc = {
  pid: number;
  /** Which process or thread started it, with which call. */ parent?: number;
  by?: number;
  /** The process that a thread belongs to. */ of?: number;
  /** A thread that a library, or a program of somebody else, has for its own work. */ house?: boolean;
  /** What it is called, and from which call on: after `execve` a process has another name. */ names: [
    from: number,
    name: string,
  ][];
  /** The first and the last thing it did. */ first: number;
  last?: number;
  code?: number;
  signal?: string;
  /** What 0, 1 and 2 were when the first process began, as far as its calls have told. */ given?: string[];
};
/** What a program does before its own code begins, or after it has returned. */
export type Fold = {
  id: number;
  pid: number;
  what: "load" | "start" | "end";
  first: number;
  at: number;
  calls: number;
  libs: string[];
  /** Milliseconds from its first call to its last. */ ms: number;
};
/** What was left out of a long run, between the oldest and the newest. `stay`: calls in there that have not returned. */
export type Gap = {
  from: number;
  to: number;
  calls: number;
  stay: number[];
  fds: [pid: number, changes: Change[]][];
};
export type Sum = {
  calls: number;
  failed: number;
  /** From the first thing to the last. */ ms: number;
  /** What the first process waited for, in milliseconds. */ waits: Partial<Record<Cause, number>>;
};
export type Cause = "keyboard" | "child" | "clock" | "lock" | "network" | "pipe" | "signal" | "thread";
/** What has changed since the last time. With `all`, everything there is. */
export type News = {
  run?: Watched;
  all?: true;
  calls: Call[];
  /** They have become part of another one. */ gone: number[];
  procs: Proc[];
  folds: Fold[];
  /** From this number on. */ places: [from: number, list: Spot[][]];
  /** How many calls came from a line. */ lines: [path: string, line: number, calls: number][];
  gap?: Gap;
  sum: Sum;
};
/** The run that was watched. `dir`: where it ran. */
export type Watched = { id: string; path: string; lang: string; dir: string; done: boolean };

/* ── Reading arguments ───────────────────────────────────────────────────── */

const Q = 34; // "
const skip: Record<number, number> = { 40: 41, 91: 93, 123: 125 }; // ( [ {
/** Where the string ends that begins here: behind its closing quote. */
function past(s: string, i: number) {
  for (i++; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c === 92) i++;
    else if (c === Q) return i + 1;
  }
  return i;
}
/** Where a descriptor's name ends that begins here with "<". An arrow between two addresses does not end it. */
function named(s: string, i: number) {
  const path = s[i + 1] === "/";
  let deep = 0;
  for (; i < s.length; i++) {
    const c = s[i];
    if (c === "\\") i++;
    else if (c === "<") deep++;
    else if (c === ">" && (path || s[i - 1] !== "-") && !--deep) return i + 1;
  }
  return i;
}
/** The arguments that begin at `i`, up to the bracket that closes them, and where that is. */
export function split(s: string, i = 0): { args: string[]; end: number } {
  const args: string[] = [];
  const open: number[] = [];
  let from = i;
  for (; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c === Q) i = past(s, i) - 1;
    else if (c === 60) {
      // "<" follows a descriptor, or it is a shift
      const b = s.charCodeAt(i - 1);
      if ((b >= 48 && b <= 57 && s[i + 1] !== "<") || b === 68) i = named(s, i) - 1;
    } else if (skip[c]) open.push(skip[c]);
    else if (c === open.at(-1)) open.pop();
    else if (open.length) continue;
    else if (c === 41 || c === 93 || c === 125) break;
    else if (c === 44) {
      args.push(s.slice(from, i).trim());
      from = i + 1;
    }
  }
  const last = s.slice(from, i).trim();
  if (last || args.length) args.push(last);
  return { args, end: i };
}
/** The parts of "[a, b]" or "{x=1, y=2}". */
export const items = (s = "") => (/^[[{]/.test(s) ? split(s, 1).args : []);
/** One field of "{x=1, y=2}". */
export const field = (s: string | undefined, name: string) =>
  items(s)
    .find((x) => x.startsWith(name + "="))
    ?.slice(name.length + 1);

const plain: Record<string, number> = { n: 10, t: 9, r: 13, f: 12, v: 11, a: 7, b: 8, e: 27 };
/** The bytes of a string as strace writes it, and whether there were more. */
export function bytes(s: string): { bytes: number[]; cut: boolean } {
  const out: number[] = [];
  const end = past(s, 0) - 1;
  for (let i = 1; i < end; i++) {
    if (s[i] !== "\\") {
      out.push(s.charCodeAt(i));
      continue;
    }
    const m = /^(?:x([\da-f]{2})|([0-7]{1,3}))/.exec(s.slice(i + 1, i + 5));
    if (m) {
      out.push(m[1] ? parseInt(m[1], 16) : parseInt(m[2], 8));
      i += m[0].length;
    } else out.push(plain[s[++i]] ?? s.charCodeAt(i));
  }
  return { bytes: out, cut: s.startsWith("...", end + 1) };
}
const utf8 = new TextDecoder();
/** A path or a name, as it is. Null for anything else than a string. */
export const text = (s: string | undefined) =>
  s?.[0] === '"' ? utf8.decode(new Uint8Array(bytes(s).bytes)) : undefined;

/** A descriptor: its number, and what it stands for. */
export type Fd = { n: number; name: string };
export function fd(s: string | undefined): Fd | undefined {
  const m = s && /^(\d+)<(.*)>(?:\(deleted\))?$/s.exec(s);
  return m ? { n: Number(m[1]), name: named_(m[2]) } : undefined;
}
/** Paths are written like strings; what a counter counts is not part of its name. */
const named_ = (s: string) =>
  s[0] === "/"
    ? (text(`"${s.replace(/<(?:char|block) [\d:]+>$/, "")}"`) ?? s)
    : s.replace(/^\{?eventfd-count=.*?(eventfd-id=\d+).*$/, "$1");
// Between the addresses of a connection stands an arrow, and it is not the end of the name.
const NAME = String.raw`<(?:->(?=[^\s,<>]*\]>)|[^<>\\]|\\.|<[^>]*>)*>`;
/** What was given, without what strace adds to a descriptor. */
export const bare = (s: string) => s.replace(new RegExp(String.raw`((?:\b|^)(?:\d+|AT_FDCWD))` + NAME, "g"), "$1");
/** The descriptors that a `poll` or `select` asks about; for `select` by what it asks: to read, to write, for trouble. */
export const sets = ({ name, args }: Pick<Call, "args" | "name">): string[][] =>
  /^p?poll$/.test(name)
    ? [items(args[0]).map((x) => field(x, "fd") ?? "")]
    : /select/.test(name)
      ? args.slice(1, 4).map((x) => x.match(new RegExp(String.raw`\d+(?:${NAME})?`, "g")) ?? [])
      : [];
/** The number that came back. */
export const result = (c: Pick<Call, "back">) => {
  const m = /^(?:-?\d+(?![\dx])|0x[\da-f]+)/.exec(c.back ?? "");
  return m ? Number(m[0]) : undefined;
};

/** What a descriptor is. */
export type Sort = "file" | "terminal" | "pipe" | "socket" | "events" | "other";
export const sort = (name: string): Sort =>
  /^\/dev\/(?:pts\/\d+|tty\w*|ptmx|console)$/.test(name)
    ? "terminal"
    : name[0] === "/"
      ? "file"
      : /^pipe:/.test(name)
        ? "pipe"
        : /^(?:TCP|UDP|UNIX|RAW|NETLINK|PACKET|ICMP|SCTP|MPTCP|socket)/i.test(name)
          ? "socket"
          : /eventpoll|eventfd|timerfd|signalfd|inotify|io_uring/.test(name)
            ? "events"
            : "other";
/** The way that bytes take which are written here, or read here: a pipe has one, a connection has two. */
export function way(name: string, out: boolean): string | undefined {
  if (sort(name) === "pipe") return name;
  const m = /^\w[\w-]*:\[(.+)->([^,]+?)(?:,.*)?\]$/.exec(name);
  return m ? (out ? `${m[1]}>${m[2]}` : `${m[2]}>${m[1]}`) : undefined;
}

/* ── Sorts of calls ──────────────────────────────────────────────────────── */

const list = (s: string) => new Set(s.split(" "));
export const reads = list("read readv pread64 preadv preadv2 recvfrom recvmsg recv");
export const writes = list("write writev pwrite64 pwritev pwritev2 sendto sendmsg send");
export const starts = list("fork vfork clone clone3");
export const waits = list("wait4 waitid waitpid");
export const naps = list("nanosleep clock_nanosleep");
export const locks = list("futex futex_waitv futex_wait");
export const polls = list(
  "poll ppoll select pselect6 _newselect epoll_wait epoll_pwait epoll_pwait2 io_uring_enter io_getevents",
);
export const pauses = list("pause rt_sigsuspend sigsuspend rt_sigtimedwait rt_sigpending");
export const memory = list(
  "brk mmap munmap mprotect mremap madvise mlock mlock2 munlock mlockall munlockall msync mincore membarrier memfd_create shmget shmat shmdt shmctl pkey_mprotect",
);
const network = list(
  "socket bind listen accept accept4 connect shutdown getsockname getpeername setsockopt getsockopt socketpair sendto sendmsg sendmmsg recvfrom recvmsg recvmmsg epoll_create epoll_create1 epoll_ctl epoll_wait epoll_pwait epoll_pwait2",
);
const processes = list(
  "execve execveat exit exit_group kill tkill tgkill rt_sigaction rt_sigprocmask rt_sigreturn rt_sigqueueinfo sigaltstack signal end pipe pipe2 dup dup2 dup3 getpid getppid gettid setsid setpgid getpgid getpgrp getsid prctl arch_prctl set_tid_address set_robust_list rseq sched_yield sched_getaffinity sched_setaffinity prlimit64 getrlimit setrlimit getuid geteuid getgid getegid setuid setgid tcsetpgrp pidfd_open pidfd_send_signal pidfd_getfd unshare setns ptrace capget capset times getrusage signalfd signalfd4",
);
const files = list(
  "open openat openat2 creat close close_range stat lstat fstat newfstatat statx access faccessat faccessat2 lseek chmod fchmod fchmodat fchmodat2 chown fchown lchown fchownat truncate ftruncate fallocate fsync fdatasync sync syncfs sync_file_range rename renameat renameat2 link linkat symlink symlinkat unlink unlinkat mkdir mkdirat rmdir readlink readlinkat getdents getdents64 chdir fchdir getcwd umask fcntl flock ioctl sendfile copy_file_range splice tee vmsplice statfs fstatfs utimensat utime utimes futimesat mknod mknodat inotify_init inotify_init1 inotify_add_watch inotify_rm_watch chroot mount umount2 fadvise64 readahead getxattr lgetxattr fgetxattr setxattr listxattr llistxattr flistxattr",
);

/** The first descriptor a call is about. */
export const about = (c: Pick<Call, "args" | "name">) =>
  fd(c.args[0]) ?? fd(sets(c).flat()[0]) ?? (c.name === "mmap" ? fd(c.args[4]) : undefined);
/** What a program waits for in a call that can take as long as it likes. */
export function cause(c: Pick<Call, "name" | "args" | "whom">): Cause | undefined {
  const { name } = c;
  if (waits.has(name)) return "child";
  if (naps.has(name)) return "clock";
  if (locks.has(name)) return c.whom ? "thread" : "lock";
  if (pauses.has(name)) return "signal";
  const kind = sort(about(c)?.name ?? "");
  if (/^(?:accept4?|connect)$/.test(name)) return "network";
  if (polls.has(name))
    return kind === "terminal"
      ? "keyboard"
      : kind === "pipe"
        ? "pipe"
        : c.args[0] === "NULL" || (/select/.test(name) && c.args.slice(1, 4).every((x) => x === "NULL"))
          ? "clock"
          : "network";
  if (reads.has(name) || writes.has(name))
    return kind === "terminal" && reads.has(name)
      ? "keyboard"
      : kind === "pipe"
        ? "pipe"
        : kind === "socket"
          ? "network"
          : /timerfd/.test(c.args[0])
            ? "clock"
            : undefined;
}
/** Errors that only say "not now", "that was all" or "it is not one of those". A program that asks like this expects them. */
export const mild = list(
  "EAGAIN EINPROGRESS EINTR ERESTARTSYS ERESTARTNOHAND ERESTARTNOINTR ERESTART_RESTARTBLOCK ECHILD ENOTTY ETIMEDOUT",
);
/** Signals that a program brings upon itself. By the others it is only told to end. */
export const crashes = list("SIGSEGV SIGBUS SIGFPE SIGILL SIGABRT SIGSYS SIGTRAP");
export type Kind = "files" | "network" | "processes" | "memory" | "waiting" | "failures";
/** Under which headings a call is found. */
export function kinds(c: Call): Set<Kind> {
  const out = new Set<Kind>();
  const s = sort(about(c)?.name ?? "");
  const moves = reads.has(c.name) || writes.has(c.name) || c.name === "close" || c.name === "fcntl";
  if (starts.has(c.name) || waits.has(c.name) || processes.has(c.name) || (moves && s === "pipe")) out.add("processes");
  if (network.has(c.name) || (moves && s === "socket")) out.add("network");
  if (memory.has(c.name)) out.add("memory");
  if ((moves && (s === "file" || s === "terminal")) || (files.has(c.name) && !moves)) out.add("files");
  if ((c.took === undefined || c.took >= 1) && cause(c)) out.add("waiting");
  if (c.err && !mild.has(c.err)) out.add("failures");
  if ((c.name === "end" && crashes.has(c.args[1])) || (c.name === "signal" && crashes.has(c.args[0])))
    out.add("failures");
  return out;
}
