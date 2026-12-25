// Where things live, and the settings that make this copy yours.
//
//   ~/ocsr          everything personal: workspaces, library, progress. Move this folder and your desk moves with it.
//   ~/.cache/ocsr   tools, clones and indexes. Safe to delete; it is built again when needed.
import { randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";

export const root = resolve(import.meta.dirname, "..");
export const home = resolve(process.env.OCSR_HOME || join(homedir(), "ocsr"));
export const cache = resolve(
  process.env.OCSR_CACHE || join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "ocsr"),
);
export const version: string = JSON.parse(readFileSync(join(root, "package.json"), "utf8")).version;

export type SourceRepo = { repo: string; ref?: string; path?: string };
export type Config = {
  port: number;
  /** The private key that opens this desk. Anyone who has it can run code as you. */
  key: string;
  /** Where course material comes from. A `path` on this machine wins over cloning `repo`. */
  sources: Record<string, Partial<SourceRepo>>;
  /** Folders whose PDFs appear in the library. */
  books: string[];
  /** What to call this machine, instead of its hostname. */
  name?: string;
  /** How a laptop reaches this machine, "you@host" or "you@host:2222", when ./ocsr guesses it wrong. */
  address?: string;
  /** "later" fetches compilers' helpers only when they are first needed, not those for C and Python right after the first start. */
  fetch?: "later";
  /** A program of your own that answers questions: it reads the question and writes the answer, both as plain text. */
  ask?: { command: string | string[] };
};

export const expand = (p: string) => resolve(p.replace(/^~(?=\/|$)/, homedir()));
const file = join(home, "config.json");

export function loadConfig(): Config {
  for (const d of [home, join(home, "workspaces"), join(home, "library"), cache])
    mkdirSync(d, { recursive: true, mode: 0o700 });
  let saved: Partial<Config> = {};
  try {
    if (existsSync(file)) saved = JSON.parse(readFileSync(file, "utf8"));
  } catch (e: any) {
    console.error(`${file} is not valid JSON (${e.message}). Correct it, or delete it to start with a new key.`);
    process.exit(1);
  }
  const config: Config = { port: 4747, key: randomBytes(24).toString("base64url"), sources: {}, books: [], ...saved };
  if (process.env.OCSR_PORT) config.port = Number(process.env.OCSR_PORT);
  if (!saved.key) saveConfig(config);
  return config;
}

export function saveConfig(config: Config) {
  writeFileSync(file + ".new", JSON.stringify(config, null, 2) + "\n", { mode: 0o600 });
  renameSync(file + ".new", file);
}
