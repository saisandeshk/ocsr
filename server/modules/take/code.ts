// The code behind a page of a repository: all of it with its history, or one folder or file without the rest.
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync } from "node:fs";
import { basename, join } from "node:path";
import type { Offer } from "../../../shared/take.ts";
import { Fail } from "../../http.ts";
import { act } from "../git.ts";
import { get } from "../library/download.ts";
import { safe } from "./archive.ts";

const HOUR = 60 * 60_000;
/** Larger ones come without their history: a kernel's is ten times what one wants to read. In kilobytes, as GitHub counts. */
const LONG = 400_000;
export type How = { signal: AbortSignal; told: (got: number, total: number) => void };

/** What git says while it fetches: "Receiving objects:  45% (1234/2743), 12.30 MiB | 4.10 MiB/s". */
export function received(said: string): { got: number; total: number } | null {
  const m = /Receiving objects:\s+(\d+)% \(\d+\/\d+\), ([\d.]+) ([KMG]?i?B)/g;
  const [, part, n, unit] = [...said.matchAll(m)].at(-1) ?? [];
  if (!n) return null;
  const got = Number(n) * { B: 1, KiB: 1 << 10, MiB: 1 << 20, GiB: 1 << 30 }[unit as "B"];
  return { got, total: Number(part) > 2 ? (got * 100) / Number(part) : 0 };
}
/** As everybody, and when that is refused, as the owner, whose own key may open it. */
async function either<T>(o: Offer, go: (url: string) => Promise<T>): Promise<T> {
  try {
    return await go(o.url);
  } catch (e) {
    if (!o.ssh || !(e instanceof Fail) || ![401, 404].includes(e.status)) throw e;
    try {
      return await go(o.ssh);
    } catch {
      throw new Fail(404, "There is no such repository, or it is not open to you.");
    }
  }
}
const heard = (told: How["told"]) => (said: string) => {
  const r = received(said);
  if (r) told(r.got, r.total);
};
async function large(o: Offer) {
  const m = /^https:\/\/github\.com\/([^/]+\/[^/]+?)\.git$/.exec(o.url);
  if (!m) return false;
  const about = await json(`https://api.github.com/repos/${m[1]}`, AbortSignal.timeout(4000)).catch(() => null);
  return about?.size > LONG;
}
async function json(url: string, signal: AbortSignal): Promise<any> {
  const { res } = await get(url, signal, "application/json");
  const parts: Buffer[] = [];
  let n = 0;
  for await (const d of res) {
    parts.push(d);
    if ((n += d.length) > 32 << 20) throw new Fail(413, "That answer is too long.");
  }
  return JSON.parse(Buffer.concat(parts).toString("utf8"));
}

/** All of it, into the folder `dir`, which is made. */
export async function whole(
  o: Offer,
  dir: string,
  { signal, told }: How,
): Promise<{ shallow: boolean; parts: boolean }> {
  const shallow = await large(o);
  await either(o, (url) =>
    act("/", ["clone", "--progress", ...(shallow ? ["--depth", "1", "--no-single-branch"] : []), "--", url, dir], {
      ms: HOUR,
      signal,
      heard: heard(told),
    }),
  );
  if (o.at)
    await act(dir, ["checkout", "-q", o.at, "--"], { signal }).catch((e) => {
      if (signal.aborted) throw e;
      throw new Fail(404, `The repository has no ${o.at} any more.`);
    });
  return { shallow, parts: existsSync(join(dir, ".gitmodules")) };
}

/** One folder or file of it. Returns where that is now, inside `dir`. */
export async function part(o: Offer, dir: string, { signal, told }: How): Promise<string> {
  mkdirSync(dir, { recursive: true });
  return await either(o, async (url) => {
    const said = await act("/", ["ls-remote", "--heads", "--tags", "--", url], { signal });
    const refs = [...said.matchAll(/\trefs\/(?:heads|tags)\/(.+)$/gm)].map((m) => m[1]);
    const at = o.at!;
    // A branch may have a slash in its name. The longest one that fits is meant; when none does, it is a commit.
    const ref =
      refs.filter((r) => at === r || at.startsWith(r + "/")).sort((a, b) => b.length - a.length)[0] ?? at.split("/")[0];
    const path = safe(at.slice(ref.length + 1));
    if (!path) throw new Fail(404, "That is not a folder or a file of this repository.");
    await act(dir, ["init", "-q"]);
    await act(dir, ["fetch", "--progress", "--depth", "1", "--filter=blob:none", "--no-tags", "--", url, ref], {
      ms: HOUR,
      signal,
      heard: heard(told),
    });
    // The files themselves are fetched by this: only those that are asked for.
    await act(
      dir,
      [
        "-c",
        `remote.origin.url=${url}`,
        "-c",
        "remote.origin.promisor=true",
        "-c",
        "remote.origin.partialclonefilter=blob:none",
        "checkout",
        "--progress",
        "FETCH_HEAD",
        "--",
        path,
      ],
      {
        ms: HOUR,
        signal,
        heard: heard(told),
      },
    ).catch((e) => {
      if (/did not match any file/.test(e.message)) throw new Fail(404, "The repository no longer has this.");
      throw e;
    });
    return join(dir, path);
  });
}

/** The files of a gist, into the new folder `dir`. Returns what to call them together. */
export async function gist(o: Offer, dir: string, { signal, told }: How): Promise<string> {
  await either(o, (url) =>
    act("/", ["clone", "--progress", "--depth", "1", "--", url, dir], { ms: HOUR, signal, heard: heard(told) }),
  );
  rmSync(join(dir, ".git"), { recursive: true, force: true });
  const [first] = readdirSync(dir);
  if (!first) throw new Fail(404, "There are no files in it.");
  return first.replace(/\.\w+$/, "");
}

/** Whether a folder is a copy of this repository already. */
export function isCopy(dir: string, o: Offer) {
  try {
    const plain = (s: string) =>
      s
        .replace(/^(https?:\/\/|git@)/, "")
        .replace(":", "/")
        .replace(/\.git\/?$/, "")
        .toLowerCase();
    const url = /\[remote "origin"\][^[]*?\n\s*url\s*=\s*(\S+)/.exec(
      readFileSync(join(dir, ".git/config"), "utf8"),
    )?.[1];
    return !!url && plain(url) === plain(o.url);
  } catch {
    return false;
  }
}
/** Takes a folder or a file out of where it was fetched to, under its own name. */
export function lift(from: string, into: string) {
  mkdirSync(into, { recursive: true });
  const to = join(into, basename(from));
  renameSync(from, to);
  return to;
}
