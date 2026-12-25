// A window on the cells of one file, over the same socket the real one uses.
import assert from "node:assert/strict";
import { WebSocket } from "ws";
import { change, type Asks, type CellState, type Named, type Said, type SessionState } from "../../shared/cells.ts";
import { patience, type Desk } from "./desk.ts";

/** A window on one file, without the window. */
export class Win {
  cells = new Map<string, CellState>();
  session: SessionState = { phase: "none" };
  same: Record<string, string> = {};
  names: Named[] = [];
  fails: string[] = [];
  /** Each time results went into the file. */ at: [number, number][] = [];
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
      if (m.session) this.session = m.session;
      if (m.names) this.names = m.names;
      if (m.fail) this.fails.push(m.fail);
      if (m.at) this.at.push(m.at);
    });
  }
  /** `keys`: for cells that are not code. */
  async open(sources: string[] = [], keys: (string | undefined)[] = []) {
    await new Promise((r, f) => (this.ws.once("open", r), this.ws.once("error", f)));
    this.ids = sources.map(() => `w${++this.n}-${Math.random().toString(36).slice(2)}`);
    this.say({
      do: "cells",
      first: true,
      cells: sources.map((s, i) => ({ id: this.ids[i], key: keys[i] ?? `code\0\0${s}` })),
    });
    await this.until(() => this.heard);
    return this;
  }
  private get heard() {
    return this.ws.listenerCount("message") > 0 && this.session !== undefined && this.first;
  }
  private first = false;
  say(m: Asks) {
    if (m.do === "cells") this.ws.once("message", () => (this.first = true));
    this.ws.send(JSON.stringify(m));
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
