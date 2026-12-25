// Which lines stand behind an instruction. An optimizing compiler puts functions into each other: then an instruction belongs to a
// line of the inner function, and to the line it was called from, and so on up to a function that is really there.
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { places } from "../../../shared/trace/dwarf.ts";
import { which } from "../run/guard.ts";

/** A line of a function. In a list the innermost comes first. */
export type Spot = { name: string; file: string; line: number };

/** What addr2line has said for a list of addresses. */
export function read(text: string): Map<number, Spot[]> {
  const out = new Map<number, Spot[]>();
  let at: Spot[] = [];
  let name: string | null = null;
  for (const l of text.split("\n"))
    if (/^0x[\da-f]+$/.test(l)) {
      out.set(Number(l), (at = []));
      name = null;
    } else if (name === null) name = l;
    else {
      const m = /^(.*?):(\d+|\?)(?: \(discriminator \d+\))?$/.exec(l);
      if (m && m[1] !== "??" && m[2] !== "?") at.push({ name, file: m[1], line: Number(m[2]) });
      name = null;
    }
  for (const [address, spots] of out) if (!spots.length) out.delete(address);
  return out;
}
/** What stands behind the instructions of a program, and what a function is called that the counter has no name for. */
export async function behind(program: string, addresses: number[]) {
  const spots = await asked(program, addresses);
  let own: ReturnType<typeof places> | null | undefined;
  const tables = () => {
    if (own === undefined)
      try {
        own = places(readFileSync(program));
      } catch {
        own = null; // compressed, or in a dialect that is not known
      }
    return own;
  };
  // addr2line is not everywhere, and does not read what Zig writes. The lines alone are found here too.
  if (spots.size * 2 < addresses.length)
    for (const at of addresses) {
      const l = !spots.has(at) && tables()?.line(at);
      if (l) spots.set(at, [{ name: "", ...l }]);
    }
  return { object: program, spots, name: (at: number) => tables()?.name(at) ?? "" };
}
function asked(program: string, addresses: number[]): Promise<Map<number, Spot[]>> {
  const tool = which("addr2line");
  if (!tool || !addresses.length) return Promise.resolve(new Map());
  return new Promise((done) => {
    const p = spawn(tool, ["-e", program, "-a", "-i", "-f", "-C"], { stdio: ["pipe", "pipe", "ignore"] });
    const timer = setTimeout(() => p.kill("SIGKILL"), 30_000);
    const parts: Buffer[] = [];
    p.stdout.on("data", (d: Buffer) => parts.push(d));
    p.on("error", () => done(new Map()));
    p.on("close", (code) => {
      clearTimeout(timer);
      done(code === 0 ? read(Buffer.concat(parts).toString()) : new Map());
    });
    p.stdin.on("error", () => {});
    p.stdin.end(addresses.map((a) => "0x" + a.toString(16)).join("\n") + "\n");
  });
}
