// Somebody who stays beside one while one solves something: after every check one thing is said: where to look next, or what is worth knowing about what works.
import type { Checked } from "../../../../shared/practice";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";
import { sights } from "../../core/sights.svelte";
import { ide } from "../../ide/ide.svelte";
import { fetchDoc } from "../lesson/docs";
import { answers, asking } from "./ask.svelte";

class Beside {
  on = $derived(!!asking.using && !!prefs.ask?.beside);
  /** What was said about the last check of a file. */
  said = $state<{ path: string; text: string; live: boolean } | null>(null);
  private was = new Map<string, string>();
  private stop: AbortController | null = null;

  listen() {
    on("checked", (e: { path: string; result: Checked; file: string }) => void this.look(e.path, e.result, e.file));
  }
  /** Asked for, it begins with the check that is there. */
  async toggle(path: string, result?: Checked, file = path) {
    if (this.on) {
      this.stop?.abort();
      this.said = null;
      return asking.choose({ beside: false });
    }
    if (!(await asking.helped())) return;
    asking.choose({ beside: true });
    if (result) await this.look(path, result, file);
  }
  /** `file`: the program to look at. A lab has several, and is checked by its folder. */
  private async look(path: string, r: Checked, file: string) {
    const ws = desk.ws?.id;
    const text = (await ide.text(file)) ?? "";
    const key = `${ws}/${path}`;
    const before = this.was.get(key);
    this.was.set(key, text);
    // The same program again: the same thing would be said.
    if (this.on && before === text && this.said?.path === path && !this.said.live) return;
    this.stop?.abort();
    this.said = null;
    // Where the mistake is in somebody else's program is what one is looking for: help with that is on its page.
    if (!this.on || !ws || r.hunt || r.missing?.length || (!r.broken && !r.results.length)) return;
    const stop = (this.stop = new AbortController());
    this.said = { path, text: "", live: true };
    const said = this.said!;
    const task = r.ref ? await fetchDoc(r.ref).then((d) => plain(d.html), () => "") : ""; // prettier-ignore
    const numbered = (t: string) =>
      t
        .split("\n")
        .slice(0, 400)
        .map((l, i) => `${i + 1}  ${l}`)
        .join("\n");
    const parts = [
      { kind: "page" as const, title: r.title ?? "The exercise", text: task.slice(0, 7000) },
      ...(before !== undefined && before !== text
        ? [{ kind: "code" as const, title: `${file} at the check before`, text: numbered(before) }]
        : []),
      { kind: "code" as const, title: `${file} now`, text: numbered(text) },
      {
        kind: "tests" as const,
        title: `${r.passed} of ${r.total} pass`,
        text: r.broken
          ? [r.broken, ...(r.problems ?? []).slice(0, 5).map((p) => `${p.path}:${p.line} ${p.message}`)].join("\n")
          : (await sights.get("tests")?.get()) || "All of them pass.",
      },
    ].filter((p) => p.text);
    try {
      for await (const e of answers(ws, { question: "Their tests have just run.", parts, beside: true }, stop.signal)) {
        if (this.stop !== stop) return;
        if ("text" in e) said.text += e.text;
        else if ("error" in e) said.text = e.error;
      }
    } catch (e: any) {
      if (e.name !== "AbortError") said.text = e.message;
    } finally {
      said.live = false;
      if (!said.text && this.said === said) this.said = null;
    }
  }
}
export const beside = new Beside();
/** The words of a page of ours, without its signs. */
const plain = (html: string) =>
  new DOMParser().parseFromString(html, "text/html").body.textContent!.replace(/\n{3,}/g, "\n\n").trim(); // prettier-ignore
