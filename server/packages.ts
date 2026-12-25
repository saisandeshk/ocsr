// Packages that a program in JavaScript, Rust or Go names and that are not here yet: which they are, and how they come. Run and
// the editor both ask here, so they never disagree.
//
// In a project a package goes where the language keeps it: package.json, Cargo.toml, go.mod. A single file has no such place.
// For JavaScript its workspace becomes one, because Node looks nowhere else. For Rust and Go the desk keeps a project of its own,
// <cache>/packages, and builds the file with what is in there: nothing is added beside the file, and it stays a single file.
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { isBuiltin } from "node:module";
import { basename, dirname, join, relative } from "node:path";
import { langOf } from "../shared/syntax.ts";
import type { App } from "./app.ts";
import { cache } from "./config.ts";
import { Fail, inside } from "./http.ts";
import { tool } from "./modules/run/guard.ts";
import type { Workspaces } from "./modules/workspaces.ts";
import type { Pythons } from "./python.ts";
import { onFirstRun, ran } from "./ran.ts";
import { searchPath, which, type Tools } from "./tools.ts";

export type Kind = "node" | "rust" | "go";
const kinds: Record<string, Kind> = {
  javascript: "node",
  typescript: "node",
  jsx: "node",
  tsx: "node",
  rust: "rust",
  go: "go",
};
export const kindOf = (path: string): Kind | undefined => kinds[langOf(path)];

/** Packages that come with one click. Any other name may be a slip of the finger, or worse: installing one runs what is in it. */
const NODE = new Set(
  "express koa fastify hono lodash lodash-es underscore ramda react react-dom react-router react-router-dom next preact vue svelte solid-js redux @reduxjs/toolkit react-redux zustand jotai mobx immer rxjs axios node-fetch undici got ky zod yup joi ajv valibot three @react-three/fiber @react-three/drei d3 chart.js echarts p5 pixi.js matter-js gsap framer-motion ws socket.io socket.io-client cors helmet morgan body-parser cookie-parser express-session multer compression dotenv jsonwebtoken bcrypt bcryptjs passport uuid nanoid date-fns dayjs moment luxon chalk commander yargs inquirer ora figlet boxen cli-table3 debug winston pino mongoose mongodb pg mysql2 sqlite3 better-sqlite3 redis ioredis knex sequelize typeorm prisma @prisma/client drizzle-orm graphql @apollo/server @apollo/client @trpc/server @trpc/client cheerio puppeteer playwright jsdom marked markdown-it highlight.js prismjs sharp jimp csv-parse csv-parser papaparse xlsx yaml js-yaml xml2js fs-extra glob globby rimraf mkdirp chokidar execa semver ms bn.js big.js decimal.js mathjs simple-statistics ml-matrix @tensorflow/tfjs openai @anthropic-ai/sdk langchain jest vitest mocha chai sinon supertest typescript tsx ts-node esbuild vite webpack rollup parcel eslint prettier nodemon concurrently tailwindcss postcss autoprefixer sass styled-components @emotion/react clsx classnames async bluebird p-limit eventemitter3 fp-ts effect ts-pattern type-fest tslib reflect-metadata inversify nodemailer node-cron bullmq prompt-sync readline-sync".split(
    " ",
  ),
);
/** The same for Rust, by the name a program uses: what cargo is told to add. After "=" the features nearly everyone wants, as
 *  serde's own page begins with `derive`. After ":" a version: rand 0.9 knows the names that the Book and most pages use beside
 *  its own, and 0.10 has taken `random_range` out of `Rng`, where all of them look for it. */
const RUST = new Map(
  "rand:0.9 rand_chacha:0.9 rand_distr:0.5 serde=derive serde_json tokio=full tokio-stream futures clap=derive anyhow thiserror regex chrono time itertools rayon crossbeam parking_lot dashmap reqwest=blocking,json ureq hyper axum actix-web tower warp rocket log env_logger tracing tracing-subscriber uuid=v4 bytes once_cell lazy_static num num-bigint num-traits num-complex num_cpus ndarray nalgebra glam rust_decimal ordered-float petgraph indexmap smallvec arrayvec bitflags bitvec bytemuck byteorder memchr memmap2 libc nix=fs,process,signal csv toml serde_yaml bincode postcard base64 hex sha2 md5 blake3 url semver walkdir tempfile glob dirs colored crossterm ratatui indicatif rusqlite=bundled sqlx diesel redis mio socket2 async-trait pin-project criterion proptest quickcheck approx image plotters nom pest logos either derive_more=full strum=derive syn=full quote proc-macro2 macroquad bevy winit wgpu ahash fxhash rustc-hash string-interner textwrap unicode-segmentation"
    .split(" ")
    .map((x) => {
      const [, name, version, features] = /^([\w-]+)(?::([\d.]+))?(?:=(.+))?$/.exec(x)!;
      return [
        name.replaceAll("-", "_"),
        [version ? `${name}@${version}` : name, ...(features ? ["--features", features] : [])],
      ];
    }),
);
/** Of Go: what an import line says. */
const GO =
  "github.com/gin-gonic/gin github.com/labstack/echo/v4 github.com/gofiber/fiber/v2 github.com/go-chi/chi/v5 github.com/gorilla/mux github.com/gorilla/websocket github.com/julienschmidt/httprouter github.com/spf13/cobra github.com/spf13/viper github.com/spf13/pflag github.com/urfave/cli/v2 gorm.io/gorm gorm.io/driver/sqlite gorm.io/driver/postgres gorm.io/driver/mysql github.com/jmoiron/sqlx github.com/go-sql-driver/mysql github.com/lib/pq github.com/jackc/pgx/v5 github.com/mattn/go-sqlite3 modernc.org/sqlite github.com/redis/go-redis/v9 go.mongodb.org/mongo-driver/mongo go.etcd.io/bbolt github.com/google/uuid github.com/google/go-cmp/cmp github.com/stretchr/testify/assert github.com/stretchr/testify/require github.com/stretchr/testify/mock github.com/sirupsen/logrus go.uber.org/zap github.com/rs/zerolog github.com/joho/godotenv github.com/golang-jwt/jwt/v5 github.com/charmbracelet/bubbletea github.com/charmbracelet/lipgloss github.com/fatih/color github.com/schollz/progressbar/v3 github.com/olekukonko/tablewriter golang.org/x/sync/errgroup golang.org/x/sync/semaphore golang.org/x/crypto/bcrypt golang.org/x/net/html golang.org/x/net/websocket golang.org/x/text/language golang.org/x/term golang.org/x/time/rate golang.org/x/exp/constraints golang.org/x/image/draw gonum.org/v1/gonum/mat gonum.org/v1/gonum/stat gonum.org/v1/plot github.com/hajimehoshi/ebiten/v2 github.com/PuerkitoBio/goquery github.com/gocolly/colly/v2 google.golang.org/grpc google.golang.org/protobuf/proto github.com/segmentio/kafka-go github.com/nats-io/nats.go github.com/samber/lo github.com/shopspring/decimal github.com/tidwall/gjson github.com/robfig/cron/v3 github.com/prometheus/client_golang/prometheus gopkg.in/yaml.v3 github.com/BurntSushi/toml github.com/fsnotify/fsnotify github.com/pkg/errors".split(
    " ",
  );

const read = (f: string) => {
  try {
    return readFileSync(f, "utf8");
  } catch {
    return "";
  }
};
const json = (f: string): any => {
  try {
    return JSON.parse(read(f)) ?? {};
  } catch {
    return {}; // not there, or being written
  }
};
/** Writes only what is different: a build that sees a new date begins anew. */
const put = (f: string, text: string) => {
  if (read(f) === text) return;
  mkdirSync(dirname(f), { recursive: true });
  writeFileSync(f, text);
};
const plain = (said: string) => said.replace(/\x1b\[[\d;]*m/g, "");
const list = (names: string[]) =>
  names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
/** The nearest folder above a file, up to `top`, that has one of these files in it. */
export function above(file: string, top: string, ...names: string[]) {
  for (let d = dirname(file); d === top || d.startsWith(top + "/"); d = dirname(d))
    if (names.some((n) => existsSync(join(d, n)))) return d;
}

/* ── What is missing ─────────────────────────────────────────────────────── */

/** "lodash/fp" is a part of lodash, "@scope/name/part" one of @scope/name. Nothing for what cannot be the name of a package: many
 *  projects write "@/parts" and "~/parts" for folders of their own, and what is given back here may end up in a command. */
const whole = (name: string) => /^(@[a-z\d][\w.-]*\/)?[a-z\d][\w.-]*(?=$|\/)/i.exec(name)?.[0] ?? "";
const lost: Record<Kind, RegExp> = {
  node: /Cannot find (?:package|module) '([^'./][^']*)'(?: imported from|\r?\nRequire stack)/g,
  rust: /(?:unresolved module or unlinked crate|can't find crate for|cannot find module or crate|wanted to use a crate named) `(\w+)`/g,
  go: /(?:no required module provides package|cannot find package|cannot find module providing package|go\.sum entry for module providing package) "?([\w-]+\.[\w.-]+\/[\w./~-]+)/g,
};
/** The packages a tool says it did not find. A file of the project that is not there is none, nor is a part of the language. */
export const lacking = (kind: Kind, said: string) => [
  ...new Set(
    [...plain(said).matchAll(lost[kind])]
      .map((m) => (kind === "node" ? whole(m[1]) : m[1].replace(/[.;:]+$/, "")))
      .filter((n) => n && (kind !== "node" || !isBuiltin(n))),
  ),
];
/** The packages that a file in JavaScript or TypeScript imports, and where each is named. Types alone are gone before the program
 *  runs. */
export function imports(text: string) {
  const out: { name: string; at: number; end: number }[] = [];
  const bare = text.replace(/\/\*[^]*?\*\/|(?<=^|[\s;{}(),])\/\/.*/g, (m) => m.replace(/[^\n]/g, " "));
  for (const m of bare.matchAll(
    /(?:^|[;\n])[ \t]*(import|export)\b(?!\s*\()(?:([^"'`;()]*?)\bfrom)?\s*(["'])([^"'\n]+)\3|\b(?:require|import)\(\s*(["'])([^"'\n]+)\5\s*\)/g,
  )) {
    if (/^\s*type\b(?!\s*(,|from\b))/.test(m[2] ?? "") || (m[1] === "export" && m[2] === undefined)) continue;
    const said = m[4] ?? m[6];
    const name = whole(said);
    if (!name || isBuiltin(said)) continue;
    const at = m.index + m[0].lastIndexOf(said);
    out.push({ name, at, end: at + name.length });
  }
  return out;
}
/** Where Node finds a package from a file: in its folder, or in one above it. */
export function here(name: string, file: string): string | undefined {
  for (let d = dirname(file); ; d = dirname(d)) {
    const at = join(d, "node_modules", name);
    if (existsSync(at)) return at;
    if (d === dirname(d)) return;
  }
}
/** What the project of a file says of itself. */
export const about = (file: string, top: string) => json(join(above(file, top, "package.json") ?? top, "package.json"));
/** The packages that a project lists. */
export const listed = (file: string, top: string) => {
  const { dependencies, devDependencies } = about(file, top);
  return Object.keys({ ...dependencies, ...devDependencies });
};
/** Files in which someone gives names a meaning of their own, and how one sees that. */
const meanings: [string, RegExp][] = [
  ["tsconfig.json", /"(paths|baseUrl)"\s*:/],
  ["jsconfig.json", /"(paths|baseUrl)"\s*:/],
  ["vite.config.ts", /\balias\b/],
  ["vite.config.js", /\balias\b/],
  ["webpack.config.js", /\balias\b/],
  [".pnp.cjs", /^/],
];
/** The packages a file imports and Node will not find. */
export function missing(text: string, file: string, top: string) {
  const all = imports(text);
  if (!all.length) return [];
  const known = meanings.some(([f, sign]) => {
    const at = above(file, top, f);
    return at && sign.test(read(join(at, f)));
  });
  const own = about(file, top).name;
  return known ? [] : all.filter((i) => i.name !== own && !here(i.name, file));
}

/* ── The desk's own projects for single files ────────────────────────────── */

export const kept = (kind: Kind) => join(cache, "packages", kind);
/** The packages in the one for Rust: as a program writes them, as they are called, and as the project lists them. */
const crates = () => {
  const [, after = ""] = read(join(kept("rust"), "Cargo.toml")).split("[dependencies]\n");
  return [...after.split(/^\[/m)[0].matchAll(/^([\w-]+)\s*=.+$/gm)].map((m) => ({
    name: m[1].replaceAll("-", "_"),
    package: m[1],
    line: m[0],
  }));
};
/** The crates that a single file can have at once. */
export const fetched = () => crates().map((c) => c.name);
/** Where a program in Rust names a crate. A module of its own, or one of `std` or `tokio`, may be called the same. */
function named(name: string, text: string) {
  if (!text.includes(name)) return -1;
  if (new RegExp(`\\bmod\\s+${name}\\b|\\buse\\s+\\w+\\s*::[^;]*\\b${name}\\b(?!\\s*::)`).test(text)) return -1;
  // What stands in the braces of `use nom::{bytes::complete}` is nom's.
  const tops = text.replace(/(?<=\buse\s+\w+\s*::)[^;]*/g, (x) => x.replace(/[^\n]/g, " "));
  return tops.search(new RegExp(`(?<![\\w:])${name}\\s*::|(?<=\\b(use|extern\\s+crate)\\s+)${name}\\b`));
}
const uses = (text: string) => crates().filter(({ name }) => named(name, text) >= 0);
/** The crates that a file names and its project does not list, by the text alone, with the place of each: cargo is not asked before the
 *  reader has run something there. Only well-known ones, any other name may be something of the project's. */
export function unlisted(text: string, file: string, top: string) {
  const at = above(file, top, "Cargo.toml");
  if (!at) return [];
  const toml = read(join(at, "Cargo.toml"));
  const bare = text.replace(/'\\?.'|\/\/.*|\/\*[^]*?\*\/|"(?:[^"\\]|\\[^])*"/g, (x) => x.replace(/[^\n]/g, " "));
  return [...RUST.keys()].flatMap((name) => {
    if (new RegExp(`\\b${name.replaceAll("_", "[-_]")}\\b`).test(toml)) return [];
    const from = named(name, bare);
    const own = () =>
      [dirname(file), join(at, "src")].some((d) => [name, name + ".rs"].some((f) => existsSync(join(d, f))));
    return from < 0 || own() ? [] : [{ name, from }];
  });
}
/** A program's text with that of its modules. */
function parts(file: string, seen = new Set<string>()): string {
  if (seen.has(file)) return "";
  seen.add(file);
  const text = read(file);
  const at = /^(main|lib|mod)\.rs$/.test(basename(file)) ? [dirname(file)] : [file.slice(0, -3), dirname(file)];
  const own = [...text.matchAll(/^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*;/gm)].flatMap((m) =>
    at.flatMap((d) => [join(d, m[1] + ".rs"), join(d, m[1], "mod.rs")]).filter((f) => existsSync(f)),
  );
  return text + own.map((f) => parts(f, seen)).join("\n");
}
/** The project behind a single file in Rust that uses packages the desk keeps, for the editor, which reads projects only: its
 *  Cargo.toml, written when it is asked for. Nothing for a file that uses none. `text`: the file as it is in the editor. */
export function lent(file: string, text = read(file)): string | undefined {
  const used = uses(text + parts(file));
  if (!used.length) return;
  const dir = join(kept("rust"), "programs", createHash("sha256").update(file).digest("hex").slice(0, 16));
  const name = basename(file, ".rs").replace(/\W/g, "_");
  // Cargo keeps some names for itself, and a name begins with a letter.
  const taken = !/^[a-z_]\w*$/i.test(name) || /^(build|deps|examples|incremental|test|core|std|alloc)$/.test(name);
  const own = taken || used.some((c) => c.name === name) ? `program_${name}` : name;
  const lock = join(dir, "Cargo.lock");
  const at = join(dir, "Cargo.toml");
  const now = `[package]
name = "${own}"
version = "0.0.0"
edition = "2024"
publish = false

${/\bfn\s+main\b/.test(text) ? "[[bin]]" : "[lib]"}
name = "${own}"
path = ${JSON.stringify(file)}

[workspace]

[dependencies]
${used.map((c) => c.line).join("\n")}
`;
  if (read(at) !== now || !existsSync(lock)) {
    put(at, now);
    // The versions are settled where all of them are kept, so that this needs no network.
    if (existsSync(join(kept("rust"), "Cargo.lock"))) copyFileSync(join(kept("rust"), "Cargo.lock"), lock);
  }
  return at;
}
/** Where the packages for single files in Rust are built: what one has needed is ready for the next. */
export const workshop = join(kept("rust"), "target");
/** What makes Go look into the desk's own project, for a file that has none. */
export function goWork(file: string, top: string): Record<string, string> {
  const at = join(kept("go"), "go.work");
  return existsSync(at) && !above(file, top, "go.mod", "go.work") ? { GOWORK: at } : {};
}
/** What decides which packages a program in Go is built with. */
export function goSum(file: string, top: string) {
  const at = above(file, top, "go.mod") ?? kept("go");
  return read(join(at, "go.mod")) + read(join(at, "go.sum"));
}

/* ── Getting them ────────────────────────────────────────────────────────── */

/** Files with lines that the desk keeps for a workspace. Nothing that is unpacked or cloned gets in there (ran.ts). */
const noted = (top: string, what: "made" | "left") => {
  const at = join(top, ".ocsr", what);
  const all = () => read(at).split("\n").filter(Boolean);
  return { all, add: (dir: string) => put(at, [...new Set([...all(), dir])].join("\n") + "\n") };
};
/** What came with somebody's project is not started before the reader has run something there. One that began here is the reader's. */
const strange = (dir: string, top: string) => !ran(top) && !noted(top, "made").all().includes(dir);
const later = (what: string) =>
  new Fail(
    409,
    `${what} can start programs that came with this project. Run something here first, then packages come with a click.`,
  );

/** Who looks after a project's packages, by the file that one leaves. */
const keepers: [string, string][] = [
  ["pnpm-lock.yaml", "pnpm"],
  ["yarn.lock", "yarn"],
  ["bun.lock", "bun"],
];
const keeper = (dir: string) => keepers.find(([f]) => existsSync(join(dir, f)))?.[1] ?? "npm";
/** Whether one click is enough. What a project itself asks for always comes; Go runs nothing when it fetches. */
export const offered = (kind: Kind, name: string, file: string, top: string) =>
  kind === "go" ||
  (kind === "rust" ? RUST.has(name) : NODE.has(name) || name.startsWith("@types/") || listed(file, top).includes(name));
/** The packages of a language that the desk knows by name. */
export const popular = (kind: Kind): string[] =>
  kind === "node" ? [...NODE] : kind === "rust" ? [...RUST.keys()] : GO;
/** For one that it does not know: what one types in the workspace to get it. */
export function byHand(name: string, file: string, top: string) {
  const at = above(file, top, "package.json") ?? top;
  const by = keeper(at);
  const line = `${by} ${by === "npm" ? "install" : "add"} ${name}`;
  return at === top ? line : `(cd '${relative(top, at).replaceAll("'", "'\\''")}' && ${line})`;
}
/** What went wrong, in a sentence, out of the pages that npm, cargo and go write about it. */
function why(said: string, names: string[]) {
  const text = plain(said);
  if (
    /ENOTFOUND|EAI_AGAIN|ENETUNREACH|ECONNREFUSED|ETIMEDOUT|could not resolve host|no such host|dial tcp|network is unreachable|failed to download from/i.test(
      text,
    )
  )
    return "This machine cannot reach the internet.";
  if (/ENOSPC|no space left/i.test(text)) return "The disk is full.";
  if (
    /could not be found in registry index|the crate `[^`]+` could not be found|\bE404\b|404 Not Found|repository not found|unrecognized import path|not found: module/i.test(
      text,
    )
  )
    return `There is no package called ${list(names)}. Look at how it is spelled.`;
  const line = text
    .split("\n")
    .find((l) => /^(npm error (?!code|A complete)|error(\[\w+\])?: |go: (?!downloading))/.test(l));
  return (line ?? text.trim().split("\n").at(-1)!).replace(/^(npm error|error(\[\w+\])?:|go:) */, "");
}

export class Packages {
  private app: App;
  private going = new Map<Kind, Promise<void>>();
  private made = new Map<string, string[]>();
  constructor(app: App) {
    this.app = app;
  }
  private get tools() {
    return this.app.use<Tools>("tools");
  }
  /** What a run says of packages it did not find: one, and the others that come with the same click. A name in Rust that the
   *  desk does not know may as well be a module of one's own. */
  want(kind: Kind, said: string, file: string, top: string): { missing?: string; more?: string[]; install?: string } {
    const all = lacking(kind, said);
    // Node stops at the first it does not find. The file says what comes after it.
    if (kind === "node" && all.length)
      for (const i of missing(read(file), file, top)) if (!all.includes(i.name)) all.push(i.name);
    const [first, ...more] = all.filter((n) => offered(kind, n, file, top));
    if (first) return { missing: first, ...(more.length ? { more } : {}) };
    return all.length && kind === "node" ? { missing: all[0], install: byHand(all[0], file, top) } : {};
  }

  /** Gets packages for a file: into its project, or, for a single file in Rust or Go, into the desk's own. In each
   *  language one after the other. */
  add(names: string[], file: string, top: string): Promise<void> {
    const kind = kindOf(file);
    if (!kind) throw new Fail(400, `${basename(file)} is in no language that the desk gets packages for.`);
    for (const n of names)
      if (!offered(kind, n, file, top))
        throw new Fail(400, `${n} is not a package the desk knows. If it is one, add it in a terminal.`);
    const job = (this.going.get(kind) ?? Promise.resolve())
      .catch(() => {})
      .then(async () => {
        const paths = await this[kind](names, file, top).catch((e) => {
          throw e instanceof Fail ? e : new Fail(502, `${list(names)} could not be fetched. ${why(e.message, names)}`);
        });
        this.app.emit("packages", { kind, paths });
      });
    this.going.set(kind, job);
    return job;
  }
  private run(cmd: string, args: string[], cwd: string, env: Record<string, string> = {}) {
    return this.tools.run(cmd, args, { cwd, env, ms: 10 * 60_000, all: true });
  }
  private async node(names: string[], file: string, top: string) {
    const root = above(file, top, "package.json") ?? top;
    const by = keeper(root);
    const near = join(dirname(process.execPath), by);
    const cmd = existsSync(near) ? near : which(by);
    if (!cmd) throw new Fail(501, `This needs ${by}, which is not on this machine.`);
    const begins =
      by === "npm" &&
      !["package.json", "package-lock.json", ".npmrc", "node_modules"].some((f) => existsSync(join(root, f)));
    const wary = !begins && strange(root, top);
    if (wary && by !== "npm") throw later(by);
    const env = {
      ...(wary ? { npm_config_git: "git" } : {}), // its .npmrc could name another program for that
      PATH: [dirname(process.execPath), ...searchPath].join(":"),
      npm_config_cache: join(cache, "npm"),
      // It tries three times, and of itself lets more than a minute go by before it says that there is no network.
      npm_config_fetch_retry_mintimeout: "1000",
      npm_config_fetch_retry_maxtimeout: "3000",
    };
    // A project that lists them is one whose packages have not been fetched yet.
    const all = names.every((n) => listed(file, top).includes(n));
    const args =
      by === "npm"
        ? ["install", "--no-audit", "--no-fund", "--prefix", root, ...(all ? [] : names)]
        : all
          ? ["install"]
          : ["add", ...names];
    if (!all && names.every((n) => n.startsWith("@types/"))) args.push("-D");
    if (wary) args.push("--ignore-scripts");
    await this.run(cmd, args, root, env);
    if (begins) noted(top, "made").add(root);
    if (wary) noted(top, "left").add(root);
    return names.map((n) => join(root, "node_modules", n));
  }
  /** The scripts that were left out when packages came. Some build with them what they need. */
  makeUp(top: string) {
    for (const root of noted(top, "left").all()) {
      const npm = join(dirname(process.execPath), "npm");
      const env = { PATH: [dirname(process.execPath), ...searchPath].join(":"), npm_config_cache: join(cache, "npm") };
      const job = (this.going.get("node") ?? Promise.resolve())
        .catch(() => {})
        .then(() => this.run(existsSync(npm) ? npm : "npm", ["rebuild", "--prefix", root], root, env))
        .then(() => this.app.emit("packages", { kind: "node", paths: [join(root, "node_modules")] }))
        .catch((e) => console.error("The scripts of packages did not run:", e.message));
      this.going.set("node", job);
    }
  }
  /** cargo, which stands beside the compiler, and finds it there. */
  private async cargo() {
    const bin = dirname((await this.tools.ensure("rust")).path);
    return { cargo: join(bin, "cargo"), env: { PATH: [bin, ...searchPath].join(":") } };
  }
  private async rust(names: string[], file: string, top: string) {
    const { cargo, env } = await this.cargo();
    const project = above(file, top, "Cargo.toml");
    const dir = project ?? kept("rust");
    // cargo starts the compiler, and a project can name a program of its own for it. That is only read by who stands in its folder.
    const from = project && !ran(top) ? cache : dir;
    const at = join(dir, "Cargo.toml");
    if (!project && !existsSync(at)) {
      put(join(dir, "lib.rs"), "");
      put(
        at,
        '[package]\nname = "kept"\nversion = "0.0.0"\nedition = "2024"\n\n[lib]\npath = "lib.rs"\n\n[workspace]\n',
      );
    }
    const before = read(at);
    try {
      for (const n of names) await this.run(cargo, ["add", "--manifest-path", at, ...RUST.get(n)!], from, env);
      if (project) await this.run(cargo, ["fetch", "--manifest-path", at], from, env);
      else await this.externs(names.map((n) => `use ${n};`).join("\n"));
    } catch (e) {
      put(at, before); // One that cannot be had, or built, would stand in the way of all the others.
      throw e;
    }
    return [at];
  }
  /** What rustc is told so that a program without a project finds the packages it uses, which are built if they are not yet:
   *  `--extern` for each, and where those are that they use in turn. `fast`: built to run fast, for a program that is. */
  async externs(text: string, fast = false, signal?: AbortSignal): Promise<string[]> {
    const used = uses(text);
    if (!used.length) return [];
    const dir = kept("rust");
    const lock = read(join(dir, "Cargo.lock"));
    const { cargo, env } = await this.cargo();
    const key = [cargo, fast, lock, ...used.map((c) => c.line)].join("\n");
    const known = this.made.get(key);
    if (known?.every((a) => !/^\w+=/.test(a) || existsSync(a.slice(a.indexOf("=") + 1)))) return known;
    // Two versions of a package may be there, one of them for another package. The lock says which is ours: "rand 0.9.5".
    const own = /name = "kept"\n[^[]*?dependencies = \[([^\]]*)\]/.exec(lock)?.[1] ?? "";
    const spec = used.map(({ package: p }) => {
      const version = new RegExp(`"${p} ([^" ]+)`).exec(own)?.[1];
      return version ? `${p}@${version}` : p;
    });
    const r = await tool(
      cargo,
      [
        ...["build", "--manifest-path", join(dir, "Cargo.toml"), "--message-format=json"],
        ...(fast ? ["--release"] : []),
        ...spec.flatMap((p) => ["-p", p]),
      ],
      { cwd: dir, env: { ...env, CARGO_TARGET_DIR: workshop }, signal },
    );
    const names = used.map((c) => c.name);
    if (r.code) throw new Fail(502, `${list(names)} could not be built. ${why(r.err, names)}`);
    const said = r.out.split("\n").flatMap((l) => (l.startsWith("{") ? [JSON.parse(l)] : []));
    const built = said.filter(
      (m) => m.reason === "compiler-artifact" && /^(lib|rlib|dylib|proc-macro)$/.test(m.target.kind[0]),
    );
    // The last is the one named after this very build. Those before it are copies for people.
    const place = (m: any): string => m.filenames.at(-1).replace(/\.rmeta$/, ".rlib");
    const flags = [
      ...used.flatMap((c, i) => {
        const m = built.find(
          (m) => m.target.name === c.name && (!spec[i].includes("@") || m.package_id.endsWith(spec[i])),
        );
        return m ? ["--extern", `${c.name}=${place(m)}`] : [];
      }),
      ...new Set(built.map((m) => `-Ldependency=${dirname(place(m))}`)),
      ...said.flatMap((m) => (m.reason === "build-script-executed" ? m.linked_paths.map((p: string) => `-L${p}`) : [])),
    ];
    this.made.set(key, flags);
    return flags;
  }
  /** The same for a file with its modules. */
  externsOf(file: string, fast?: boolean, signal?: AbortSignal) {
    return this.externs(parts(file), fast, signal);
  }
  private async go(names: string[], file: string, top: string) {
    const go = (await this.tools.ensure("go")).path;
    const project = above(file, top, "go.mod");
    const at = project ?? kept("go");
    const mod = join(at, "go.mod");
    if (!existsSync(mod)) {
      const version = /go(\d+\.\d+)/.exec(await this.run(go, ["version"], cache))![1];
      put(mod, `module ocsr.local/kept\n\ngo ${version}\n`);
    }
    await this.run(go, ["get", ...names], at, { GOFLAGS: "", ...(project ? {} : { GOWORK: "off" }) });
    // A package may ask for a newer language, and then the two have to say the same.
    if (!project) put(join(at, "go.work"), `${/^go .+$/m.exec(read(mod))![0]}\n\nuse .\n`);
    return [mod];
  }
}

export default function (app: App) {
  const all = new Packages(app);
  app.offer("packages", all);
  onFirstRun((dir) => all.makeUp(dir));
  app.route("POST", "/api/packages/add", async (c) => {
    const { names, workspace, path } = await c.json();
    if (
      !Array.isArray(names) ||
      !names.length ||
      names.length > 20 ||
      names.some((n) => typeof n !== "string" || !/^@?[a-z\d][\w./~-]*$/i.test(n) || n.includes(".."))
    )
      throw new Fail(400, "Say which packages.");
    const dir = app.use<Workspaces>("workspaces").dir(String(workspace));
    const file = inside(dir, String(path));
    if (/\.(pyi?|ipynb)$/i.test(file)) await app.use<Pythons>("pythons").add(names, file, dir);
    else await all.add(names, file, dir);
    return { ok: true };
  });
}
