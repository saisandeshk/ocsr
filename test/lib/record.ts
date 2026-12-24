// Records a program from its source text, without a server or a browser, and gives back its timeline.
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { NativeTimeline } from "../../shared/trace/native.ts";
import type { State, Value } from "../../shared/trace/timeline.ts";
// The server reads where its cache is when it is loaded, so that has to be settled first.
process.env.OCSR_CACHE = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"); process.env.OCSR_HOME = join(tmpdir(), "ocsr-trace-home");
const { buildNative, packets, recordNative } = await import("../../server/modules/trace/native.ts");

export type Recording = { t: NativeTimeline; dir: string; exe: string; ms: number; bytes: number; problem: string };
export async function record(files: Record<string, string>, o: { main?: string; stdin?: string; args?: string[]; limit?: number; options?: Record<string, any>; more?: number; dir?: string; env?: Record<string, string> } = {}): Promise<Recording> {
  const dir = o.dir ?? mkdtempSync(join(tmpdir(), "ocsr-trace-")); for (const [name, text] of Object.entries(files)) { mkdirSync(dirname(join(dir, name)), { recursive: true }); writeFileSync(join(dir, name), text); }
  const exe = await buildNative(dir, o.main ?? Object.keys(files)[0], o.options), from = performance.now(), r = await recordNative({ exe, dir, stdin: o.stdin, args: o.args, limit: o.limit, env: o.env }), t = new NativeTimeline(r.program, files), state = { rest: Buffer.alloc(0) }; let bytes = 0, more = o.more ?? 0;
  await new Promise<void>((done, fail) => { r.process.stdout!.on("data", (d: Buffer) => { bytes += d.length; try { for (const p of packets(state, d)) t.add(p); } catch (e) { fail(e as Error); r.stop(); } if (t.paused) { if (more-- > 0) { t.paused = false; r.more(); } else r.stop(); } }); r.process.on("close", () => done()); });
  return { t, dir, exe, ms: performance.now() - from, bytes, problem: r.problem() };
}

/** Finds "q.c.r", "m[1][2]" or "p->next" in what a state shows. */
export function find(s: State, path: string, frame = 0): Value | undefined {
  const parts = path.replace(/^\w+::/, "").replaceAll("->", ".").replace(/\[(\w+)\]/g, ".$1").split("."), follow = (v: Value | undefined) => (v?.kind === "pointer" && v.to?.id ? s.objects.find((o) => o.id === v.to!.id)?.value : v);
  let v = s.frames[frame]?.vars.find((x) => x.name === parts[0]) ?? s.globals.find((x) => x.name === parts[0]); for (const p of parts.slice(1)) { const o = follow(v); v = o?.items?.find((x) => x.name === p); } return v;
}
const same = (v: Value, printed: string) => v.text === printed || (/^(const )?float\b/.test(v.type) && Math.fround(Number(v.text)) === Math.fround(Number(printed))) || (/e[+-]?\d{3,}$/.test(printed) && v.text === printed.replace(/e\+?/, "e+")) || String(v.num) === printed || (/^[-+]?[.\d]/.test(printed) && Object.is(Number(v.text), Number(printed)));
/** Programs print "@name=value" for their own variables; at that moment the recording has to show the same. Names that are not places, such as calls, are left out. */
export function check(t: NativeTimeline) {
  let equal = 0, rest = ""; const different: string[] = [];
  for (const o of t.printedBefore(Infinity)) {
    const lines = (rest + o.text).split("\n"); rest = lines.pop()!;
    for (const line of lines) {
      const m = /^@([^=]+)=(.*)$/.exec(line); if (!m || /[()*]| - |size/.test(m[1])) continue;
      const s = t.state(o.step - 1), v = find(s, m[1]); if (v && same(v, m[2])) equal++; else different.push(`line ${s.line}: ${m[1]} ${v ? `shows ${v.text} (${v.type})` : "is not shown"}, printed ${m[2]}`);
    }
  }
  return { equal, different };
}
export const show = (s: State) => s.frames.map((f) => `${f.name}:${f.line} ${f.vars.map((v) => `${v.name}=${v.set || v.items ? v.text : "?"}`).join(" ")}${f.result ? ` returns ${f.result}` : ""}`).join(" | ") + (s.returned ? ` [${s.returned.name} returned ${s.returned.text}]` : "");
