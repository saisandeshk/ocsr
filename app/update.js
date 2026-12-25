// Keeps the app fresh. Now and then it asks GitHub for the newest release, fetches what is newer in the background, and puts it in
// place when the app is closed. Without a network, or when something fails, the version that is there simply goes on.
//
// The installers are not signed: a certificate costs money every year. What is checked is that the file is, bit for bit, the one the
// release names (SHA-512 in latest.json, see release.js), and the release comes over HTTPS from the project's own page.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { EventEmitter, once } from "node:events";
import { createReadStream, createWriteStream, statSync } from "node:fs";
import { access, chmod, constants, copyFile, mkdir, readdir, rename, rm, statfs } from "node:fs/promises";
import { basename, dirname, join } from "node:path";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { app, net } from "electron";
import { read, save } from "./folder.js";

const { APPDIR, APPIMAGE, OCSR_RELEASES = "" } = process.env;
// For tests: another place, but only on this computer.
const local = /^http:\/\/127\.0\.0\.1:\d+$/.test(OCSR_RELEASES);
const from = local ? OCSR_RELEASES : "https://github.com/saisandeshk/ocsr/releases";
const [SOON, AGAIN, LATER, DAY] = local ? [300, 300, 1000, 1000] : [60_000, 20 * 60_000, 4 * 3600_000, 24 * 3600_000];

const arm = process.arch === "arm64" || app.runningUnderARM64Translation;
// An AppImage tells what it starts where its file is. So would one that has started us, a terminal for example.
const image = (APPDIR && process.execPath.startsWith(APPDIR + "/") && APPIMAGE) || "";
/** The file of a release that is this app. None when only the system may replace it, as with a .deb. */
const name =
  process.platform === "win32"
    ? `ocsr-setup${arm ? "-arm64" : ""}.exe`
    : image && `ocsr-${arm ? "arm64" : "x86_64"}.AppImage`;

const newer = (/** @type {string} */ a, /** @type {string} */ b) => {
  const [x, y] = [a, b].map((v) => v.split(".").map(Number));
  const i = x.findIndex((n, k) => n !== y[k]);
  return i >= 0 && x[i] > y[i];
};
async function sum(/** @type {string} */ file) {
  const hash = createHash("sha512");
  for await (const part of createReadStream(file)) hash.update(part);
  return hash.digest("hex");
}

/** none: nothing newer is known. found: there is a newer one, but the system's own packages have to bring it. ready: it is here and
 *  whole, and will be what opens the next time. failed: it could not be fetched, which is tried again.
 * @typedef {{ state: "none" | "found" | "fetching" | "ready" | "failed", version?: string, now: string }} Status */
/** What waits to be put in place. @typedef {{ version: string, sha512: string, tries: number }} Waiting */

export class Update extends EventEmitter {
  /** @type {Status} */
  status = { state: "none", now: app.getVersion() };
  /** @type {Waiting | null} */
  #waiting = null;
  #busy = false;
  #again = false;

  constructor(/** @type {string} */ dir) {
    super();
    this.dir = join(dir, "updates");
    this.note = join(this.dir, "waiting.json");
    this.file = join(this.dir, name || "-");
  }

  /** Before the window opens. True: an installer is at work, and opens the app when it is done. That is so when a version was
   *  fetched but never put in place, because the laptop was shut down with the app open. */
  async begin() {
    if (!app.isPackaged) return false;
    const was = this.#noted();
    if (was && newer(was.version, this.status.now)) {
      this.#waiting = was;
      // Twice is enough. Something here does not want it, and the version that is there works.
      if (was.tries < 2 && (await sum(this.file).catch(() => "")) === was.sha512)
        if (await once(this.#install(), "spawn").catch(() => false)) return true;
    } else if (was) await rm(this.dir, { recursive: true, force: true }).catch(() => {});
    app.once("quit", () => this.#end());
    let failed = 0;
    const look = async () => {
      await this.check();
      failed = this.status.state === "failed" ? failed + 1 : 0;
      setTimeout(look, failed ? Math.min(AGAIN * 2 ** (failed - 1), DAY) : LATER);
    };
    setTimeout(look, SOON);
    return false;
  }

  /** Looks now. */
  async check() {
    if (!app.isPackaged || this.#busy) return;
    this.#busy = true;
    try {
      const r = await net.fetch(from + "/latest/download/latest.json", {
        cache: "no-store",
        signal: AbortSignal.timeout(30_000),
      });
      const { version, files } = await r.json();
      if (!/^\d+\.\d+\.\d+$/.test(version) || !newer(version, this.status.now)) return;
      if (!name) return this.#say("found", version);
      const { size, sha512 } = files[name];
      if (!/^[\da-f]{128}$/.test(sha512) || !(size < 1e9) || this.#waiting?.version === version) return;
      this.#say("fetching", version);
      try {
        if (image) await access(dirname(image), constants.W_OK);
        await this.#fetch(`${from}/download/v${version}/${name}`, version, size, sha512);
        if (image) await this.#replace();
        this.#waiting = { version, sha512, tries: 0 };
        if (!image) save(this.note, JSON.stringify(this.#waiting));
        this.#say("ready", version);
      } catch {
        // One that came earlier is still good.
        if (this.#waiting?.tries === 0) this.#say("ready", this.#waiting.version);
        else this.#say("failed", version);
      }
    } catch {
      // No network, or the page of a hotel's Wi-Fi in place of GitHub.
    } finally {
      this.#busy = false;
    }
  }

  /** Ends the app and opens the new version. */
  restart() {
    if (this.status.state !== "ready") return;
    this.#again = true;
    app.quit();
  }

  #say(/** @type {Status["state"]} */ state, /** @type {string} */ version) {
    if (state === this.status.state && version === this.status.version) return;
    this.status = { state, version, now: this.status.now };
    this.emit("status", this.status);
  }
  /** @returns {Waiting | null} */
  #noted() {
    try {
      const { version, sha512, tries } = JSON.parse(read(this.note));
      return typeof version === "string" ? { version, sha512, tries: Number(tries) || 0 } : null;
    } catch {
      return null;
    }
  }

  /** The whole file or none. What broke off keeps another name, and goes on from there the next time. */
  async #fetch(
    /** @type {string} */ url,
    /** @type {string} */ version,
    /** @type {number} */ size,
    /** @type {string} */ sha512,
  ) {
    if ((await sum(this.file).catch(() => "")) === sha512) return;
    const part = `${this.file}.${version}`;
    await mkdir(this.dir, { recursive: true });
    for (const f of await readdir(this.dir))
      if (/\.\d+\.\d+\.\d+$/.test(f) && f !== basename(part)) await rm(join(this.dir, f), { force: true });
    const { bavail, bsize } = await statfs(this.dir);
    if (bavail * bsize < 1e9) throw new Error("The disk is full"); // the file, what is in it, and what is there until then
    let have = statSync(part, { throwIfNoEntry: false })?.size ?? 0;
    if (have < size) {
      const stop = new AbortController(),
        wait = () => setTimeout(() => stop.abort(), 60_000);
      let silent = wait();
      try {
        const r = await net.fetch(url, { headers: have ? { range: `bytes=${have}-` } : {}, signal: stop.signal });
        if (!r.ok) throw new Error("GitHub says " + r.status);
        if (r.status !== 206) have = 0;
        await pipeline(
          Readable.fromWeb(/** @type {import("node:stream/web").ReadableStream} */ (r.body)),
          async function* (chunks) {
            for await (const chunk of chunks) {
              clearTimeout(silent);
              silent = wait();
              if ((have += chunk.length) > size) throw new Error("It is longer than it should be");
              yield chunk;
            }
          },
          createWriteStream(part, { flags: have ? "a" : "w", mode: 0o600 }),
        );
      } finally {
        clearTimeout(silent);
      }
      if (have < size) throw new Error("It broke off");
    }
    if ((await sum(part)) !== sha512) {
      await rm(part, { force: true });
      throw new Error("It is not the file it should be");
    }
    await rename(part, this.file);
  }

  /* ── In its place ──────────────────────────────────────────────────────── */

  /** Linux: one file takes the place of the other, in one step. The app that runs keeps the old one until it ends. */
  async #replace() {
    await copyFile(this.file, image + ".new");
    await chmod(image + ".new", 0o755);
    await rename(image + ".new", image);
    await rm(this.dir, { recursive: true, force: true });
  }
  /** Windows: the installer. Without /S it shows a small window. */
  #install(/** @type {string[]} */ ...how) {
    const w = /** @type {Waiting} */ (this.#waiting);
    w.tries++;
    save(this.note, JSON.stringify(w));
    const p = spawn(this.file, ["--updated", ...how], { detached: true, stdio: "ignore" });
    p.on("error", () => {}); // a virus scanner, or the rules of a company: the version that is there goes on
    p.unref();
    return p;
  }
  #end() {
    if (this.status.state !== "ready") return;
    app.releaseSingleInstanceLock();
    if (!image) this.#install("/S", ...(this.#again ? ["--force-run"] : []));
    else if (this.#again) spawn(image, { detached: true, stdio: "ignore" }).unref();
  }
}
