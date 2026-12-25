// Which Python runs the file in front. The desk takes the first that has what the file imports; here one sees which that is and can
// choose another for the whole workspace.
import { imports, type Known, type Which } from "../../../../shared/python";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import type { Item } from "../../ui/Menu.svelte";

/** One that came with the machine or the desk, and has no name of its own. */
const usual = (k: Known) => /^the desk's|^this machine's/.test(k.name);
const missing = (k: Known) => (k.missing?.length ? `no ${k.missing.slice(0, 2).join(", ")}` : "");
class Python {
  which = $state.raw<Which | null>(null);
  /** What a program that wants something new does not find in it. */
  private key = "";
  private all: Known[] = [];
  private get asks() {
    const path = ide.active ?? "";
    const modules = imports(ide.tab?.doc?.model.getValue() ?? "").sort();
    return { path, modules, key: [desk.ws?.id, path.slice(0, path.lastIndexOf("/") + 1), ...modules].join("\n") };
  }
  constructor() {
    // What was installed may be all that another one had more.
    for (const news of ["packages", "reconnected"]) on(news, () => void this.look(true));
    on("python", (e) => e.phase === "ready" && void this.look(true));
  }
  /** Called when another file is in front, and when its text has changed: it asks only if that makes a difference. */
  async look(again = false) {
    if (ide.lang !== "python" || !desk.ws) return;
    const { path, modules, key } = this.asks;
    if (key === this.key && !again) return;
    this.key = key;
    const w = await this.get(path, modules).catch(() => null);
    if (this.key === key) this.which = w;
  }
  private get = (path: string, modules: string[], all = "") =>
    api.get<Which>(
      `/python/${desk.ws!.id}?path=${encodeURIComponent(path)}&modules=${modules.join(",")}${all && "&all=1"}`,
    );
  /** Asks what there is, for the menu. */
  async list() {
    const { path, modules } = this.asks;
    const w = await this.get(path, modules, "all");
    this.all = w.all ?? [];
    this.which = w;
  }
  items(then?: () => void): Item[] {
    const w = this.which;
    if (!w) return [];
    return [
      { heading: "What runs this workspace" },
      {
        label: "Whichever has what a file imports",
        checked: !w.chosen,
        run: () => void this.choose(undefined, then),
      },
      ...this.all.map((k) => ({
        label: usual(k) ? k.name.replace(/^t/, "T") : k.name,
        note: [k.version, missing(k)].filter(Boolean).join(", "),
        checked: w.chosen && k.python === w.python,
        run: () => void this.choose(k.python, then),
      })),
    ];
  }
  private async choose(python?: string, then?: () => void) {
    try {
      await api.put(`/python/${desk.ws!.id}`, { python });
      desk.ws!.python = python;
      await this.look(true);
      then?.();
    } catch (e) {
      fail(e);
    }
  }
}
export const python = new Python();
/** "Python 3.12 · ml". One that the reader has made has a name. */
export const called = (w: Which) =>
  `Python ${w.version.replace(/^(\d+\.\d+).*/, "$1")}` + (usual(w) || w.course ? "" : ` · ${w.name}`);
/** Which one that is, in a sentence. */
export const says = (w: Which) =>
  `${w.python} runs this file.` + (w.course ? ` It belongs to the course ${w.name}.` : "");
