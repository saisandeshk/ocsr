// What the machine sends to the laptop: the helper, the scripts and the icon, so that the two always fit. It comes through the
// tunnel, is unpacked into `next`, and takes its place when no window is open on what it replaces.
import { closeSync, existsSync, lstatSync, openSync, readlinkSync, renameSync, rmSync } from "node:fs";
import { mkdir, rename, rm, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { promisify } from "node:util";
import { gunzip } from "node:zlib";
import { get, read, save } from "./folder.js";

/** Asks the machine for what this laptop does not have yet. True when there is something new to `settle`. */
export async function bring(/** @type {string} */ dir, /** @type {string} */ origin, /** @type {string} */ key) {
  const version = (/** @type {string} */ at) => read(join(dir, at, "version")).trim(),
    r = await fetch(`${origin}/api/system/laptop?have=${encodeURIComponent(version("next") || version("."))}`, {
      headers: { Authorization: "Bearer " + key },
      signal: AbortSignal.timeout(60_000),
    });
  if (r.status !== 200) return void (await r.body?.cancel());
  const files = untar(await promisify(gunzip)(await r.arrayBuffer(), { maxOutputLength: 64 << 20 })),
    now = files.get("version")?.toString().trim();
  if (!now || now === version(".")) return;
  const fresh = join(dir, "next.new");
  await rm(fresh, { recursive: true, force: true });
  for (const [name, data] of files) {
    await mkdir(dirname(join(fresh, name)), { recursive: true });
    await writeFile(join(fresh, name), data, { mode: name.endsWith(".sh") ? 0o700 : 0o600 });
  }
  await rm(join(dir, "next"), { recursive: true, force: true });
  await rename(fresh, join(dir, "next"));
  return true;
}

/** The files of a tar, by name. Only plain names below the folder count: anything else in it is not from us. */
export function untar(/** @type {Buffer} */ tar) {
  /** @type {Map<string, Buffer>} */
  const files = new Map();
  let long = "";
  for (let at = 0; at + 512 <= tar.length;) {
    const head = tar.subarray(at, at + 512),
      word = (/** @type {number} */ from, /** @type {number} */ n) =>
        head.toString("utf8", from, from + n).replace(/\0[^]*$/, ""),
      size = parseInt(word(124, 12), 8) || 0,
      kind = word(156, 1) || "0",
      data = tar.subarray(at + 512, at + 512 + size);
    if (!head[0]) break;
    const sum = head.reduce((n, b, i) => n + (i >= 148 && i < 156 ? 32 : b), 0);
    if (sum !== parseInt(word(148, 8), 8) || data.length < size) throw new Error("What the machine sent is damaged");
    at += 512 + Math.ceil(size / 512) * 512;
    if (kind === "L") {
      long = data.toString().replace(/\0+$/, "");
      continue;
    }
    const prefix = word(257, 5) === "ustar" && word(263, 2) === "00" ? word(345, 155) : "",
      name = (long || (prefix && prefix + "/") + word(0, 100)).replace(/^\.\//, "");
    long = "";
    if (kind !== "0") continue; // folders come with their files; there are no links in it
    if (!/^[\w-]+(\.[\w-]+)*(\/[\w-]+(\.[\w-]+)*){0,6}$/.test(name))
      throw new Error("A name that is not ours: " + name);
    files.set(name, data);
  }
  return files;
}

/** Puts what has come in its place. Never under an open window: its page and its extension must be of one kind. */
export function settle(/** @type {string} */ dir) {
  const next = join(dir, "next"),
    old = join(dir, "helper.old");
  if (!existsSync(join(next, "version")) || busy(join(dir, "profile"))) return false;
  try {
    if (existsSync(join(next, "helper"))) {
      rmSync(old, { recursive: true, force: true });
      if (existsSync(join(dir, "helper"))) renameSync(join(dir, "helper"), old);
      try {
        renameSync(join(next, "helper"), join(dir, "helper"));
      } catch (e) {
        if (existsSync(old)) renameSync(old, join(dir, "helper"));
        throw e;
      }
      rmSync(old, { recursive: true, force: true });
    }
    // The version comes last: until then all this would be done again.
    for (const f of ["helper-id", "ocsr.sh", "ocsr.ps1", "ocsr.png", "ocsr.ico", "version"])
      if (existsSync(join(next, f))) renameSync(join(next, f), join(dir, f));
    rmSync(next, { recursive: true, force: true });
  } catch {
    return false; // a program holds one of the files; the next start tries again
  }
  const file = join(dir, "machines", get(join(dir, "settings"), "use") || "-");
  configure(dir, get(file, "local") || get(file, "port"), get(file, "key"));
  return true;
}
/** Is a browser of ours running on this profile? */
function busy(/** @type {string} */ profile) {
  try {
    if (process.platform === "win32") {
      if (!existsSync(join(profile, "lockfile"))) return false;
      closeSync(openSync(join(profile, "lockfile"), "r+")); // it lets nobody else have it
      return false;
    }
    if (!lstatSync(join(profile, "SingletonLock"), { throwIfNoEntry: false })) return false;
    process.kill(Number(readlinkSync(join(profile, "SingletonLock")).split("-").pop()), 0);
    return true;
  } catch {
    return process.platform === "win32";
  }
}

/** For the window's page in a browser: where the desk is, in the words of the scripts. */
export function configure(/** @type {string} */ dir, /** @type {string | number} */ port, /** @type {string} */ key) {
  if (key && port && existsSync(join(dir, "helper")))
    save(join(dir, "helper/config.json"), `{ "origin": "http://127.0.0.1:${port}", "key": "${key}" }\n`);
}
/** How the tunnel is: for `ocsr status` in a terminal, and for that page. */
export function tell(/** @type {string} */ dir, /** @type {string} */ state, text = "") {
  save(join(dir, "state"), `${state} ${text}\n`);
  if (existsSync(join(dir, "helper")))
    save(join(dir, "helper/status.json"), `{ "state": "${state}", "text": "${text.replace(/["\\]/g, "")}" }\n`);
}
