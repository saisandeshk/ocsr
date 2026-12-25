// What a laptop knows about machines before it has spoken to one: how an address reads, what ~/.ssh/config makes of it, and whose
// key is whose.
import { createHash, createHmac } from "node:crypto";
import { appendFileSync, mkdirSync, readdirSync } from "node:fs";
import { homedir, userInfo } from "node:os";
import { basename, dirname, isAbsolute, join } from "node:path";
import { read, save } from "./folder.js";

/** Something that a person can read, and act on. `code` is for the program:
 *  address, vpn, key, host (nobody knows this machine), changed, missing (no ocsr there), lost, port, given up, ssh. */
export class Trouble extends Error {
  constructor(/** @type {string} */ code, /** @type {string} */ text) {
    super(text);
    this.code = code;
  }
}

/* ── Addresses ───────────────────────────────────────────────────────────── */

/** `to` is what the machine's file keeps, `called` what people call the place.
 * @typedef {{ kind: "ssh" | "wsl" | "here", to: string, called: string, name: string, user: string, port: number }} Address */

/** What was typed, or a whole line that was pasted: `ssh you@machine -p 2222`, or what ./ocsr prints for a laptop. */
function plain(/** @type {string} */ text) {
  text = text.trim();
  const line = /\bocsr='([^']+)'/.exec(text) ?? /\bocsr(?:\.sh \| bash -s)? add (\S+)/.exec(text);
  if (line) return line[1];
  const port = /^ssh\s.*?-p\s*(\d+)/.exec(text)?.[1];
  const to = text
    .replace(/^ssh\s+/, "")
    .replace(/(^|\s)-\w\s*\d*(?=\s|$)/g, " ")
    .replace(/^ssh:\/\//, "")
    .replace(/\/$/, "")
    .trim();
  return port ? `${to}:${port}` : to;
}

/** @returns {Address} */
export function address(/** @type {string} */ text) {
  const to = plain(text),
    wsl = /^wsl:([\w.-]+)$/.exec(to);
  if (wsl && process.platform === "win32") return { kind: "wsl", to, called: wsl[1], name: wsl[1], user: "", port: 0 };
  if (to === "here" && process.platform === "linux")
    return { kind: "here", to, called: "this computer", name: "", user: "", port: 0 };
  // As in both scripts. A name never begins with a dash, so it can never be read as an option by another program.
  const a = /^(?:([A-Za-z0-9_][^@\s]*)@)?(?:\[([0-9a-fA-F:]+)\]|([A-Za-z0-9_][\w.-]*))(?::(\d{1,5}))?$/.exec(to);
  if (!a || Number(a[4]) > 65535)
    throw new Trouble(
      "address",
      to
        ? `“${to.slice(0, 60)}” is not an address. It looks like you@machine, or you@machine:2222 when SSH has another port.`
        : "Type the address of your machine. It looks like you@machine.",
    );
  const name = a[2] || a[3];
  // People say atlas, not atlas.cs.example.edu. But the numbers of an address belong together.
  const called = /^[\d.]+$|:/.test(name) ? name : name.split(".")[0];
  return { kind: "ssh", to, called, name, user: a[1] || "", port: Number(a[4]) || 0 };
}

/* ── ~/.ssh/config ───────────────────────────────────────────────────────── */

const ssh = join(homedir(), ".ssh");
const tilde = (/** @type {string} */ path) => path.replace(/^~(?=[\\/]|$)/, homedir());
/** Does a name fit a list such as `*.lab !old.lab`? */
function fits(/** @type {string} */ name, /** @type {string[]} */ patterns) {
  let yes = false;
  for (const p of patterns) {
    const not = p.startsWith("!"),
      as = p.slice(not ? 1 : 0).replace(/[.+^${}()|[\]\\]/g, "\\$&");
    if (!new RegExp(`^${as.replaceAll("*", ".*").replaceAll("?", ".")}$`, "i").test(name)) continue;
    if (not) return false;
    yes = true;
  }
  return yes;
}
// These do not change where a connection leads or who is at its end, or the scripts set them themselves.
const harmless =
  /^(addkeystoagent|batchmode|compression|connect(ionattempts|timeout)|control(master|path|persist)|dynamicforward|escapechar|exitonforwardfailure|forward(agent|x11.*)|gatewayports|gssapi.*|hashknownhosts|identitiesonly|ipqos|kbdinteractiveauthentication|localcommand|localforward|loglevel|numberofpasswordprompts|passwordauthentication|permitlocalcommand|preferredauthentications|pubkeyauthentication|remotecommand|remoteforward|requesttty|sendenv|serveralive.*|setenv|streamlocal.*|stricthostkeychecking|tcpkeepalive|updatehostkeys|usekeychain|ignoreunknown|visualhostkey|xauthlocation)$/;

/**
 * What ~/.ssh/config says about a name. `more`: what only OpenSSH can do, such as ProxyJump.
 * @returns {{ host: string, user: string, port: number, files: string[], more: string }}
 */
export function config(/** @type {string} */ name, file = join(ssh, "config")) {
  const found = { host: "", user: "", port: 0, files: /** @type {string[]} */ ([]), more: "" };
  let on = true;
  const look = (/** @type {string} */ path, /** @type {number} */ depth) => {
    for (const l of read(path).split(/\r?\n/)) {
      const at = /^\s*([A-Za-z]\w*)(?:\s*=\s*|\s+)(.*?)\s*$/.exec(l);
      if (!at) continue;
      const key = at[1].toLowerCase(),
        words = [...at[2].matchAll(/"([^"]*)"|(\S+)/g)].map((m) => m[1] ?? m[2]),
        [value] = words;
      if (key === "host") on = fits(name, words);
      else if (key === "match") on = value?.toLowerCase() === "all";
      // A condition that only OpenSSH can judge, but not one that could never be about this machine.
      if (key === "match" && !on && !(words[0] === "host" && !fits(name, words[1]?.split(",") ?? [])))
        found.more ||= "Match";
      if (!on || !value || key === "host" || key === "match") continue;
      if (key === "include" && depth < 8)
        for (const f of words.flatMap(glob)) {
          look(f, depth + 1);
          on = true;
        }
      else if (key === "hostname") found.host ||= value.replaceAll("%h", name).replaceAll("%%", "%");
      else if (key === "user") found.user ||= value;
      else if (key === "port") found.port ||= Number(value) || 0;
      else if (key === "identityfile") found.files.push(tilde(value));
      else if (!harmless.test(key) && !(key.startsWith("proxy") && value.toLowerCase() === "none"))
        found.more ||= at[1];
    }
  };
  look(file, 0);
  return found;
}
/** Include takes patterns, in the last part of a path as good as always. */
function glob(/** @type {string} */ pattern) {
  const path = isAbsolute(tilde(pattern)) ? tilde(pattern) : join(ssh, pattern);
  if (!/[*?]/.test(path)) return [path];
  try {
    return readdirSync(dirname(path))
      .filter((f) => fits(f, [basename(path)]))
      .sort()
      .map((f) => join(dirname(path), f));
  } catch {
    return [];
  }
}

/** Where an address leads, with what ~/.ssh/config adds to it. */
export function resolve(/** @type {Address} */ a) {
  const c = config(a.name);
  return {
    ...a,
    host: c.host || a.name,
    port: a.port || c.port || 22,
    user: a.user || c.user || userInfo().username,
    named: !!(a.user || c.user),
    files: c.files,
    more: c.more,
  };
}
/** @typedef {ReturnType<typeof resolve>} Place */

/* ── Whose key is whose ──────────────────────────────────────────────────── */

const type = (/** @type {Buffer} */ key) => key.toString("latin1", 4, 4 + key.readUInt32BE(0));
/** As `ssh` shows it. */
export const fingerprint = (/** @type {Buffer} */ key) =>
  "SHA256:" + createHash("sha256").update(key).digest("base64").replace(/=+$/, "");
const as = (/** @type {{ host: string, port: number }} */ p) =>
  (p.port === 22 ? p.host : `[${p.host}]:${p.port}`).toLowerCase();
/** Our own list of machines that a person has said yes to, in the form of ssh. */
export const own = (/** @type {string} */ dir) => join(dir, "known_hosts");

export class Known {
  /** @param {{ host: string, port: number }} place */
  constructor(/** @type {string} */ dir, place) {
    this.dir = dir;
    this.as = as(place);
    /** @type {{ file: string, mark: string, type: string, key: string }[]} */
    this.lines = [
      join(ssh, "known_hosts"),
      join(ssh, "known_hosts2"),
      own(dir),
      process.platform === "win32"
        ? join(process.env.ProgramData || "C:\\ProgramData", "ssh", "ssh_known_hosts")
        : "/etc/ssh/ssh_known_hosts",
    ].flatMap((file) =>
      read(file)
        .split(/\r?\n/)
        .flatMap((l) => this.#line(file, l)),
    );
  }
  #line(/** @type {string} */ file, /** @type {string} */ line) {
    const m = /^(?:(@\S+)\s+)?([^#\s]\S*)\s+(\S+)\s+([A-Za-z0-9+/=]+)/.exec(line);
    if (!m) return [];
    const hashed = /^\|1\|([^|]+)\|(.+)$/.exec(m[2]);
    const its = hashed
      ? createHmac("sha1", Buffer.from(hashed[1], "base64")).update(this.as).digest("base64") === hashed[2]
      : fits(this.as, m[2].split(","));
    return its ? [{ file, mark: m[1] ?? "", type: m[3], key: m[4] }] : [];
  }
  /** The kinds of key to ask the machine for, those we could compare first: with another one it would look like a stranger. */
  get kinds() {
    const known = new Set(this.lines.filter((l) => !l.mark).map((l) => l.type)),
      all = [
        "ssh-ed25519",
        "ecdsa-sha2-nistp256",
        "ecdsa-sha2-nistp384",
        "ecdsa-sha2-nistp521",
        "rsa-sha2-512",
        "rsa-sha2-256",
      ],
      mine = (/** @type {string} */ a) => known.has(a.startsWith("rsa-") ? "ssh-rsa" : a);
    return [...all.filter(mine), ...all.filter((a) => !mine(a))];
  }
  /** "changed" also when it now shows only a kind of key that nobody has seen: whoever sits in between could do just that. */
  judge(/** @type {Buffer} */ key) {
    const is = key.toString("base64"),
      lines = this.lines.filter((l) => l.mark !== "@cert-authority");
    if (lines.some((l) => l.mark === "@revoked" && l.key === is)) return "changed";
    const plain = lines.filter((l) => !l.mark);
    if (plain.some((l) => l.key === is)) return "known";
    return plain.length ? "changed" : "new";
  }
  add(/** @type {Buffer} */ key) {
    const line = `${this.as} ${type(key)} ${key.toString("base64")}`;
    mkdirSync(this.dir, { recursive: true });
    appendFileSync(own(this.dir), line + "\n", { mode: 0o600 });
    this.lines.push(...this.#line(own(this.dir), line));
  }
  /** Takes the machine off our own list. The list of ssh is the reader's. */
  forget() {
    const rest = read(own(this.dir))
      .split("\n")
      .filter((l) => l && !this.#line("", l).length);
    save(own(this.dir), rest.map((l) => l + "\n").join(""));
  }
  /** What to do about a changed key depends on whose list knows the old one. */
  get remedy() {
    const theirs = this.lines.some((l) => l.file !== own(this.dir));
    return theirs ? `run this in a terminal: ssh-keygen -R ${/[[\]]/.test(this.as) ? `"${this.as}"` : this.as}` : "";
  }
}
