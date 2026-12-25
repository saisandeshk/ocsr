// The slips in C that everybody makes once. The compiler says what it reads there; here it is what was meant, and the change
// that puts it right. Each line of the table: what clang says, what the desk says, and what clang says only because of the same slip.
import { inCpp, libraryWith } from "../../headers.ts";
import type { Fix, Range } from "./slips.ts";

/** Where a complaint stands. `rest`: the line from there on; `all`: every line. */
type Place = { n: number; p: number; line: string; rest: string; all: string[]; m: RegExpExecArray };
type Edit = { range: Range; newText: string };
/** `declares`: what follows is anywhere in the file, not only on this line. */
type Meant = { message: string; fix?: Fix; follows?: RegExp; declares?: boolean } | undefined;

const edit = (n: number, from: number, to: number, newText: string): Edit => ({
  range: { start: { line: n, character: from }, end: { line: n, character: to } },
  newText,
});
const fix = (title: string, ...edits: Edit[]): Fix => ({ title, edits });
const guess = (title: string, ...edits: Edit[]): Fix => ({ title, edits, unsure: true });

/* ── What needs an #include ──────────────────────────────────────────────── */

const headerOf = new Map(
  Object.entries({
    "arpa/inet.h": "htonl htons inet_addr inet_ntoa inet_ntop inet_pton ntohl ntohs",
    "assert.h": "assert",
    "ctype.h": "isalnum isalpha isdigit islower isprint ispunct isspace isupper isxdigit tolower toupper",
    "dirent.h": "closedir DIR opendir readdir",
    "dlfcn.h": "dlclose dlerror dlopen dlsym RTLD_LAZY RTLD_NOW",
    "errno.h": "errno EACCES EAGAIN EEXIST EINTR EINVAL ENOENT ENOMEM EPIPE EWOULDBLOCK",
    "fcntl.h": "fcntl open O_APPEND O_CREAT O_NONBLOCK O_RDONLY O_RDWR O_TRUNC O_WRONLY",
    "limits.h":
      "CHAR_BIT CHAR_MAX INT_MAX INT_MIN LLONG_MAX LONG_MAX LONG_MIN PATH_MAX SHRT_MAX UCHAR_MAX UINT_MAX ULONG_MAX",
    "math.h":
      "acos asin atan atan2 ceil cos exp fabs floor fmod hypot log log10 log2 M_PI pow round sin sqrt tan trunc",
    "netdb.h": "freeaddrinfo gai_strerror getaddrinfo gethostbyname",
    "netinet/in.h": "INADDR_ANY INADDR_LOOPBACK",
    "poll.h": "poll POLLIN POLLOUT",
    "pthread.h":
      "pthread_cond_t pthread_create pthread_join pthread_mutex_lock pthread_mutex_t pthread_mutex_unlock pthread_t",
    "semaphore.h": "sem_init sem_post sem_t sem_wait",
    "signal.h":
      "kill raise sigaction sigaddset sigemptyset signal sigprocmask sigset_t SIGALRM SIGCHLD SIGINT SIGKILL SIGPIPE SIGSEGV SIGTERM SIGUSR1",
    "stdbool.h": "bool false true",
    "stdint.h":
      "int8_t int16_t int32_t int64_t intptr_t INT32_MAX uint8_t uint16_t uint32_t uint64_t uintptr_t SIZE_MAX UINT32_MAX",
    "stdio.h":
      "EOF fclose feof fflush fgetc fgets FILE fopen fprintf fputs fread fscanf fseek fwrite getchar getline perror printf putchar puts scanf snprintf sprintf sscanf stderr stdin stdout",
    "stdlib.h":
      "abort atof atoi atol bsearch calloc div exit EXIT_FAILURE EXIT_SUCCESS free getenv malloc qsort rand RAND_MAX realloc srand strtod strtol strtoul system",
    "string.h":
      "memcmp memcpy memmove memset strcat strchr strcmp strcpy strcspn strdup strerror strlen strncat strncmp strncpy strrchr strspn strstr strtok",
    "sys/epoll.h": "epoll_create1 epoll_ctl epoll_wait EPOLLIN",
    "sys/ioctl.h": "ioctl TIOCGWINSZ",
    "sys/mman.h": "mmap munmap MAP_ANONYMOUS MAP_FAILED MAP_PRIVATE PROT_READ PROT_WRITE",
    "sys/select.h": "FD_ISSET FD_SET fd_set FD_ZERO select",
    "sys/socket.h":
      "accept bind connect listen recv recvfrom send sendto setsockopt shutdown socket socklen_t AF_INET AF_INET6 AF_UNIX SOCK_DGRAM SOCK_STREAM SOL_SOCKET SO_REUSEADDR",
    "sys/stat.h": "fstat mkdir stat S_ISDIR S_ISREG",
    "sys/time.h": "gettimeofday",
    "sys/wait.h": "wait waitpid WEXITSTATUS WIFEXITED WIFSIGNALED WNOHANG",
    "termios.h": "cfmakeraw tcgetattr tcsetattr ECHO ICANON TCSANOW",
    "time.h": "clock clock_gettime CLOCK_MONOTONIC CLOCKS_PER_SEC localtime nanosleep strftime time time_t",
    "unistd.h":
      "access chdir close dup dup2 execl execlp execv execve execvp fork getcwd getpid getppid isatty lseek pid_t pipe read sbrk sleep STDERR_FILENO STDIN_FILENO STDOUT_FILENO unlink usleep write _exit",
    "stddef.h": "NULL offsetof ptrdiff_t size_t",
  }).flatMap(([header, names]) => names.split(" ").map((n) => [n, header] as const)),
);
/** Structures by their names. */
const structs: Record<string, string> = {
  addrinfo: "netdb.h",
  dirent: "dirent.h",
  epoll_event: "sys/epoll.h",
  iovec: "sys/uio.h",
  itimerval: "sys/time.h",
  passwd: "pwd.h",
  pollfd: "poll.h",
  rusage: "sys/resource.h",
  sigaction: "signal.h",
  sockaddr: "sys/socket.h",
  sockaddr_in: "netinet/in.h",
  sockaddr_in6: "netinet/in.h",
  sockaddr_un: "sys/un.h",
  stat: "sys/stat.h",
  termios: "termios.h",
  timespec: "time.h",
  timeval: "sys/time.h",
  tm: "time.h",
  utsname: "sys/utsname.h",
  winsize: "sys/ioctl.h",
};
const has = (all: string[], header: string) =>
  all.some((l) => new RegExp(`^\\s*#\\s*include\\s*<${header.replace(/[./]/g, "\\$&")}>`).test(l));
/** The line that brings a header, below the others. Nothing when it is there. */
export function brings(all: string[], header: string): Edit[] {
  if (has(all, header)) return [];
  const last = all.findLastIndex((l) => /^\s*#\s*include\b/.test(l)) + 1;
  return [edit(last, 0, 0, `#include <${header}>${last || !all[0].trim() ? "\n" : "\n\n"}`)];
}
/** Names that the C library has in one header only. clangd finds them in its insides and does not know whose they are. */
const families: [RegExp, string][] = [
  [/^(SIG(?!_ATOMIC)\w+|(SA|SI|SEGV|FPE|ILL|BUS|CLD|TRAP)_[A-Z_]+|POLL_(ERR|HUP|IN|MSG|OUT|PRI)|SS_(DISABLE|ONSTACK)|MINSIGSTKSZ|sigval_t|sigaction|sa_handler|sa_sigaction|pthread_kill)$/, "signal.h"],
  [/^W(CONTINUED|EXITED|NOHANG|NOWAIT|STOPPED|UNTRACED)$/, "sys/wait.h"],
  [/^((HOST|LOGIN|TTY)_NAME|PTHREAD_KEYS|SEM_VALUE|DELAYTIMER|MQ_PRIO|AIO_PRIO_DELTA)_MAX$|^PTHREAD_DESTRUCTOR_ITERATIONS$/, "limits.h"],
  [/^ENOTSUP$/, "errno.h"],
  [/^(sincos|exp10|gamma|roundeven|drem)[fl]?$/, "math.h"],
]; // prettier-ignore
export const familyOf = (name: string) => families.find(([r]) => r.test(name))?.[1];
/** The header to include for a name of the C library. The server names whichever it has read it in. */
export const homeOf = (name: string, struct = false) =>
  struct ? structs[name] : (headerOf.get(name) ?? familyOf(name));
/** The header a name of the C library or of another one is in, when the program does not have it yet. In C++ the language's own
 *  names are looked up elsewhere (slips.ts). */
export function missing(message: string, all: string[], n = 0, plus = false) {
  const struct = /^(?:Variable has incomplete type|Incomplete definition of type|Invalid application of 'sizeof' to an incomplete type) '(?:struct )?(\w+)'/.exec(message)?.[1]; // prettier-ignore
  const name = struct ?? /^(?:Call to undeclared (?:library )?function|Use of undeclared identifier|Unknown type name|Unknown class name|No template named) '(\w+)'/.exec(message)?.[1]; // prettier-ignore
  if (!name) return;
  let header = homeOf(name, !!struct);
  if (plus && header && inCpp["c" + header.slice(0, -2)]) return;
  if (!struct) header ??= libraryWith(name);
  if (plus && name === "boost") header = `boost/${/\bboost::(\w+)/.exec(all[n] ?? "")?.[1] ?? "version"}.hpp`;
  if (!header || has(all, header)) return;
  return { name, header, message: `'${name}' needs '#include <${header}>'`, fix: fix(`Add #include <${header}>`, ...brings(all, header)) }; // prettier-ignore
}

/* ── What was meant ──────────────────────────────────────────────────────── */

const simple = String.raw`[\w.]+(?:\[[^\]]*\]|->\w+)*`;
const string = String.raw`"(?:[^"\\]|\\.)*"`;
/** Of a type in Python's words, or none: what a new variable probably is. */
const kindOf = (value: string) =>
  /^"/.test(value) ? "char *" : /^'/.test(value) ? "char " : /^-?\d*\.\d/.test(value) ? "double " : "int ";

const table: [says: RegExp, meant: (at: Place) => Meant][] = [
  [
    /^Using the result of an assignment as a condition/,
    ({ n, p, rest }) => {
      const m = /^([^=]*[^=!<>])=(!?)(?!=)(\s*\w+\s*\()?/.exec(rest);
      if (!m || m[3]) return; // of `if (p = malloc(4))` one cannot say
      const name = m[1].trim();
      const right = m[2] ? "!=" : "==";
      const from = p + m[1].length;
      return {
        message: `'=${m[2]}' gives '${name}' a new value. To compare, write '${right}'.`,
        fix: fix(`Change to ${right}`, edit(n, from, from + 1 + m[2].length, right)),
      };
    },
  ],
  [
    /^Format specifies type '[^']+ \*' but the argument has type '[^'*]+'$/,
    ({ n, p, line, rest }) => {
      const name = new RegExp(`^${simple}`).exec(rest)?.[0];
      if (!name || !/\bf?s?scanf\s*\(/.test(line.slice(0, p))) return;
      return {
        message: `'scanf' has to know where to put it: '&${name}'`,
        fix: fix(`Change to &${name}`, edit(n, p, p, "&")),
        follows: /uninitialized/,
      };
    },
  ],
  [
    /^(Multi-character character constant|Character constant too long)/,
    ({ n, line, all: _ }) => {
      const m = /'((?:[^'\\]|\\.){2,})'/.exec(line);
      if (!m) return;
      const text = `"${m[1].replaceAll('"', '\\"')}"`;
      return {
        message: "Single quotes hold one character. A text stands in double quotes.",
        fix: fix(`Change to ${text}`, edit(n, m.index, m.index + m[0].length, text)),
        follows: /^(Multi-character|Character constant|Incompatible integer to pointer|Implicit conversion|Overflow)/,
      };
    },
  ],
  [
    /^Result of comparison against (a string literal|@encode)/,
    ({ n, line, all }) => {
      const m = new RegExp(`(${simple}|${string})\\s*([=!]=)\\s*(${simple}|${string})`).exec(line);
      return {
        message: "This compares where the two texts lie, not what they say. 'strcmp' compares texts: 0 means equal.",
        fix:
          m &&
          fix(
            "Compare with strcmp",
            edit(n, m.index, m.index + m[0].length, `strcmp(${m[1]}, ${m[3]}) ${m[2]} 0`),
            ...brings(all, "string.h"),
          ) || undefined, // prettier-ignore
      };
    },
  ],
  [
    /^(If|For|While|Switch|Range-based for)( loop| statement)? has empty body/,
    ({ n, line, m, p }) => {
      const at = line.indexOf(";", p) >= 0 && line[p] !== ";" ? line.lastIndexOf(";") : p;
      const what = m[1].toLowerCase().replace("range-based ", "");
      const then = what === "if" ? "What stands below runs in any case." : "What stands below runs once, after it.";
      return {
        message: `The '${what}' ends at this ';'. ${then}`,
        fix: line[at] === ";" ? fix("Remove the ;", edit(n, at, at + 1, "")) : undefined,
      };
    },
  ],
  [
    /^Chained comparison/,
    ({ n, line }) => {
      const m = new RegExp(`(${simple})\\s*([<>]=?|==)\\s*(${simple})\\s*([<>]=?|==)\\s*(${simple})`).exec(line);
      if (!m) return;
      const [all, a, one, b, two, c] = m;
      const right = `${a} ${one} ${b} && ${b} ${two} ${c}`;
      return {
        message: `'${a} ${one} ${b}' is 0 or 1, and that is compared with '${c}'. Write '${right}'.`,
        fix: fix(`Change to ${right}`, edit(n, m.index, m.index + all.length, right)),
        follows: /boolean expression is always|constant .* with/,
      };
    },
  ],
  [
    /^Missing terminating '"' character/,
    ({ n, line }) => {
      const ends = /\s*\)*\s*;?\s*$/.exec(line)!.index;
      return {
        message: "This text has no closing '\"'.",
        fix: guess('Close it with "', edit(n, ends, ends, '"')),
        follows: /^Expected (expression|'[)};]')/,
      };
    },
  ],
  [
    /^Variable '(\w+)' is uninitialized when used here$/,
    ({ m }) => ({ message: `'${m[1]}' has no value yet where it is used here` }),
  ],
  [
    /^Array index (\d+) is past the end of the array \(that has type '[^[]*\[(\d+)\]'/,
    ({ m, rest }) => {
      const name = /^(\w+)\s*\[/.exec(rest)?.[1];
      const [, , size] = m;
      if (!name || !Number(size)) return;
      return { message: `'${name}' has ${size} elements, counted from 0: the last one is '${name}[${Number(size) - 1}]'` }; // prettier-ignore
    },
  ],
  [
    /^Address of stack memory associated with (?:local variable|parameter) '(\w+)' returned$/,
    ({ m }) => ({ message: `'${m[1]}' is gone when the function has returned, and its address leads nowhere` }),
  ],
  [
    /^Sizeof on array function parameter will return size of/i,
    ({ rest, line, p }) => {
      const name = /\w+/.exec(rest)?.[0] ?? /\w+/.exec(line.slice(p))?.[0];
      return {
        message: `'${name}' is only the address of an array here, so 'sizeof' cannot tell its length. Pass the length along.`,
        follows: /sizeof/i,
      };
    },
  ],
  [
    /^(?:Unannotated fall-through between switch labels|This statement may fall through)/,
    ({ n, line, all }) => {
      const before = all.slice(0, n).findLastIndex((l) => l.trim());
      const indent = /^\s*/.exec(all[before] ?? "")![0];
      return {
        message: "There is no 'break' above this, so it runs after the case before it as well",
        fix: guess("Add a break above", edit(n, 0, 0, `${indent || /^\s*/.exec(line)![0] + "    "}break;\n`)),
      };
    },
  ],
  [
    /^Result of integer division used in a floating point context/,
    ({ n, p, rest }) => {
      const m = /^(\d+)\s*\/\s*(\d+)/.exec(rest);
      if (m && Number(m[2]))
        return {
          message: `Between whole numbers, '${m[0]}' is ${Math.trunc(Number(m[1]) / Number(m[2]))}. Write '${m[1]}.0 / ${m[2]}'.`, // prettier-ignore
          fix: fix(`Change to ${m[1]}.0`, edit(n, p + m[1].length, p + m[1].length, ".0")),
        };
      const name = new RegExp(`^${simple}\\s*/`).test(rest);
      return {
        message: "Between whole numbers, '/' drops the rest before the result becomes a number with a point",
        fix: name ? fix("Divide as double", edit(n, p, p, "(double)")) : undefined,
      };
    },
  ],
  [
    /^Array type '(char)?[^']*' is not assignable$/,
    ({ n, line, all, m }) => {
      const t = new RegExp(`^(\\s*)(${simple})\\s*=\\s*([^;]+);`).exec(line);
      if (!m[1] || !t) return { message: "An array cannot be given all its values with '='. Each element is set on its own, or 'memcpy' copies them." }; // prettier-ignore
      const right = `strcpy(${t[2]}, ${t[3].trim()});`;
      return {
        message: `A text is copied into an array, not assigned: '${right.slice(0, -1)}'`,
        fix: guess(`Change to ${right}`, edit(n, t[1].length, t[0].length, right), ...brings(all, "string.h")),
      };
    },
  ],
  [
    /^Expected expression$/,
    ({ line, p }) =>
      line[p] === "{" && /^\s*[\w.>[\]-]+\s*=\s*$/.test(line.slice(0, p))
        ? { message: "Values in braces can only be given where the variable is declared" }
        : undefined,
  ],
  [
    /^Non-void function does not return a value( in all control paths)?$/,
    ({ m }) => ({
      message: m[1]
        ? "This function promises a value, and there is a way through it without a 'return'"
        : "This function promises a value, and ends without a 'return'",
    }),
  ],
  [
    /^(?:Call to undeclared function|Use of undeclared identifier) '(elif|elsif|elseif|null|nil|None|True|False)'/,
    ({ n, p, m, all }) => {
      const right = { null: "NULL", nil: "NULL", None: "NULL", True: "true", False: "false" }[m[1]] ?? "else if";
      return {
        message: `In C it is '${right}'`,
        fix: fix(
          `Change to ${right}`,
          edit(n, p, p + m[1].length, right),
          ...(/^(true|false)$/.test(right) ? brings(all, "stdbool.h") : []),
        ),
        follows: /^Expected ';' after expression/,
      };
    },
  ],
  [
    /^Use of undeclared identifier '(\w+)'$/,
    ({ n, p, line, rest, m }) => {
      const t = /^\w+\s*=(?!=)\s*([^\s;]+)/.exec(rest);
      const first = /^\s*$|\bfor\s*\(\s*$/.test(line.slice(0, p));
      if (!t || !first || headerOf.has(m[1])) return;
      const type = kindOf(t[1]);
      return {
        message: `'${m[1]}' is new here, and needs its type: '${type}${m[1]}'`,
        fix: guess(`Change to ${type}${m[1]}`, edit(n, p, p, type)),
        follows: new RegExp(`^Use of undeclared identifier '${m[1]}'$`, "i"),
        declares: true,
      };
    },
  ],
];
/** What was meant where clang says this, if it is one of these. */
export function classic(message: string, range: Range, all: string[]): Meant {
  const { line: n, character: p } = range.start;
  const line = all[n] ?? "";
  const said = message.replace(/ \(fix(es)? available\)$/, "");
  for (const [says, meant] of table) {
    const m = says.exec(said);
    if (!m) continue;
    const found = meant({ n, p, line, rest: line.slice(p), all, m });
    if (found) return found;
  }
}
/** What stands between the brackets that open at `from`, comma by comma, on one line. Nothing when they do not close there. */
function given(line: string, from: number): { list: string[]; end: number } | undefined {
  const list = [""];
  let deep = 0;
  for (let i = from; i < line.length; i++) {
    const text = /^("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')/.exec(line.slice(i))?.[0];
    if (text) {
      list[list.length - 1] += text;
      i += text.length - 1;
      continue;
    }
    const c = line[i];
    if ("([{".includes(c) && !deep++) continue;
    if (")]}".includes(c) && !--deep) return { list, end: i };
    if (c === "," && deep === 1) list.push("");
    else list[list.length - 1] += c;
  }
}
/** Slips that no compiler mentions, though the program goes wrong: found in the text itself. */
export function silent(all: string[]) {
  return all.flatMap((line, n) => {
    const m = /(?<![\w.>:])(open|openat)\s*\(/.exec(line.replace(/\/\/.*/, ""));
    const { list, end } = (m && given(line, m.index + m[0].length - 1)) ?? { list: [], end: 0 };
    if (!m || list.length !== (m[1] === "open" ? 2 : 3) || !/\bO_(CREAT|TMPFILE)\b/.test(list.at(-1)!)) return [];
    return [
      {
        severity: 2,
        range: { start: { line: n, character: m.index }, end: { line: n, character: end + 1 } },
        message: `With 'O_CREAT', '${m[1]}' takes one more argument: the permissions of the new file, such as 0644. Without it they are whatever happens to be there.`,
        fixes: [fix("Add 0644", edit(n, end, end, ", 0644"))],
      },
    ];
  });
}
/** Someone who writes "falls through" above a case knows that it does. gcc reads that, clang does not. */
export const wanted = (range: Range, all: string[]) =>
  all.slice(Math.max(0, range.start.line - 2), range.start.line + 1).some((l) => /(\/\/|\/\*).*\bfalls?[ -]?(s |-)?thr(ough|u)\b/i.test(l)); // prettier-ignore
