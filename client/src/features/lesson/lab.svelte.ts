// The code of a lesson, alive. Each program gets a folder of its own in the workspace, with the files and the earlier
// blocks it needs, so that nothing you changed is ever overwritten and every block runs by itself.
import { alike, plain, same } from "../../../../shared/compare";
import type { Cell, Doc, RunState } from "../../../../shared/types";
import { api, enc } from "../../core/api";
import { can, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { compareWith } from "../../ide/compare";
import { ide } from "../../ide/ide.svelte";
type Files = {
  files: { path: string; text: string }[];
  copy: { from: string; to: string }[];
  main: string;
  note?: string;
  run: { args?: string; stdin?: string; options?: Record<string, any> };
  setup?: string[];
  packages?: string[];
};
export type Told = {
  busy?: boolean;
  /** The program is in the workspace. */ made?: boolean;
  /** You have changed it since. */ changed?: boolean;
  /** What the last run printed, compared with the lesson. */ ran?: "same" | "numbers" | "varies" | "other";
  text?: string;
};

export class Lab {
  told = $state<Record<string, Told>>({});
  private doc: Doc;
  private kept = new Map<string, Promise<Files>>();
  private stop: () => void;
  constructor(doc: Doc) {
    this.doc = doc;
    const off = [on("ran", (s) => void this.heard(s)), ide.onChange((path) => this.touched(path))];
    this.stop = () => off.forEach((f) => f());
  }
  close() {
    this.stop();
  }
  runs(c: Cell) {
    return c.mode === "run" || c.mode === "part";
  }
  /** "lessons/4.9-linked-structures/3" */
  folder(c: Cell) {
    const slug = this.doc.ref.split("/").pop()!;
    return `lessons/${this.doc.no ? this.doc.no + "-" : ""}${slug.slice(0, 48).replace(/-+$/, "")}/${c.no || c.id}`;
  }
  private files(c: Cell) {
    let p = this.kept.get(c.id);
    if (!p) {
      p = api.get<Files>(`/cell/${enc(this.doc.ref)}?cell=${c.id}`);
      this.kept.set(c.id, p);
      p.catch(() => this.kept.delete(c.id));
    }
    return p;
  }
  private set(c: Cell, t: Told) {
    this.told[c.id] = { ...this.told[c.id], ...t };
  }

  /** Puts the program in the workspace, unless it is there, and says how it is run. Returns the file to open. */
  private async make(c: Cell, fresh = false) {
    const folder = this.folder(c);
    const f = await api.post<Files>(`/cell/${enc(this.doc.ref)}`, {
      workspace: desk.ws!.id,
      folder,
      cell: c.id,
      fresh,
    });
    const path = `${folder}/${f.main}`;
    const r = f.run;
    if (!ide.known.has(path) || fresh) await ide.refresh();
    desk.set({
      ide: {
        ...desk.ws!.ide,
        run: {
          ...desk.ws!.ide.run,
          [path]: {
            ...(r.args ? { args: r.args } : {}),
            ...(r.stdin !== undefined ? { stdin: r.stdin, box: true } : {}),
            options: { ...r.options, ...(f.setup ? { setup: f.setup } : {}) },
          },
        },
      },
    });
    this.set(c, { made: true });
    if (f.note && fresh === false && !this.told[c.id]?.text) toast(f.note);
    return path;
  }
  private async doing<T>(c: Cell, f: () => Promise<T>) {
    if (this.told[c.id]?.busy) return;
    this.set(c, { busy: true });
    try {
      return await f();
    } catch (e) {
      fail(e);
    } finally {
      this.set(c, { busy: false });
    }
  }
  edit(c: Cell) {
    return this.doing(c, async () => ide.open(await this.make(c)));
  }
  /** Opens the program on the right and does something with it there: run, record, debug. Its tab gives way to that of the next
      block, unless somebody writes in it: a lesson has thirty of them. */
  go(c: Cell, command: string) {
    return this.doing(c, async () => {
      const path = await this.make(c);
      await ide.open(path, { focus: false, preview: true });
      this.set(c, { ran: undefined });
      if (can(command)) await run(command);
      else toast("This is not ready yet.");
    });
  }
  reset(c: Cell) {
    return this.doing(c, async () => {
      const f = await this.files(c);
      const folder = this.folder(c);
      const old: Record<string, string> = {};
      const now: Record<string, string> = {};
      for (const x of f.files) {
        const p = `${folder}/${x.path}`;
        now[p] = x.text;
        if (ide.known.has(p)) old[p] = await ide.text(p);
      }
      await ide.write(now, { over: true, open: false, why: "Back to the lesson's version" });
      this.set(c, { changed: false });
      toast("Back to the lesson's version", {
        action: {
          label: "Undo",
          run: () => void ide.write(old, { over: true, open: false }).then(() => this.set(c, { changed: true }), fail),
        },
      });
    });
  }
  async copy(c: Cell) {
    await navigator.clipboard.writeText(c.code);
  }
  compare(c: Cell) {
    const path = `${this.folder(c)}/output`;
    compareWith(`lesson-output:${c.id}`, "Output compared", {
      path: path + ".txt",
      left: { label: "In the lesson", text: plain(c.output ?? "") + "\n" },
      right: { label: "Your run", text: plain(this.told[c.id]?.text ?? "") + "\n" },
    });
  }

  private of(path: string) {
    return this.doc.cells.find((c) => path.startsWith(this.folder(c) + "/"));
  }
  /** The run part says how a program ended; what it printed is fetched and laid beside what the lesson shows. */
  private async heard(s: RunState) {
    const c = s.path && this.of(s.path);
    if (!c || !desk.ws) return;
    try {
      const { text } = await api.get<{ text: string }>(`/run/${desk.ws.id}/output`);
      const varies = c.attrs.check === "skip";
      this.set(c, {
        text,
        ran:
          c.output === undefined
            ? undefined
            : same(text, c.output, c.attrs, s)
              ? "same"
              : varies
                ? "varies"
                : alike(text, c.output, c.attrs, s.lang)
                  ? "numbers"
                  : "other",
      });
    } catch {
      /* the output panel has it; only the comparison is missing */
    }
  }
  private timers = new Map<string, number>();
  private touched(path: string) {
    const c = this.of(path);
    if (!c) return;
    clearTimeout(this.timers.get(c.id));
    this.timers.set(
      c.id,
      window.setTimeout(() => void this.look(c), 400),
    );
  }
  /** Whether the program in the workspace is still the lesson's. */
  async look(c: Cell) {
    const f = await this.files(c).catch(() => null);
    if (!f) return;
    const folder = this.folder(c);
    let changed = false;
    let made = false;
    for (const x of f.files) {
      const p = `${folder}/${x.path}`;
      if (!ide.known.has(p)) continue;
      made = true;
      if ((await ide.text(p).catch(() => x.text)) !== x.text) changed = true;
    }
    if (made) this.set(c, { made, changed });
  }
  /** For the blocks you worked on before. */
  async recall() {
    const base = this.doc.cells[0] && this.folder(this.doc.cells[0]).replace(/[^/]+$/, "");
    if (!base || ![...ide.known.keys()].some((p) => p.startsWith(base))) return;
    for (const c of this.doc.cells) if (this.runs(c) && ide.known.has(this.folder(c))) await this.look(c);
  }
}
