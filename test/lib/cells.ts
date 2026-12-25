// A window on the cells of one file, over the same socket the real one uses.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, symlinkSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { WebSocket } from "ws";
import {
  change,
  type Asks,
  type CellState,
  type Control,
  type Named,
  type Said,
  type SessionState,
} from "../../shared/cells.ts";
import { spotAt, type About, type Answer, type Question } from "../../shared/know.ts";
import { patience, type Desk } from "./desk.ts";

/** A window on one file, without the window. */
export class Win {
  /** Cells, and what the Outputs among the controls hold. */ cells = new Map<string, CellState>();
  controls = new Map<string, Control>();
  waits: string[] = [];
  heard = 0;
  session: SessionState = { phase: "none" };
  same: Record<string, string> = {};
  names: Named[] = [];
  fails: string[] = [];
  /** Each time results went into the file. */ at: [number, number][] = [];
  /** What `name?` brought. */ about?: About;
  private answers = new Map<number, (a: Answer | null) => void>();
  ws: WebSocket;
  private ids: string[] = [];
  private n = 0;
  constructor(d: Desk, workspace: string, path: string) {
    this.ws = new WebSocket(`ws://127.0.0.1:${d.port}/ws/cells/${workspace}?path=${encodeURIComponent(path)}`, {
      headers: { Authorization: "Bearer " + d.key },
    });
    this.ws.on("message", (b) => {
      const m: Said = JSON.parse(String(b));
      Object.assign(this.same, m.same);
      for (const c of m.all ?? []) this.cells.set(c.id, c);
      for (const c of m.cells ?? []) {
        if (!this.cells.has(c.id)) this.cells.set(c.id, { id: c.id, facts: {}, outputs: [] });
        change(this.cells.get(c.id)!, c);
      }
      for (const [id, c] of Object.entries(m.controls ?? {}))
        if (c) this.controls.set(id, { ...this.controls.get(id), ...c });
        else this.controls.delete(id);
      if (m.waits) this.waits = m.waits;
      if (m.heard) this.heard = m.heard;
      if (m.session) this.session = m.session;
      if (m.names) this.names = m.names;
      if (m.fail) this.fails.push(m.fail);
      if (m.at) this.at.push(m.at);
      if (m.about) this.about = m.about;
      if (m.knows) this.answers.get(m.knows.n)?.(m.knows.a);
    });
  }
  /** `keys`: for cells that are not code. */
  async open(sources: string[] = [], keys: (string | undefined)[] = []) {
    if (this.ws.readyState !== WebSocket.OPEN)
      await new Promise((r, f) => (this.ws.once("open", r), this.ws.once("error", f)));
    this.ids = sources.map(() => `w${++this.n}-${Math.random().toString(36).slice(2)}`);
    this.say({
      do: "cells",
      first: true,
      cells: sources.map((s, i) => ({ id: this.ids[i], key: keys[i] ?? `code\0\0${s}` })),
    });
    await this.until(() => this.first);
    return this;
  }
  private first = false;
  say(m: Asks) {
    if (m.do === "cells") this.ws.once("message", () => (this.first = true));
    this.ws.send(JSON.stringify(m));
  }
  private asked = 0;
  /** What the session knows, as the editor asks it. */
  ask(ask: Question) {
    const n = ++this.asked;
    return new Promise<Answer | null>((done) => {
      this.answers.set(n, done);
      this.say({ do: "know", n, ask });
    });
  }
  /** What may be written at the end of a text. */
  async list(text: string, asked = false) {
    const lines = text.split("\n");
    const spot = spotAt(lines, lines.length, lines.at(-1)!.length + 1);
    return (spot && (await this.ask({ want: "list", asked, ...spot }))?.list) ?? [];
  }
  async tell(of: string) {
    return (await this.ask({ want: "tell", of, mine: [], made: {} }))?.tell;
  }
  /** The name of a control: the one that is called so, or of this kind. */
  named(what: string) {
    for (const [id, c] of this.controls) if (c.description === what || c._model_name === what + "Model") return id;
    throw new Error(`There is no ${what} among ${[...this.controls.values()].map((c) => c._model_name)}`);
  }
  private moves = 0;
  /** Moves a control, or presses it when there is no state. Gives the number of the move. */
  move(id: string, state?: Control) {
    this.say({
      do: "move",
      id,
      ...(state ? { state } : { content: { event: "click" } }),
      n: ++this.moves,
      night: false,
    });
    return this.moves;
  }
  id(i: number) {
    return this.same[this.ids[i]] ?? this.ids[i];
  }
  /** Adds cells and runs them. Gives them when they are done. */
  async run(...sources: string[]) {
    const at = this.start(...sources);
    return this.done(...at);
  }
  start(...sources: string[]) {
    const from = this.ids.length;
    this.ids.push(...sources.map(() => `w${++this.n}-${Math.random().toString(36).slice(2)}`));
    this.say({
      do: "cells",
      cells: this.ids.map((id, i) => ({ id, ...(i >= from ? { key: `code\0\0${sources[i - from]}` } : {}) })),
    });
    this.again(sources.map((source, i) => ({ i: from + i, source })));
    return sources.map((_, i) => from + i);
  }
  again(list: { i: number; source: string }[]) {
    this.say({ do: "run", cells: list.map(({ i, source }) => ({ id: this.ids[i], source })) });
  }
  async done(...at: number[]) {
    await this.until(() => at.every((i) => ["done", "failed", "stopped"].includes(this.cell(i)?.facts.phase ?? "")));
    return at.map((i) => new Got(this.cell(i)!));
  }
  cell(i: number) {
    return this.cells.get(this.id(i));
  }
  async until(f: () => unknown, ms = 15_000) {
    const t = Date.now();
    while (!f()) {
      if (Date.now() - t > ms * patience)
        throw new Error("It did not come. " + JSON.stringify([...this.cells.values(), this.session]).slice(-2500));
      await new Promise((r) => setTimeout(r, 5));
    }
  }
  close() {
    this.ws.close();
  }
}
export class Got {
  c: CellState;
  constructor(c: CellState) {
    this.c = structuredClone(c);
  }
  get phase() {
    return this.c.facts.phase;
  }
  /** Everything as text: what was printed, values, the last line of an error. */
  get text() {
    return this.c.outputs
      .map((o) =>
        o.t === "text"
          ? o.lines.map((l) => l + "\n").join("")
          : o.t === "show"
            ? String(o.data["text/plain"])
            : `${o.wrong[0].name}: ${o.wrong[0].text}`,
      )
      .join("");
  }
  get wrong() {
    const o = this.c.outputs.find((o) => o.t === "error");
    assert(o?.t === "error", this.text);
    return o.wrong;
  }
}

const RICH = process.env.OCSR_RICH ?? join(homedir(), ".cache/ocsr-work/cells-scratch/rich");
/** Gives a workspace a Python with these modules, if there is one here. Else says why the tests that need them are skipped. */
export async function rich(d: Desk, workspace: string, ...modules: string[]): Promise<string | false> {
  const env = join(d.home, "workspaces", workspace, ".venv");
  if (existsSync(RICH) && !existsSync(env)) symlinkSync(RICH, env);
  if (!modules.length) return false;
  const w = await new Win(d, workspace, "rich.py").open();
  const [a] = await w.run("import " + modules.join(", "));
  w.say({ do: "end" });
  w.close();
  return a.phase === "failed" && `${a.text}. OCSR_RICH may name an environment that has it.`;
}

/** A package made by hand, as pip installs them: a zip file with modules and three files about it. Returns its file. */
export function wheel(
  dir: string,
  name: string,
  version: string,
  o: { files?: Record<string, string>; tag?: string; needs?: string[] } = {},
) {
  const [tag, about] = [o.tag ?? "py3-none-any", `${name}-${version}.dist-info`];
  const parts: Record<string, string> = {
    ...(o.files ?? { [`${name}/__init__.py`]: `version = "${version}"\n` }),
    [`${about}/METADATA`]: `Metadata-Version: 2.1\nName: ${name}\nVersion: ${version}\n${(o.needs ?? []).map((n) => `Requires-Dist: ${n}\n`).join("")}`,
    [`${about}/WHEEL`]: `Wheel-Version: 1.0\nGenerator: ocsr\nRoot-Is-Purelib: true\nTag: ${tag}\n`,
  };
  parts[`${about}/RECORD`] = [...Object.keys(parts), `${about}/RECORD`].map((p) => p + ",,\n").join("");
  const pack =
    "import sys, json, zipfile\nz = zipfile.ZipFile(sys.argv[1], 'w')\nfor k, v in json.loads(sys.argv[2]).items(): z.writestr(k, v)\nz.close()";
  mkdirSync(dir, { recursive: true });
  const file = join(dir, `${name}-${version}-${tag}.whl`);
  execFileSync("python3", ["-c", pack, file, JSON.stringify(parts)]);
  return file;
}
