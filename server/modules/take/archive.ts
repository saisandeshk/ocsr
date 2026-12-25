// Takes an archive from a stranger apart: zip and tar, however the tar is packed. What it holds is written into an empty folder
// of ours and nowhere else: names cannot climb out of it, links are made last and lead nowhere outside, a repository inside
// stays behind (its settings could start programs), and it ends when it grows larger than it may.
import { spawn } from "node:child_process";
import {
  closeSync,
  copyFileSync,
  createReadStream,
  createWriteStream,
  fstatSync,
  mkdirSync,
  openSync,
  readSync,
  symlinkSync,
  utimesSync,
  writeFileSync,
} from "node:fs";
import { dirname, join, posix } from "node:path";
import { PassThrough, Readable, Transform, Writable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { crc32, createGunzip, createInflateRaw, createZstdDecompress, inflateRawSync } from "node:zlib";
import { Fail } from "../../http.ts";

export type Limits = { bytes: number; files: number; signal?: AbortSignal };
export type Unpacked = {
  files: number;
  bytes: number;
  /** What stands at its top: one folder, or many things. */ top: string[];
  /** Entries that were not written: links that lead outside, names that cannot be. */ left: number;
};

const junk = /(^|\/)(__MACOSX|\.DS_Store|Thumbs\.db|desktop\.ini)(\/|$)/i;
const never = /(^|\/)(\.git|\.ocsr)(\/|$)/i;
/** A name from an archive as a path of ours, or "" when it cannot be one. */
export function safe(name: string): string {
  const parts = name
    .replaceAll("\\", "/")
    .replace(/^[a-z]:/i, "")
    .split("/")
    .filter((p) => p && p !== ".");
  if (parts.some((p) => p === ".." || Buffer.byteLength(p) > 255 || /[\0-\x1f\x7f]/.test(p))) return "";
  return parts.join("/");
}

/** Everything that is written goes through here. */
class Into {
  private dir: string;
  private most: Limits;
  private made = new Set<string>();
  private links: { at: string; to: string }[] = [];
  private tops = new Set<string>();
  out: Unpacked = { files: 0, bytes: 0, top: [], left: 0 };
  constructor(dir: string, most: Limits) {
    this.dir = dir;
    this.most = most;
  }
  /** Where an entry goes, or null when it stays behind. */
  private place(name: string): string | null {
    const at = safe(name);
    if (junk.test(at) || never.test(at)) return null;
    if (!at) return name.replace(/[/.\\]/g, "") ? (this.out.left++, null) : null;
    this.tops.add(at.split("/")[0]);
    return at;
  }
  folder(name: string) {
    const at = this.place(name);
    if (at) this.within(at);
  }
  private within(at: string) {
    if (this.made.has(at)) return true;
    try {
      mkdirSync(join(this.dir, at), { recursive: true });
      this.made.add(at);
      return true;
    } catch {
      return false; // a file is in its way
    }
  }
  grow(n: number) {
    this.most.signal?.throwIfAborted();
    if ((this.out.bytes += n) > this.most.bytes)
      throw new Fail(413, "What is in this archive takes more room than there is.");
  }
  /** Opens a new file for an entry, or null when it stays behind. Nothing that is there already is written over. */
  file(name: string): { path: string; at: string } | null {
    const at = this.place(name);
    if (!at) return null;
    if (++this.out.files > this.most.files) throw new Fail(413, "There are too many files in this archive.");
    const up = dirname(at);
    if (up !== "." && !this.within(up)) return (this.out.files--, this.out.left++, null);
    return { path: join(this.dir, at), at };
  }
  write(name: string, data: Buffer, e: Entry) {
    const f = this.file(name);
    if (!f) return;
    this.grow(data.length);
    try {
      writeFileSync(f.path, data, { mode: (e.runs ?? isProgram(data)) ? 0o755 : 0o644 });
      dated(f.path, e.at);
    } catch (e: any) {
      if (e.code !== "EISDIR") throw e;
      this.out.files--;
      this.out.left++;
    }
  }
  copy(name: string, of: string) {
    const from = safe(of);
    const f = from && this.file(name);
    if (!f) return;
    try {
      copyFileSync(join(this.dir, from), f.path);
      this.grow(0);
    } catch {
      this.out.files--;
      this.out.left++;
    }
  }
  link(name: string, to: string) {
    const at = this.place(name);
    if (at) this.links.push({ at, to });
  }
  end() {
    for (const { at, to } of this.links) {
      const leads = posix.normalize(posix.join(posix.dirname(at), to));
      const root = at.includes("/") ? at.split("/")[0] : "";
      const inside =
        !to.startsWith("/") &&
        !to.includes("\0") &&
        leads !== ".." &&
        !leads.startsWith("../") &&
        (!root || leads === root || leads.startsWith(root + "/"));
      try {
        if (!inside || never.test(leads)) throw 0;
        if (at.includes("/")) this.within(dirname(at));
        symlinkSync(to, join(this.dir, at));
      } catch {
        this.out.left++;
      }
    }
    this.out.top = [...this.tops].filter(Boolean);
    return this.out;
  }
}
/** What is said of a file beside its name: whether it may be started (unknown on Windows), and when it was written. */
type Entry = { runs?: boolean; at: number };
/** `make` goes by the dates: a file must not look newer than what was made from it. */
function dated(path: string, at: number) {
  if (at > 0 && at < Date.now() / 1000) utimesSync(path, at, at);
}
const isProgram = (d: Buffer) =>
  d.subarray(0, 2).toString("latin1") === "#!" || d.subarray(0, 4).toString("latin1") === "\x7fELF";

/* ── What it is ──────────────────────────────────────────────────────────── */

export type Kind = "zip" | "tar" | "gzip" | "bzip2" | "xz" | "zstd";
/** By its first bytes: names are often wrong. */
export function kindOf(head: Buffer): Kind | null {
  const is = (hex: string) => head.subarray(0, hex.length / 2).toString("hex") === hex;
  if (is("504b0304") || is("504b0506")) return "zip";
  if (is("1f8b")) return "gzip";
  if (is("425a68")) return "bzip2";
  if (is("fd377a585a00")) return "xz";
  if (is("28b52ffd")) return "zstd";
  return head.length >= 512 && header(head.subarray(0, 512)) ? "tar" : null;
}
export function begins(file: string, n = 512) {
  const fd = openSync(file, "r");
  try {
    const b = Buffer.alloc(n);
    return b.subarray(0, readSync(fd, b, 0, n, 0));
  } finally {
    closeSync(fd);
  }
}

/** Takes `file` apart into the empty folder `dir`. Null when it is packed but no archive: one file, made smaller. */
export async function unpack(file: string, dir: string, most: Limits): Promise<Unpacked | null> {
  const kind = kindOf(begins(file));
  if (!kind) throw new Fail(415, "This is not an archive that can be opened here.");
  const into = new Into(dir, most);
  try {
    if (kind === "zip") await zip(file, into, most.signal);
    else if (!(await tar(opened(file, kind), into))) return null;
  } catch (e: any) {
    if (e instanceof Fail || e?.name === "AbortError" || ["ENOSPC", "EDQUOT", "EACCES"].includes(e?.code)) throw e;
    throw new Fail(422, "This archive is damaged, or was not downloaded whole.");
  }
  return into.end();
}

/* ── tar ─────────────────────────────────────────────────────────────────── */

/** The bytes of a packed tar. bzip2 and xz are not in Node: the machine's own program does them, or Python. */
function opened(file: string, kind: Kind): Readable {
  const from = createReadStream(file, { highWaterMark: 1 << 18 });
  if (kind === "tar") return from;
  const out = new PassThrough({ highWaterMark: 1 << 18 });
  const done = (e: any) => e && out.destroy(e);
  if (kind === "gzip" || kind === "zstd") {
    void pipeline(from, kind === "gzip" ? createGunzip() : createZstdDecompress(), out).catch(done);
    return out;
  }
  from.destroy();
  const python = kind === "xz" ? "lzma" : "bz2";
  const start = (cmd: string, args: string[], next?: () => void) => {
    const p = spawn(cmd, args, { stdio: ["ignore", "pipe", "ignore"] });
    let missing = false;
    p.on("error", () => {
      missing = true;
      if (next) next();
      else out.destroy(new Fail(501, `${kind} is not installed on this machine, so this archive cannot be opened.`));
    });
    out.on("close", () => p.kill());
    p.stdout.pipe(out, { end: false });
    // Whether it was whole is known only when the program has come to its end.
    p.on("close", (code) => missing || (code ? out.destroy(new Error("damaged")) : out.end()));
  };
  start(kind, ["-dc", "--", file], () =>
    start("python3", [
      "-Ic",
      `import ${python},shutil,sys;shutil.copyfileobj(${python}.open(sys.argv[1]),sys.stdout.buffer)`,
      file,
    ]),
  );
  return out;
}

const text = (b: Buffer) => b.subarray(0, (b.indexOf(0) + 1 || b.length + 1) - 1).toString("utf8");
function number(b: Buffer) {
  // Larger than fits in eight digits: a number in base 256.
  if (b[0] & 0x80) return Number(b.readBigUInt64BE(b.length - 8));
  return parseInt(text(b).trim() || "0", 8);
}
type Head = { name: string; mode: number; size: number; at: number; type: string; link: string };
function header(b: Buffer): Head | null {
  let sum = 8 * 32;
  for (let i = 0; i < 512; i++) if (i < 148 || i >= 156) sum += b[i];
  if (number(b.subarray(148, 156)) !== sum) return null;
  const ustar = b.subarray(257, 263).toString("latin1") === "ustar\0";
  const up = ustar ? text(b.subarray(345, 500)) : "";
  return {
    name: (up ? up + "/" : "") + text(b.subarray(0, 100)),
    mode: number(b.subarray(100, 108)),
    size: number(b.subarray(124, 136)),
    at: number(b.subarray(136, 148)),
    type: String.fromCharCode(b[156] || 48),
    link: text(b.subarray(157, 257)),
  };
}
/** The fields of a pax header: "27 path=a/long/name\n". */
function fields(b: Buffer) {
  const out: Record<string, string> = {};
  for (let i = 0; i < b.length;) {
    const sp = b.indexOf(32, i);
    const n = parseInt(b.subarray(i, sp).toString("latin1"), 10);
    if (sp < 0 || !(n > 0)) break;
    const line = b.subarray(sp + 1, i + n - 1).toString("utf8");
    const eq = line.indexOf("=");
    if (eq > 0) out[line.slice(0, eq)] = line.slice(eq + 1);
    i += n;
  }
  return out;
}
class Bytes {
  private it: AsyncIterator<Buffer>;
  private have: Buffer = Buffer.alloc(0);
  constructor(from: Readable) {
    this.it = from[Symbol.asyncIterator]();
  }
  /** Up to n bytes: fewer only at the end. */
  async take(n: number) {
    const parts = [];
    let got = 0;
    while (got < n) {
      if (!this.have.length) {
        const r = await this.it.next();
        if (r.done) break;
        this.have = r.value;
      }
      const b = this.have.subarray(0, n - got);
      this.have = this.have.subarray(b.length);
      parts.push(b);
      got += b.length;
    }
    return parts.length === 1 ? parts[0] : Buffer.concat(parts);
  }
  async *some(n: number) {
    while (n > 0) {
      const b = await this.take(Math.min(n, 1 << 18));
      if (!b.length) throw new Error("short");
      n -= b.length;
      yield b;
    }
  }
}
const SMALL = 4 << 20;
async function tar(from: Readable, into: Into) {
  const b = new Bytes(from);
  let first = true;
  let more: Record<string, string> = {};
  try {
    for (;;) {
      const h = await b.take(512);
      if (h.length < 512 || h.every((x) => !x)) {
        // What follows is nothing, but only at its very end a packed file knows that it is whole.
        for (let n = 0; n < 256 && (await b.take(1 << 18)).length; n++);
        return !first || h.length === 512;
      }
      const e = header(h);
      if (!e) {
        if (first) return false;
        throw new Error("damaged");
      }
      first = false;
      const size = more.size ? Number(more.size) : e.size;
      const name = more.path ?? e.name;
      const link = more.linkpath ?? e.link;
      const body = async () => {
        const d = await b.take(size);
        if (d.length < size) throw new Error("short");
        return d;
      };
      const kept = more;
      if (!/[xgLK]/.test(e.type)) more = {};
      if (/[xLK]/.test(e.type)) {
        if (size > 1 << 20) throw new Error("damaged");
        const d = await body();
        more = {
          ...kept,
          ...(e.type === "x" ? fields(d) : e.type === "L" ? { path: text(d) } : { linkpath: text(d) }),
        };
      } else if (/[07]/.test(e.type) && !name.endsWith("/")) {
        const at = Number(kept.mtime) || e.at;
        if (size <= SMALL) into.write(name, await body(), { runs: !!(e.mode & 0o100), at });
        else {
          const f = into.file(name);
          const w = f
            ? createWriteStream(f.path, { mode: e.mode & 0o100 ? 0o755 : 0o644 })
            : new Writable({ write: (_, __, ok) => ok() });
          await pipeline(async function* () {
            for await (const d of b.some(size)) {
              if (f) into.grow(d.length);
              yield d;
            }
          }, w);
          if (f) dated(f.path, at);
        }
      } else {
        if (e.type === "5" || name.endsWith("/")) into.folder(name);
        else if (e.type === "2") into.link(name, link);
        else if (e.type === "1") into.copy(name, link);
        for await (const _ of b.some(size));
      }
      if (size % 512) await b.take(512 - (size % 512));
    }
  } finally {
    from.destroy();
  }
}

/* ── zip ─────────────────────────────────────────────────────────────────── */

// How names were written before Unicode.
const old =
  "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜ¢£¥₧ƒáíóúñÑªº¿⌐¬½¼¡«»░▒▓│┤╡╢╖╕╣║╗╝╜╛┐└┴┬├─┼╞╟╚╔╩╦╠═╬╧╨╤╥╙╘╒╓╫╪┘┌█▄▌▐▀αßΓπΣσµτΦΘΩδ∞φε∩≡±≥≤⌠⌡÷≈°∙·√ⁿ²■ ";
const named = (b: Buffer, unicode: boolean) => {
  const t = b.toString("utf8");
  return unicode || !t.includes("\ufffd")
    ? t
    : [...b].map((c) => (c < 128 ? String.fromCharCode(c) : old[c - 128])).join("");
};
/** The date as MS-DOS wrote it, in seconds of today's count. The first day it knew stands for "not said". */
function dos(day: number, time: number) {
  if (day <= 0x21) return 0;
  const [year, month, date] = [1980 + (day >> 9), ((day >> 5) & 15) - 1, day & 31];
  return new Date(year, month, date, time >> 11, (time >> 5) & 63, (time & 31) * 2).getTime() / 1000;
}
async function zip(file: string, into: Into, signal?: AbortSignal) {
  const fd = openSync(file, "r");
  try {
    const size = fstatSync(fd).size;
    const read = (at: number, n: number) => {
      const b = Buffer.alloc(n);
      if (at < 0 || readSync(fd, b, 0, n, at) < n) throw new Error("short");
      return b;
    };
    const tail = read(Math.max(0, size - 65_557), Math.min(size, 65_557));
    const i = tail.lastIndexOf(Buffer.from("504b0506", "hex"));
    if (i < 0) throw new Error("damaged");
    let count = tail.readUInt16LE(i + 10);
    let length = tail.readUInt32LE(i + 12);
    let at = tail.readUInt32LE(i + 16);
    if (at === 0xffffffff || count === 0xffff || length === 0xffffffff) {
      const where = tail.lastIndexOf(Buffer.from("504b0607", "hex"), i);
      if (where < 0) throw new Error("damaged");
      const big = read(Number(tail.readBigUInt64LE(where + 8)), 56);
      count = Number(big.readBigUInt64LE(32));
      length = Number(big.readBigUInt64LE(40));
      at = Number(big.readBigUInt64LE(48));
    }
    if (length > 256 << 20) throw new Fail(413, "There are too many files in this archive.");
    const list = read(at, length);
    for (let p = 0, n = 0; n < count; n++) {
      if (list.readUInt32LE(p) !== 0x02014b50) throw new Error("damaged");
      const [by, flags, method] = [list.readUInt16LE(p + 4) >> 8, list.readUInt16LE(p + 8), list.readUInt16LE(p + 10)];
      let at = dos(list.readUInt16LE(p + 14), list.readUInt16LE(p + 12));
      const crc = list.readUInt32LE(p + 16);
      let packed = list.readUInt32LE(p + 20);
      let whole = list.readUInt32LE(p + 24);
      const [a, x, c] = [list.readUInt16LE(p + 28), list.readUInt16LE(p + 30), list.readUInt16LE(p + 32)];
      const mode = by === 3 || by === 19 ? list.readUInt32LE(p + 38) >>> 16 : 0;
      let from = list.readUInt32LE(p + 42);
      let raw: Buffer = list.subarray(p + 46, p + 46 + a);
      let unicode = !!(flags & 0x800);
      for (let q = p + 46 + a, end = q + x; q + 4 <= end;) {
        const [id, len] = [list.readUInt16LE(q), list.readUInt16LE(q + 2)];
        const d = list.subarray(q + 4, q + 4 + len);
        if (id === 1) {
          let o = 0;
          const next = () => Number(d.readBigUInt64LE((o += 8) - 8));
          if (whole === 0xffffffff) whole = next();
          if (packed === 0xffffffff) packed = next();
          if (from === 0xffffffff) from = next();
        } else if (id === 0x7075 && len > 5) [raw, unicode] = [d.subarray(5), true];
        else if (id === 0x5455 && len > 4 && d[0] & 1) at = d.readInt32LE(1);
        q += 4 + len;
      }
      p += 46 + a + x + c;
      const name = named(raw, unicode);
      signal?.throwIfAborted();
      if (/[/\\]$/.test(name) || (mode & 0o170000) === 0o040000) {
        into.folder(name);
        continue;
      }
      if (flags & 1) throw new Fail(422, "This archive is locked with a password.");
      if (method !== 0 && method !== 8 && method !== 93)
        throw new Fail(422, "This archive is packed in a way that cannot be opened here.");
      const local = read(from, 30);
      const start = from + 30 + local.readUInt16LE(26) + local.readUInt16LE(28);
      const runs = mode ? !!(mode & 0o100) : undefined;
      if ((mode & 0o170000) === 0o120000 && whole < 4096) {
        const d = read(start, packed);
        into.link(name, (method === 8 ? inflateRawSync(d) : d).toString("utf8"));
      } else if (whole <= SMALL && packed <= SMALL && method !== 93) {
        const d = read(start, packed);
        const out = method === 8 ? inflateRawSync(d, { maxOutputLength: whole || 1 }) : d;
        if (crc32(out) !== crc) throw new Error("damaged");
        into.write(name, out, { runs, at });
        // Between many small files, everything else gets its turn.
        if (n % 200 === 199) await new Promise((go) => setImmediate(go));
      } else {
        const f = into.file(name);
        if (!f) continue;
        let sum = 0;
        const count = new Transform({
          transform(d, _, ok) {
            sum = crc32(d, sum);
            try {
              into.grow(d.length);
              ok(null, d);
            } catch (e: any) {
              ok(e);
            }
          },
        });
        const raw = createReadStream(file, { start, end: start + packed - 1 });
        const w = createWriteStream(f.path, { mode: runs ? 0o755 : 0o644 });
        await (method === 0
          ? pipeline(raw, count, w)
          : pipeline(raw, method === 8 ? createInflateRaw() : createZstdDecompress(), count, w));
        if (sum !== crc) throw new Error("damaged");
        dated(f.path, at);
      }
    }
  } finally {
    closeSync(fd);
  }
}
