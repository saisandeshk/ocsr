// The repository on the desk: what changed, what the next commit takes, and the way to the other side.
import type { Before, Change, Repo } from "../../../../shared/git";
import { api, enc, type ApiError } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { compareHead, compareWith } from "../../ide/compare";
import { git } from "../../ide/git.svelte";
import { ide } from "../../ide/ide.svelte";
import { terminals } from "../terminal/terminals.svelte";

export type Side = "staged" | "open";
const count = (n: number, one: string, many = one + "s") => `${n.toLocaleString("en")} ${n === 1 ? one : many}`;
const nameOf = (p: string) => p.split("/").pop()!;

class Changes {
  repo = $state.raw<Repo | null>(null);
  message = $state("");
  doing = $state<"" | "commit" | "push" | "pull">("");
  /** Counts up when the message box should have the cursor. */ asked = $state(0);
  private chosen = $state<string | null>(null);
  /** The repository of the file in front, unless another one was chosen. */
  root = $derived.by(() => {
    const all = git.repos.map((r) => r.root);
    if (this.chosen !== null && all.includes(this.chosen)) return this.chosen;
    return all.find((r) => !r || ide.active?.startsWith(r + "/")) ?? all[0] ?? "";
  });
  /** With nothing staged, a commit takes everything. */
  all = $derived(!this.repo?.staged.length);
  taking = $derived(this.all ? (this.repo?.open.length ?? 0) : this.repo!.staged.length);
  private turn = 0;

  private url(rest = "") {
    return `/workspaces/${desk.ws!.id}/git${rest}`;
  }
  private get slot() {
    return `message:${desk.ws?.id}:${this.root}`;
  }
  choose(root: string) {
    this.chosen = root;
  }
  async load() {
    const id = desk.ws?.id;
    const root = this.root;
    const n = ++this.turn;
    if (!id || !git.repos.length) return void (this.repo = null);
    const r = await api.get<Repo>(this.url(`/repo?root=${encodeURIComponent(root)}`)).catch(() => null);
    if (n !== this.turn || desk.ws?.id !== id) return;
    // A merge comes with a message of its own.
    if (r?.under?.message && !this.repo?.under && !this.message) this.message = r.under.message;
    this.repo = r;
  }
  private async do<T extends object = object>(what: string, o: object = {}) {
    const id = desk.ws!.id;
    this.turn++;
    try {
      const r = await api.post<Repo & T>(this.url("/" + what), { root: this.root, ...o });
      this.turn++;
      if (desk.ws?.id === id) this.repo = r;
      return r;
    } catch (e) {
      void this.load();
      throw e;
    }
  }
  /** What went wrong, and a terminal with the command in it where only that helps. */
  wrong = (e: unknown) => {
    const { type, message } = e as ApiError;
    if (!type) return fail(e);
    toast(message, { kind: "bad", ms: 15_000, action: { label: "Open a terminal", run: () => void this.type(type) } });
  };
  /** Puts a command into a new terminal and leaves the last word to the owner. */
  async type(text: string) {
    const at = this.root ? `cd '${this.root.replaceAll("'", "'\\''")}' && ` : "";
    await terminals.load();
    await terminals.open({ type: at + text, name: "git" });
    ide.show("terminal");
  }

  /** Shown at once; the server says it again a moment later. */
  private move(from: Side, paths?: string[]) {
    const r = this.repo!;
    const to: Side = from === "open" ? "staged" : "open";
    const hit = (c: Change) => !paths || paths.includes(c.path);
    const turned = (c: Change): Change => ({
      ...c,
      state: c.state === "U" ? "A" : c.state === "A" ? "U" : c.state === "C" || c.state === "R" ? "M" : c.state,
    });
    const moved = r[from].filter(hit).map(turned);
    const there = new Set(moved.map((c) => c.path));
    this.repo = {
      ...r,
      [from]: r[from].filter((c) => !hit(c)),
      [to]: [...r[to].filter((c) => !there.has(c.path)), ...moved].sort((a, b) => a.path.localeCompare(b.path)),
    };
  }
  async stage(paths?: string[]) {
    await this.save(paths);
    this.move("open", paths);
    await this.do("stage", { paths }).catch(this.wrong);
  }
  async unstage(paths?: string[]) {
    const names =
      paths && this.repo!.staged.filter((c) => paths.includes(c.path)).flatMap((c) => [c.path, c.from ?? []]);
    this.move("staged", paths);
    await this.do("unstage", { paths: names?.flat() }).catch(this.wrong);
  }
  private save(paths?: string[]) {
    if (!paths) return ide.saveAll();
    return Promise.all(paths.map((p) => ide.docs.all.get(p)).map((d) => d?.dirty && ide.docs.push(d).catch(fail)));
  }
  private async seen(paths: string[]) {
    await ide.refresh();
    await Promise.all(paths.map((p) => ide.docs.look(p)));
  }
  async discard(paths: string[]) {
    try {
      await this.save(paths);
      const { before } = await this.do<{ before: Before[] }>("discard", { paths });
      await this.seen(paths);
      const what = paths.length === 1 ? nameOf(paths[0]) : count(paths.length, "file");
      toast(`${what} ${paths.length === 1 ? "is" : "are"} as in the last commit`, {
        ms: 12_000,
        action: { label: "Undo", run: () => void this.undo(before) },
      });
    } catch (e) {
      this.wrong(e);
    }
  }
  private async undo(before: Before[]) {
    try {
      for (const b of before)
        if (b.version) await api.post(`/history/${desk.ws!.id}/restore`, { id: b.version });
        else await api.post(`/workspaces/${desk.ws!.id}/files`, { do: "delete", path: b.path });
      await this.seen(before.map((b) => b.path));
    } catch (e) {
      fail(e);
    }
    await this.load();
  }

  ask() {
    this.asked++;
  }
  async commit() {
    const text = this.message.trim();
    if (this.doing || !this.repo) return;
    if (!text) return this.ask();
    if (!this.taking && !this.repo.under) return;
    this.doing = "commit";
    try {
      await ide.saveAll();
      const all = this.all;
      const { made } = await this.do<{ made: string }>("commit", { message: text, all });
      this.message = "";
      toast(`Committed “${text.split("\n")[0]}”`, {
        kind: "ok",
        action: { label: "Take it back", run: () => void this.back(made, text, all) },
      });
    } catch (e) {
      this.wrong(e);
    } finally {
      this.doing = "";
    }
  }
  private async back(hash: string, text: string, all: boolean) {
    try {
      await this.do("uncommit", { hash, all });
      this.message ||= text;
      this.ask();
    } catch (e) {
      this.wrong(e);
    }
  }
  async push() {
    if (this.doing) return;
    this.doing = "push";
    try {
      const r = await this.do("push");
      toast(`Pushed to ${r.upstream || r.remote}`, { kind: "ok" });
    } catch (e) {
      this.wrong(e);
    } finally {
      this.doing = "";
    }
  }
  async pull() {
    if (this.doing) return;
    this.doing = "pull";
    try {
      await ide.saveAll();
      const had = new Set(this.repo?.commits.map((c) => c.hash));
      const { commits } = await this.do("pull");
      const n = commits.findIndex((c) => had.has(c.hash));
      toast(n ? `Pulled ${n < 0 ? "many commits" : count(n, "commit")}` : "Nothing new there", { kind: "ok" });
    } catch (e) {
      this.wrong(e);
    } finally {
      this.doing = "";
    }
  }
  async start() {
    try {
      await api.post(this.url());
      await git.refresh();
      ide.show("changes");
      await this.load();
      this.ask();
    } catch (e) {
      this.wrong(e);
    }
  }
  async switch(name: string, make = false) {
    try {
      await ide.saveAll();
      await this.do("switch", { name, make });
      await ide.refresh();
      toast(make ? `Made ${name}, and on it now` : `On ${name} now`);
    } catch (e) {
      this.wrong(e);
    }
  }

  /** The change itself, in the editor: the file beside what it was. */
  async show(c: Change, side: Side, focus = false) {
    const url = (which: string, p: string) => this.url(`/${which}/${p.split("/").map(encodeURIComponent).join("/")}`);
    const text = async (which: string, p: string) => (await api.get<{ text: string | null }>(url(which, p))).text;
    const file = nameOf(c.path);
    try {
      if (c.state === "C") {
        await ide.open(c.path, { focus });
        const at =
          ide.tab?.doc
            ?.text()
            .split("\n")
            .findIndex((l) => l.startsWith("<<<<<<<")) ?? -1;
        if (at >= 0) ide.reveal(at + 1);
        return;
      }
      const both = side === "open" && this.repo!.staged.some((x) => x.path === c.path);
      const rest = side === "staged" && this.repo!.open.some((x) => x.path === c.path);
      if (c.state === "U" || (c.state === "A" && !rest)) return await ide.open(c.path, { focus });
      if (c.state !== "D" && !both && !rest && !c.from) return await compareHead(c.path, undefined, focus);
      const old = both ? await text("staged", c.path) : c.state === "A" ? "" : await text("head", c.from ?? c.path);
      const now = c.state === "D" ? "" : rest ? await text("staged", c.path) : undefined;
      if (old === null || now === null) return await ide.open(c.path, { focus });
      compareWith(
        `${side}:${c.path}`,
        `${file}: ${both ? "not staged" : c.state === "D" ? "deleted" : rest ? "staged" : "changes"}`,
        {
          path: c.path,
          left: { label: both ? "Staged" : c.from ? `Last commit, ${nameOf(c.from)}` : "Last commit", text: old },
          right: now === undefined ? undefined : { label: c.state === "D" ? "Deleted" : "Staged", text: now },
        },
        focus,
      );
    } catch (e) {
      fail(e);
    }
  }
  async showCommit(hash: string) {
    try {
      const { text } = await api.get<{ text: string }>(
        this.url(`/commit/${hash}?root=${encodeURIComponent(this.root)}`),
      );
      await this.read(hash, this.repo?.commits.find((c) => c.hash === hash)?.title ?? hash.slice(0, 7), text);
    } catch (e) {
      fail(e);
    }
  }
  private read(hash: string, title: string, text: string, line?: number) {
    return ide.openVirtual("commit:" + hash, {
      title: title.length > 32 ? title.slice(0, 30).trimEnd() + "…" : title,
      text,
      lang: "diff",
      line,
      focus: !!line,
    });
  }
  /** Why the line with the cursor is as it is: the commit that wrote it, at that place. */
  async origin() {
    const path = ide.active!;
    try {
      await ide.saveAll();
      const line = ide.editor?.getPosition()?.lineNumber ?? 1;
      const c = await api.get<{ hash: string | null; title: string; text: string; line?: number }>(
        this.url(`/origin/${enc(path)}?line=${line}`),
      );
      if (c.hash) await this.read(c.hash, c.title, c.text, c.line ?? 1);
      else toast("This line is not in a commit yet");
    } catch (e) {
      fail(e);
    }
  }

  listen() {
    on("desk", () => {
      this.repo = null;
      this.chosen = null;
    });
    $effect.root(() => {
      // A message that is half written waits for its commit, whatever happens to the window.
      let slot = "";
      let taught = false;
      $effect(() => {
        if (!git.repos.length || !ide.monaco || taught) return;
        taught = true;
        void import("./conflicts.svelte").then((m) => m.teach(ide.monaco!));
      });
      $effect(() => {
        const now = this.slot;
        const text = this.message;
        if (now !== slot) {
          slot = now;
          this.message = localStorage.getItem(now) ?? "";
        } else if (text) localStorage.setItem(now, text);
        else localStorage.removeItem(now);
      });
    });
  }
}
export const changes = new Changes();
