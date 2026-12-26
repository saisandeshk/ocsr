// The shells of the workspace: which there are, which is in front. The server owns them; this window only looks at them.
import type { TerminalInfo } from "../../../../shared/types";
import { api } from "../../core/api";
import { claims } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import type { Screen } from "./screen";
import { get, mayGet } from "../run/libraries";
import { packagesIn } from "../run/packages";

class Terminals {
  list = $state.raw<TerminalInfo[]>([]);
  front = $state("");
  finding = $state(false);
  renaming = $state("");
  shown = $derived(this.list.find((t) => t.id === this.front) ?? this.list[0] ?? null);
  screens = new Map<string, Screen>();
  private ws = "";
  /** The workspace whose list has come. */
  private known = "";
  private opening = false;
  private focusNext = false;
  /** What is typed into a shell the moment it is there. */
  private first = new Map<string, string>();

  async load(make = false) {
    const id = desk.ws?.id;
    if (!id) return;
    if (this.ws !== id) {
      this.ws = id;
      this.list = [];
      this.front = desk.ws!.ide.terminal ?? "";
    }
    try {
      // The server says when one comes or goes, so what is known here is so.
      if (!make || this.known !== id) {
        const l = await api.get<TerminalInfo[]>(`/terminals/${id}`);
        if (desk.ws?.id !== id) return;
        this.list = l;
        this.known = id;
      }
      if (!this.list.length && make) await this.open();
    } catch (e) {
      fail(e);
    }
  }
  /** `still` leaves the keyboard where it is. */
  async open(o: { type?: string; name?: string; still?: boolean } = {}) {
    const id = desk.ws?.id;
    if (!id || this.opening) return;
    this.opening = true;
    try {
      const t = await api.post<TerminalInfo>(`/terminals/${id}`, {});
      if (o.type) this.first.set(t.id, o.type);
      if (!this.list.some((x) => x.id === t.id)) this.list = [...this.list, t];
      this.focusNext = !o.still;
      this.pick(t.id, !o.still);
      if (o.name) void this.rename(t.id, o.name);
      return t.id;
    } catch (e) {
      fail(e);
    } finally {
      this.opening = false;
    }
  }
  /** Puts commands at a prompt and leaves Enter to the owner: in the shell in front when that has nothing to do, else in a new
   *  one. `folder`: where in the workspace they belong. */
  async put(text: string, folder = "") {
    // A key that is written into a text could press Enter by itself.
    const lines = text
      .replace(/\r\n?/g, "\n")
      .replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f]/g, "")
      .trim()
      .split("\n");
    // On a machine where one is no administrator, such a line would only fail. The desk gets the same for this account alone.
    const packages = packagesIn(lines);
    if (packages && (await mayGet())) return void (await get("=" + packages.join(",")));
    await this.load();
    const w = desk.ws!;
    const front = this.shown;
    const now = front && (await api.get<{ busy: string; cwd: string }>(`/terminals/${w.id}/${front.id}`));
    const idle = !!now && !now.busy;
    const [at, to] = [idle ? now.cwd : w.dir!, folder ? `${w.dir}/${folder}` : w.dir!];
    const cd =
      at === to || (!folder && idle)
        ? ""
        : `cd '${(to.startsWith(at + "/") ? to.slice(at.length + 1) : to).replaceAll("'", "'\\''")}'`;
    const all =
      lines.length > 1 ? [cd, ...lines].filter(Boolean).join("\n") : [cd, lines[0]].filter(Boolean).join(" && ");
    // Several lines come as one paste: the shell shows them, and waits.
    const type = lines.length > 1 ? `\x1b[200~${all}\x1b[201~` : all;
    ide.show("terminal");
    if (!idle) return void (await this.open({ type }));
    await api.patch(`/terminals/${w.id}/${front!.id}`, { type });
    this.pick(front!.id);
  }
  /** Taken once, by the shell that has just been drawn. */
  typed(id: string) {
    const t = this.first.get(id);
    this.first.delete(id);
    return t;
  }
  wanted() {
    const f = this.focusNext && this.asked;
    this.focusNext = false;
    return f;
  }
  pick(id: string, focus = true) {
    this.front = id;
    if (!focus) this.touched = 0;
    this.finding = false;
    if (desk.ws && desk.ws.ide.terminal !== id) desk.set({ ide: { ...desk.ws.ide, terminal: id } });
    if (focus) requestAnimationFrame(() => this.screens.get(id)?.focus());
  }
  step(d: number) {
    const i = this.list.findIndex((t) => t.id === this.shown?.id);
    const n = this.list[(i + d + this.list.length) % this.list.length];
    if (n) this.pick(n.id);
  }
  async rename(id: string, name: string) {
    this.renaming = "";
    if (!name.trim() || name === this.list.find((t) => t.id === id)?.name) return;
    try {
      await api.patch(`/terminals/${desk.ws!.id}/${id}`, { name });
    } catch (e) {
      fail(e);
    }
  }
  /** A shell with something running in it is not closed by accident. */
  async close(id: string, sure = false) {
    const w = desk.ws!.id;
    try {
      if (!sure) {
        const { busy } = await api.get<{ busy: string }>(`/terminals/${w}/${id}`);
        if (busy)
          return void toast(`${busy} is still running in this terminal`, {
            action: { label: "End it", run: () => void this.close(id, true) },
          });
      }
      const i = this.list.findIndex((t) => t.id === id);
      await api.del(`/terminals/${w}/${id}`);
      this.list = this.list.filter((t) => t.id !== id);
      const next = this.list[Math.min(i, this.list.length - 1)];
      if (next) this.pick(next.id);
      else if (ide.panel === "terminal") {
        ide.toggle("terminal");
        ide.editor?.focus();
      }
    } catch (e) {
      fail(e);
    }
  }
  get screen() {
    return this.shown ? this.screens.get(this.shown.id) : undefined;
  }
  get focused() {
    return !!this.screen?.focused;
  }
  /** The keyboard goes to a terminal when someone goes there, not when a workspace opens with one in it. */
  private touched = 0;
  get asked() {
    return performance.now() - this.touched < 700;
  }
  listen() {
    for (const e of ["pointerdown", "keydown"] as const)
      addEventListener(e, () => (this.touched = performance.now()), true);
    on("desk", () => {
      this.list = [];
      this.ws = "";
      this.front = "";
      void this.load();
    });
    // Some may have ended meanwhile, and all of them when the server was started again.
    on("reconnected", () => {
      this.known = "";
      void this.load(ide.panel === "terminal");
    });
    on("terminals", (e: { workspace: string; list: TerminalInfo[] }) => {
      if (e.workspace !== desk.ws?.id) return;
      const had = this.list.length;
      const i = this.list.findIndex((t) => t.id === this.shown?.id);
      const id = this.focused && this.shown!.id;
      this.list = e.list;
      if (had && !e.list.length && ide.panel === "terminal") {
        ide.toggle("terminal");
        ide.editor?.focus();
      }
      // A shell that ends under the hands leaves the keyboard to its neighbour.
      else if (id && !e.list.some((t) => t.id === id)) this.pick(e.list[Math.min(i, e.list.length - 1)].id);
    });
    // The keys a shell lives by go to the shell. A program that fills the screen (vim, htop) gets the function keys as well.
    claims.add((c, e) => {
      const s = this.screen;
      const at = e.target as HTMLElement | null;
      if (c === "Mod+Shift+F") return !!at?.closest?.(":is(.shell, .out) .xterm"); // looks through what is printed there
      if (!s || !at?.closest?.(".shell .xterm")) return false;
      if (/^Mod\+Backquote$|^Mod\+Shift\+|^Mod\+(K|Enter|,|Tab|PageUp|PageDown)$|^Alt\+\d$/.test(c)) return false;
      return /^(Mod|Alt)\+[^+]+$/.test(c) || /^(Mod\+)?(Alt\+)?Arrow/.test(c) || (s.full && /^(Shift\+)?F\d+$/.test(c));
    });
  }
}
export const terminals = new Terminals();
