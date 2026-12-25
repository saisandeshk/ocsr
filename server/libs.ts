// Libraries and programs that are wanted and that this machine lacks. On Debian and Ubuntu they are in the distribution's own
// packages, which apt looks up, fetches and checks for anybody; only installing them needs an administrator. So they are unpacked
// into a folder of the desk's, <cache>/tools/libs, and compilers, linkers, shells and programs find them there through the
// environment, which everything the desk starts inherits. Nothing of the system changes. Without the folder they are gone again.
//
// What is wanted is said as a program would: "readline/readline.h", "-lreadline", "-m32" for 32-bit C, ":valgrind" for the program
// of that name, "=nasm,gdb-multiarch" for packages.
import { execFile, spawn } from "node:child_process";
import {
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  readlinkSync,
  renameSync,
  rmSync,
  statSync,
  symlinkSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { userInfo } from "node:os";
import { delimiter, dirname, join, relative, resolve } from "node:path";
import type { App } from "./app.ts";
import { cache } from "./config.ts";
import { libraryOf } from "./headers.ts";
import { Fail } from "./http.ts";

/** Where programs are that the desk has got for itself. After all others: what the system has is meant first. */
export const bins = ["usr/bin", "usr/sbin", "usr/games"].map((d) => join(cache, "tools", "libs", d));
const triple = process.arch === "arm64" ? "aarch64-linux-gnu" : "x86_64-linux-gnu";
const arch = process.arch === "arm64" ? "arm64" : "amd64";
const DAY = 86_400_000;

/** The C library as only a program for 32-bit machines misses it. */
const small: Record<string, string> = { "-m32++": "g++-multilib", "-m32": "gcc-multilib" };

/**
 * What a library says of itself for pkg-config, in "x.pc": in which folders its headers are, those of what it needs as well, and
 * what a program is linked with. `dirs`: where such files are.
 */
export function pkg(name: string, dirs: string[], met = new Set<string>()): { include: string[]; links: string[] } {
  const file = dirs.map((d) => join(d, name + ".pc")).find((f) => existsSync(f));
  if (!file || met.has(name)) return { include: [], links: [] };
  met.add(name);
  const text = readFileSync(file, "utf8");
  const vars = new Map([...text.matchAll(/^(\w+)=(.*)$/gm)].map((m) => [m[1], m[2].trim()]));
  const full = (s: string, depth = 0): string =>
    depth > 8 ? "" : s.replace(/\$\{(\w+)\}/g, (_, v) => full(vars.get(v) ?? "", depth + 1));
  const field = (k: string) => full(new RegExp(`^${k}:(.*)$`, "m").exec(text)?.[1] ?? "");
  const flags = (k: string, start: string) =>
    field(k)
      .split(/\s+/)
      .filter((f) => f.startsWith(start) && f.length > 2);
  const needs = [...field("Requires").matchAll(/([a-zA-Z][\w+.-]*)(\s*[<>=!]+\s*\S+)?/g)].map((m) =>
    pkg(m[1], dirs, met),
  );
  return {
    include: [...new Set([...flags("Cflags", "-I").map((f) => f.slice(2)), ...needs.flatMap((n) => n.include)])],
    links: [...new Set([...flags("Libs", "-l"), ...needs.flatMap((n) => n.links)])],
  };
}

type Line = { path: string; packages: string[] };
/** The package to take for a header or a library, from what the index says of all files that end like it. `dir`: where the
 *  compiler has to look besides, when the header is not where headers are. */
export function choose(what: string, lines: Line[]): { package: string; dir?: string } | null {
  const lib = /^-l(.+)$/.exec(what)?.[1];
  const program = /^:(.+)$/.exec(what)?.[1];
  const good = (p: string) => !/-cross$|-(arm|mips|ppc|s390|riscv|i386|x32)\w*-cross|^universe\/debug\//.test(p);
  const found = lines.flatMap(({ path, packages }) => {
    const names = packages.filter(good);
    if (!names.length) return [];
    if (program)
      return /^usr\/(s?bin|games)\/[^/]+$/.test(path) && path.endsWith("/" + program)
        ? [{ far: 0, dir: "", names }]
        : [];
    if (lib) return path.replace(`${triple}/`, "") === `usr/lib/lib${lib}.so` ? [{ far: 0, dir: "", names }] : [];
    const m = /^usr\/include\/(?:([\w-]+-linux-gnu)\/)?(.*)$/.exec(path);
    if (!m || (m[1] && m[1] !== triple) || !(m[2] === what || m[2].endsWith("/" + what))) return [];
    const dir = m[2].slice(0, -what.length - 1);
    return [{ far: dir ? dir.split("/").length : 0, dir: dir && (m[1] ? m[1] + "/" : "") + dir, names }];
  });
  const [best] = found.sort((a, b) => a.far - b.far || a.dir.length - b.dir.length);
  if (!best || best.far > 2) return null;
  // The distribution's main part comes before what others add to it, and the shorter name before its variations.
  const [first] = best.names.sort(
    (a, b) =>
      Number(a.split("/").length > 2) - Number(b.split("/").length > 2) ||
      Number(/gnutls/.test(a)) - Number(/gnutls/.test(b)) ||
      a.length - b.length ||
      a.localeCompare(b),
  );
  return { package: first.split("/").at(-1)!, ...(best.dir ? { dir: best.dir } : {}) };
}
/** What a package had in it when courses wrote down what to install, and what has become one of its own since: the machine that
 *  xv6 runs on. `there`: whether this system has a package of that name. */
const parted: Record<string, string> = { "qemu-system-misc": "qemu-system-riscv" };
export async function whole(names: string[], there: (name: string) => Promise<boolean>) {
  const out = [...names];
  for (const n of names) if (parted[n] && !out.includes(parted[n]) && (await there(parted[n]))) out.push(parted[n]);
  return out;
}
/** "'http://…/x_1.2_amd64.deb' x_1.2_amd64.deb 180250 SHA256:…", for each package that is to be fetched. */
export const parcels = (said: string) =>
  [...said.matchAll(/^'\S+' ([^\s_]+)_\S+ (\d+)/gm)].map((m) => ({ name: m[1], size: Number(m[2]) }));

const isLink = (p: string) => !!lstatSync(p, { throwIfNoEntry: false })?.isSymbolicLink();
function* walk(dir: string): Generator<string> {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    yield p;
    if (e.isDirectory()) yield* walk(p);
  }
}
/** Moves a tree into another one. Where a link stands in the way of a folder, the folder takes its place: nothing is ever written
 *  through a link, which may lead into the system. */
export function merge(from: string, to: string) {
  mkdirSync(to, { recursive: true });
  for (const e of readdirSync(from, { withFileTypes: true })) {
    const [a, b] = [join(from, e.name), join(to, e.name)];
    if (e.isDirectory()) {
      if (isLink(b)) unlinkSync(b);
      merge(a, b);
    } else {
      rmSync(b, { force: true, recursive: true });
      renameSync(a, b);
    }
  }
}
/** Packages expect to be unpacked over a whole system. Here half of it stands elsewhere, so what they point to is found again. */
export function mend(root: string, system = "/") {
  const there = (path: string) => join(system, path);
  for (const p of [...walk(root)]) {
    const where = "/" + relative(root, p);
    if (isLink(p)) {
      const to = readlinkSync(p);
      const path = resolve(dirname(where), to); // as it would be in the system
      const [own, theirs] = [join(root, path), there(path)];
      if (existsSync(p) && !to.startsWith("/")) continue;
      const now = existsSync(own) && !isLink(own) ? own : existsSync(theirs) ? theirs : null;
      if (now && now !== to) {
        unlinkSync(p);
        symlinkSync(now, p);
      }
      continue;
    }
    const s = statSync(p);
    if (!s.isFile() || s.size > 64 << 10) continue;
    // Texts that say where things are: for the linker, for pkg-config, and the small programs some libraries bring.
    const script = /\.(so|a)$/.test(p) && s.size < 4096;
    const says = /\.pc$/.test(p) || /\/bin\/[\w.+-]+-config$/.test(p);
    if (!script && !says) continue;
    const b = readFileSync(p);
    if (b.includes(0)) continue;
    const text = b.toString("utf8");
    const now = script
      ? text.replace(/\/[\w./+-]+/g, (x) => (!existsSync(there(x)) && existsSync(join(root, x)) ? join(root, x) : x))
      : text.replace(/^(prefix|exec_prefix)=("?)\/usr(?=["/\s]|$)/gm, `$1=$2${root}/usr`);
    if (now !== text) writeFileSync(p, now);
  }
  // Java's programs are chosen by a script that runs when it is installed.
  const jvm = join(root, "usr/lib/jvm");
  if (existsSync(jvm))
    for (const v of readdirSync(jvm)) {
      const bin = join(jvm, v, "bin");
      if (!v.startsWith("java-") || !existsSync(bin)) continue;
      mkdirSync(join(root, "usr/bin"), { recursive: true });
      for (const x of readdirSync(bin))
        if (!lstatSync(join(root, "usr/bin", x), { throwIfNoEntry: false }))
          symlinkSync(join(bin, x), join(root, "usr/bin", x));
    }
  // A folder of headers that both have is found here first. What only the system has in it must be seen in it too.
  const shared = join(root, "usr/include", triple);
  if (existsSync(shared))
    for (const p of [...walk(shared)]) {
      const theirs = there(relative(root, p));
      if (isLink(p) || !statSync(p).isDirectory() || !existsSync(theirs) || !statSync(theirs).isDirectory()) continue;
      for (const name of readdirSync(theirs))
        if (!lstatSync(join(p, name), { throwIfNoEntry: false })) symlinkSync(join(theirs, name), join(p, name));
    }
}

const run = (cmd: string, args: string[], cwd = "/", ms = 60_000) =>
  new Promise<{ code: number; out: string; err: string }>((done) =>
    execFile(
      cmd,
      args,
      { cwd, timeout: ms, maxBuffer: 64 << 20, env: { ...process.env, LC_ALL: "C" } },
      (e: any, out, err) => done({ code: e ? (e.code ?? 1) : 0, out, err }),
    ),
  );
const has = (name: string) => (process.env.PATH ?? "").split(delimiter).some((d) => d && existsSync(join(d, name)));

let may: boolean | undefined;
/** Whether the owner may install things for the whole machine. */
export function isAdmin() {
  if (may !== undefined) return may;
  try {
    const me = userInfo();
    may =
      me.uid === 0 ||
      readFileSync("/etc/group", "utf8")
        .split("\n")
        .map((l) => l.split(":"))
        .some(
          ([name, , gid, who = ""]) =>
            /^(sudo|wheel|admin)$/.test(name) && (Number(gid) === me.gid || who.split(",").includes(me.username)),
        );
  } catch {
    may = false;
  }
  return may;
}

type State = {
  packages: string[];
  /** Folders to look for headers in as well: Eigen's are in one of their own. */ dirs: string[];
  /** What a program is linked with when it includes this: "SDL2" → "-lSDL2". */ links: Record<string, string[]>;
};
export class Libs {
  private app: Pick<App, "emit">;
  readonly root = join(cache, "tools", "libs");
  private state: State = { packages: [], dirs: [], links: {} };
  private before = { ...process.env };
  private going: Promise<unknown> = Promise.resolve();
  constructor(app: Pick<App, "emit">) {
    this.app = app;
    this.look();
    this.apply();
  }
  /** What is here is written down in the folder itself, which `ocsr get` adds to as well. */
  private look() {
    try {
      this.state = { ...this.state, ...JSON.parse(readFileSync(this.file, "utf8")) };
    } catch {}
  }
  /** Something else has added to the folder. */
  again() {
    this.look();
    this.apply();
    this.app.emit("libs", { what: "", phase: "ready" });
  }
  private get file() {
    return join(this.root, "desk.json");
  }
  /** Whether packages can be had without an administrator. */
  get able() {
    return has("apt-get") && has("dpkg-deb") && has("curl");
  }
  /** The distribution by its name, and the word its archive uses for this version. */
  get system() {
    let text = "";
    try {
      text = readFileSync("/etc/os-release", "utf8");
    } catch {}
    const said = (k: string) => new RegExp(`^${k}="?([^"\\n]*)`, "m").exec(text)?.[1] ?? "";
    const ubuntu = said("UBUNTU_CODENAME");
    return { name: said("NAME") || "Linux", ubuntu: !!ubuntu, suite: ubuntu || said("VERSION_CODENAME") };
  }
  /** Folders that are not there yet are no trouble to a compiler, and a terminal that is open knows them once they are. */
  private apply() {
    if (!this.able && !this.state.dirs.length) return;
    const at = (...p: string[]) => join(this.root, ...p);
    const gcc = (() => {
      try {
        const dir = `/usr/lib/gcc/${triple}`;
        return readdirSync(dir).map((v) => at(dir, v, "32"));
      } catch {
        return [];
      }
    })();
    const headers = [at("usr/include"), at("usr/include", triple), ...this.state.dirs];
    const libs = [at("usr/lib", triple), at("usr/lib"), at("usr/lib32")];
    const add = (name: string, dirs: string[], last = false) => {
      const own = this.before[name]?.split(delimiter).filter(Boolean) ?? [];
      process.env[name] = (last ? [...own, ...dirs] : [...dirs, ...own]).join(delimiter);
    };
    add("C_INCLUDE_PATH", headers);
    add("CPLUS_INCLUDE_PATH", headers);
    add("LIBRARY_PATH", [...libs, ...gcc]);
    add("LD_LIBRARY_PATH", libs, true);
    add("PKG_CONFIG_PATH", this.notes.slice(0, 2));
    add("CMAKE_PREFIX_PATH", [at("usr")]);
    add("PATH", bins, true);
    // These look for their other half where the system would have it.
    if (existsSync(at("usr/libexec/valgrind"))) process.env.VALGRIND_LIB = at("usr/libexec/valgrind");
  }
  /** Where libraries say for pkg-config how they are used: the desk's first, then the system's. */
  private get notes() {
    return [this.root, "/"].flatMap((r) => [
      join(r, "usr/lib", triple, "pkgconfig"),
      join(r, "usr/share/pkgconfig"),
      ...(r === "/" ? ["/usr/lib/pkgconfig", "/usr/lib64/pkgconfig"] : []),
    ]);
  }
  /** The flags for a program that includes this. */
  links(header: string): string[] {
    const { links } = this.state;
    return libraryOf(header)?.links ?? links[header] ?? links[header.split("/")[0]] ?? [];
  }
  /** Where a header is, for a compiler that the desk starts. */
  where(header: string): string | undefined {
    const dirs = [join(this.root, "usr/include"), join(this.root, "usr/include", triple), ...this.state.dirs];
    return [...dirs, "/usr/local/include", "/usr/include", join("/usr/include", triple)].find((d) =>
      existsSync(join(d, header)),
    );
  }
  /** Whether a header is here. One that has only now been found in a folder of its library's is known from then on. */
  has(header: string): boolean {
    if (this.where(header)) return true;
    if (!this.settle(header)) return false;
    this.app.emit("libs", { what: header, phase: "ready" });
    return true;
  }
  /** A header that is here in a folder which has to be named, "glib-2.0/glib.h": from now on that folder is known, with what the
   *  library says of itself. Whether that has found it. */
  private settle(header: string): boolean {
    const found = ["/usr/include", join(this.root, "usr/include")].flatMap((top) =>
      (existsSync(top) ? readdirSync(top) : []).map((d) => join(top, d)).filter((d) => existsSync(join(d, header))),
    );
    for (const dir of found)
      for (const notes of this.notes)
        for (const f of (existsSync(notes) ? readdirSync(notes) : [])
          .filter((n) => n.endsWith(".pc"))
          .sort((a, b) => a.length - b.length)) {
          if (!readFileSync(join(notes, f), "utf8").includes("/" + dir.split("/").at(-1))) continue;
          const { include, links } = pkg(f.slice(0, -3), this.notes);
          if (!include.includes(dir)) continue;
          this.state.dirs = [...new Set([...this.state.dirs, ...include.filter((d) => !/\/usr\/include\/?$/.test(d))])];
          this.state.links[header.split("/")[0]] = links;
          this.keep();
          return true;
        }
    return false;
  }
  private keep() {
    mkdirSync(this.root, { recursive: true });
    writeFileSync(this.file, JSON.stringify(this.state, null, 1));
    this.apply();
  }
  /** What an administrator would type, where the desk cannot do it alone. */
  command(what: string) {
    const own = /^:/.test(what) ? `/usr/bin/${what.slice(1)}` : `/usr/include/${what}`;
    const file = /^-l/.test(what) ? `/usr/lib64/lib${what.slice(2)}.so` : own;
    if (what.startsWith("-m32")) return has("dnf") ? "sudo dnf install glibc-devel.i686 libgcc.i686" : "";
    return has("dnf") ? `sudo dnf install ${file}` : has("pacman") ? `pacman -F ${file.split("/").at(-1)}` : "";
  }

  /* ── Which package ───────────────────────────────────────────────────── */

  /** Every header, library and program of the distribution, with the package it is in. */
  private async index() {
    const { name, suite, ubuntu } = this.system;
    const file = join(cache, "tools", `packages-${suite}-${arch}.gz`);
    if (Date.now() - (statSync(file, { throwIfNoEntry: false })?.mtimeMs ?? 0) < 90 * DAY) return file;
    if (!suite) throw new Fail(501, `The desk does not know where ${name} keeps its packages.`);
    // From where this machine gets its packages, which may be a copy nearby.
    const said = (await run("apt-get", ["indextargets", "--format", "$(REPO_URI) $(SUITE)", "Created-By: Packages"]))
      .out;
    const near = new RegExp(`^(\\S+) ${suite}$`, "m").exec(said)?.[1];
    const far = ubuntu
      ? arch === "arm64"
        ? "http://ports.ubuntu.com/ubuntu-ports/"
        : "http://archive.ubuntu.com/ubuntu/"
      : "http://deb.debian.org/debian/";
    mkdirSync(dirname(file), { recursive: true });
    for (const base of new Set([near, far]))
      for (const part of base ? [ubuntu ? "" : "main/"] : []) {
        const url = `${base}dists/${suite}/${part}Contents-${arch}.gz`;
        const pick = `^usr/(include/|s?bin/|games/|lib/(${triple}/)?lib[^/]*\\.so[[:space:]])`;
        const r = await run(
          "bash",
          [
            "-c",
            'set -o pipefail; curl -fsSL "$1" | gzip -dc | grep -aE "$2" | gzip -c > "$3"',
            "bash",
            url,
            pick,
            file + ".new",
          ],
          "/",
          10 * 60_000,
        );
        if (!r.code) {
          renameSync(file + ".new", file);
          return file;
        }
        rmSync(file + ".new", { force: true });
      }
    throw new Fail(502, `The list of ${name}'s packages could not be fetched.`);
  }
  async find(what: string): Promise<{ package?: string; dir?: string }> {
    if (what.startsWith("=")) return { package: what.slice(1) };
    // It may be on this machine, in a folder that has to be named.
    if (!/^[-:]/.test(what))
      for (const d of readdirSync("/usr/include"))
        if (existsSync(join("/usr/include", d, what))) return { dir: join("/usr/include", d) };
    // What is wanted most is known. Everything else is looked up in the index of all packages, which has to be fetched once.
    const often = small[what] ?? libraryOf(what)?.package;
    if (often) return { package: often };
    const file = await this.index();
    const end = what.startsWith("-l") ? `/lib${what.slice(2)}.so` : `/${what.replace(/^:/, "")}`;
    const r = await run("bash", ["-c", 'gzip -dc "$1" | grep -aF -- "$2"', "bash", file, end]);
    const lines = r.out.split("\n").flatMap((l) => {
      const m = /^(.+?)\s+(\S+)$/.exec(l);
      return m ? [{ path: m[1], packages: m[2].split(",") }] : [];
    });
    const c = choose(what, lines);
    if (!c)
      throw new Fail(
        404,
        what.startsWith(":")
          ? `No package of ${this.system.name} has a program called ${what.slice(1)}.`
          : `No package of ${this.system.name} has ${what.startsWith("-l") ? `a library ${what.slice(2)}` : what}. It may be misspelled, or a file that belongs to the project.`,
      );
    return { package: c.package, ...(c.dir ? { dir: join(this.root, "usr/include", c.dir) } : {}) };
  }

  /* ── Getting it ──────────────────────────────────────────────────────── */

  /** One at a time. `what`: a header as a program names it, "-lname", or "-m32". */
  add(what: string): Promise<{ package?: string }> {
    const job = this.going.catch(() => {}).then(() => this.bring(what));
    this.going = job;
    return job;
  }
  private async bring(what: string) {
    if (!this.able) throw new Fail(501, "Only on Debian and Ubuntu can the desk fetch packages by itself.");
    this.look();
    const tell = (o: object) => this.app.emit("libs", { what, ...o });
    tell({ phase: "looking" });
    const { package: name, dir } = await this.find(what);
    const work = join(cache, "tools", `libs-${process.pid}`);
    try {
      if (name) {
        const names = await whole(name.split(","), async (n) => !(await run("apt-cache", ["show", n])).code);
        const asked = await run("apt-get", ["-qq", "--print-uris", "--no-install-recommends", "install", ...names]);
        if (asked.code)
          throw new Fail(
            502,
            /Unable to locate/.test(asked.err)
              ? `This machine's list of packages does not have ${/package (\S+)/.exec(asked.err)?.[1] ?? name}.`
              : `apt could not say what ${name} needs: ${asked.err.trim().split("\n")[0]}`,
          );
        // Newer versions of what is installed are not wanted, nor the third kind of C that nobody uses.
        const all = parcels(asked.out).filter((p) => !/x32/.test(p.name));
        const here = await run("dpkg-query", [
          "-W",
          "-f",
          "${Package} ${db:Status-Status}\\n",
          ...all.map((p) => p.name),
        ]);
        const installed = new Set([...here.out.matchAll(/^(\S+) installed$/gm)].map((m) => m[1]));
        const list = all.filter((p) => !installed.has(p.name) && !this.state.packages.includes(p.name));
        rmSync(work, { recursive: true, force: true });
        mkdirSync(join(work, "deb"), { recursive: true });
        if (list.length) {
          const total = list.reduce((n, p) => n + p.size, 0);
          await this.fetch(
            list.map((p) => p.name),
            join(work, "deb"),
            (got) => tell({ phase: "fetching", got, total }),
          );
          tell({ phase: "unpacking" });
          for (const f of readdirSync(join(work, "deb"))) {
            const r = await run("dpkg-deb", ["-x", join(work, "deb", f), join(work, "out")]);
            if (r.code) throw new Fail(502, `${f} could not be unpacked. ${r.err.trim().split("\n")[0]}`);
          }
          for (const f of readdirSync(join(work, "deb")))
            if (names.includes(f.split("_")[0])) this.learn((await run("dpkg-deb", ["-c", join(work, "deb", f)])).out);
          merge(join(work, "out"), this.root);
          mend(this.root);
        }
        this.state.packages = [...new Set([...this.state.packages, ...list.map((p) => p.name)])];
      }
      if (!/^[-:=]/.test(what) && !this.where(what) && !this.settle(what) && dir) this.state.dirs.push(dir);
      this.keep();
      tell({ phase: "ready" });
      return { package: name };
    } catch (e: any) {
      tell({ phase: "failed" });
      throw e instanceof Fail ? e : new Fail(502, `${what} could not be fetched. ${e.message}`);
    } finally {
      rmSync(work, { recursive: true, force: true });
    }
  }
  private fetch(names: string[], dir: string, told: (got: number) => void) {
    return new Promise<void>((done, no) => {
      const p = spawn("apt-get", ["-q", "download", ...names], {
        cwd: dir,
        stdio: ["ignore", "ignore", "pipe"],
        env: { ...process.env, LC_ALL: "C" },
      });
      let err = "";
      p.stderr.on("data", (d) => (err += d));
      const look = setInterval(() => {
        try {
          told(
            readdirSync(dir).reduce((n, f) => n + (statSync(join(dir, f), { throwIfNoEntry: false })?.size ?? 0), 0),
          );
        } catch {}
      }, 250);
      p.on("error", no);
      p.on("close", (code) => {
        clearInterval(look);
        if (!code) return done();
        const why = err
          .split("\n")
          .find((l) => l.startsWith("E:"))
          ?.slice(2)
          .trim();
        no(new Fail(502, `The packages could not be fetched. ${why ?? ""}`.trim()));
      });
    });
  }
  /** What a package brings: its headers by their first name, and the libraries that go with them. */
  private learn(content: string) {
    const paths = [...content.matchAll(/ \.(\/usr\/\S+)/g)].map((m) => m[1]);
    const libs = [
      ...new Set(paths.flatMap((p) => /\/usr\/lib\/(?:[\w-]+\/)?lib([\w+.-]+?)\.(?:so|a)$/.exec(p)?.[1] ?? [])),
    ];
    // A few belong to every program that uses the headers. Dozens are a collection, to choose from.
    const names = libs.filter((l) => !/main$|_test$|_g$|(^|_)test/i.test(l) || /^gtest|^gmock/.test(l));
    if (!names.length || names.length > 5) return;
    const flags = names.sort((a, b) => Number(/_main$/.test(b)) - Number(/_main$/.test(a))).map((l) => "-l" + l);
    for (const p of paths) {
      const h = /^\/usr\/include\/(?:[\w-]+-linux-gnu\/)?([^/]+)/.exec(p)?.[1];
      if (h && !h.endsWith("-linux-gnu")) this.state.links[h] = flags;
    }
  }
}

export default function (app: App) {
  const libs = new Libs(app);
  app.offer("libs", libs);
  app.route("GET", "/api/libs", () => ({ able: libs.able, admin: isAdmin() }));
  app.route("POST", "/api/libs/again", () => (libs.again(), { ok: true }));
  app.route("POST", "/api/libs/add", async (c) => {
    const { what } = await c.json();
    if (
      typeof what !== "string" ||
      !/^(-l[\w+.-]+|-m32(\+\+)?|=[a-z\d][a-z\d+.,-]+|:[\w+.-]+|[\w+.-]+(\/[\w+.-]+)*)$/.test(what) ||
      what.includes("..")
    )
      throw new Fail(400, "Say which header it is, as the program names it.");
    return libs.add(what);
  });
}
