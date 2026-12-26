// The last run that was watched: heard from the server while it goes on, filtered, and tied to the lines of the editor.
import type { Call, Kind, News, Spot } from "../../../../shared/kernel";
import { langOf } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { socket } from "../../core/line";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { draw, rows, sorts, tops } from "./lanes";
import { Story } from "./story";

const NAMES: [Kind, string][] = [
  ["files", "Files"],
  ["network", "Network"],
  ["processes", "Processes"],
  ["memory", "Memory"],
  ["waiting", "Waiting"],
  ["failures", "Failures"],
];
const unpack = async (d: ArrayBuffer) =>
  new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream("gzip"))).text();

class Watcher {
  story = new Story();
  /** Counts up with everything that is heard: the story itself is not looked at for changes. */
  version = $state(0);
  /** Why nothing can be watched here, or that something is fetched first. */
  able = $state.raw<{ say?: string; gets?: true }>({});
  /** The server has told what there is, if anything. */
  known = $state(false);
  away = $state(false);
  kind = $state<Kind | "all">("all");
  search = $state("");
  pid = $state<number | null>(null);
  house = $state(false);
  opened = $state.raw<ReadonlySet<number>>(new Set());
  chosen = $state<number | null>(null);
  /** The view is to go there. */
  goal = $state.raw<{ id: number } | null>(null);
  private ws: WebSocket | null = null;
  private id = "";
  private tries = 0;
  private timer = 0;
  private turn = Promise.resolve();
  /** Files that were changed since they ran: their counts would stand at the wrong lines. */
  private stale = $state.raw<ReadonlySet<string>>(new Set());
  /** Watching was asked for here, and nothing has begun yet. */
  private asked = false;

  run = $derived.by(() => {
    void this.version;
    return this.story.run;
  });
  rows = $derived.by(() => {
    void this.version;
    const { kind, search, pid, house, opened: open } = this;
    return rows(this.story, { kind, search, pid, house, open });
  });
  drawing = $derived(draw(this.rows, this.story));
  tops = $derived(tops(this.rows));
  call = $derived.by(() => {
    void this.version;
    return this.story.call(this.chosen ?? undefined);
  });
  /** The kinds there are in this run. */
  kinds = $derived.by(() => {
    void this.version;
    const n = new Map<Kind, number>();
    for (const c of this.story.calls)
      if (c.fold === undefined && !c.house) for (const k of sorts(c)) n.set(k, (n.get(k) ?? 0) + 1);
    return [
      { value: "all" as const, label: "All" },
      ...NAMES.filter(([k]) => n.has(k) || k === this.kind).map(([value, label]) => ({ value, label })),
    ];
  });
  /** Whether the library's own calls are left out of what is seen. */
  hides = $derived.by(() => {
    void this.version;
    return this.story.calls.some((c) => c.house);
  });

  can = (path: string | null | undefined): path is string => !!path && langOf(path) !== "sql";
  watch(path = this.can(runner.path) ? runner.path : this.run?.path) {
    if (!this.can(path)) return;
    this.asked = true;
    return runner.run(path, { watch: true });
  }

  /* ── The connection ────────────────────────────────────────────────────── */

  private connect() {
    const id = desk.ws!.id;
    clearTimeout(this.timer);
    this.id = id;
    this.turn = Promise.resolve();
    const ws = (this.ws = socket(`/ws/kernel/${id}`));
    ws.binaryType = "arraybuffer";
    ws.onopen = () => {
      this.tries = 0;
      this.away = false;
    };
    ws.onmessage = ({ data }) => {
      // Unpacking takes a moment, and what comes after it has to wait for it.
      this.turn = this.turn.then(async () => {
        const m = JSON.parse(typeof data === "string" ? data : await unpack(data)) as News | { calls?: undefined };
        if (this.ws === ws) this.hear(m.calls ? m : null);
      });
    };
    ws.onclose = () => {
      if (this.ws !== ws || desk.ws?.id !== id) return;
      this.away = !!this.story.run && !this.story.run.done;
      this.timer = window.setTimeout(() => this.connect(), Math.min(8000, 300 * 1.7 ** this.tries++));
    };
  }
  private leave() {
    const ws = this.ws;
    this.ws = null;
    this.id = "";
    ws?.close();
    clearTimeout(this.timer);
    this.fresh();
    this.story = new Story();
    this.known = this.away = this.asked = false;
    this.version++;
  }
  private hear(n: News | null) {
    this.known = true;
    if (n) {
      if (n.all && n.run?.id !== this.story.run?.id) this.fresh();
      this.story.apply(n);
    }
    this.version++;
  }
  private fresh() {
    this.kind = "all";
    this.search = "";
    this.pid = this.chosen = this.goal = null;
    this.opened = new Set();
    this.stale = new Set();
  }

  /* ── Choosing ──────────────────────────────────────────────────────────── */

  /** The line of the reader's own that a call came from. */
  spot = (c: Call): Spot | undefined => this.story.places[c.place ?? -1]?.[0];
  /** `show`: the list goes there too. */
  choose(id: number | null, show = false) {
    this.chosen = id;
    clearTimeout(this.later);
    const c = this.story.call(id ?? undefined);
    if (!c) return;
    if (show) {
      this.reveal(c);
      this.goal = { id: c.id };
    }
    const at = this.spot(c);
    // Whoever holds a key down passes many lines.
    if (at) this.later = window.setTimeout(() => this.go(at), 70);
  }
  private later = 0;
  go([path, line]: Spot, focus = false) {
    void ide.open(path, focus ? { line } : { line, focus: false, preview: true, still: true });
  }
  /** Takes away whatever hides a call. */
  private reveal(c: Call) {
    if (this.rows.some((r) => r.c === c)) return;
    if (this.pid && this.story.main(c.pid) !== this.pid) this.pid = null;
    this.kind = "all";
    this.search = "";
    if (c.house) this.house = true;
    if (c.fold !== undefined) this.opened = new Set([...this.opened, c.fold]);
  }
  fold(id: number, open = !this.opened.has(id)) {
    const all = new Set(this.opened);
    if (open) all.add(id);
    else all.delete(id);
    this.opened = all;
  }
  /** The calls of a line, one after the other. */
  line(path: string, line: number) {
    const all = this.story.calls.filter((c) => {
      const at = this.spot(c);
      return at && at[0] === path && at[1] === line && !c.house && c.fold === undefined;
    });
    if (!all.length) return;
    ide.show("kernel");
    this.choose((all.find((c) => c.id > (this.chosen ?? 0)) ?? all[0]).id, true);
  }

  listen() {
    ide.onEditor((_, e) => {
      e.onMouseDown((at) => {
        const m = e.getModel();
        const path = m && ide.pathOf(m.uri);
        if (path && at.event.leftButton && at.target.element?.classList.contains("kernel-count"))
          this.line(path, at.target.position!.lineNumber);
      });
    });
    ide.onChange((path) => {
      if (this.story.lines.has(path) && !this.stale.has(path)) this.stale = new Set([...this.stale, path]);
    });
    on("desk", () => this.id && this.leave());
    $effect.root(() => {
      const wanted = $derived(ide.panel === "kernel");
      $effect(() => {
        const id = desk.ws?.id;
        if (this.id && id !== this.id) this.leave();
        if (id && !this.id && (wanted || runner.state?.kernel)) this.connect();
      });
      $effect(() => {
        if (wanted)
          void api.get<typeof this.able>("/kernel").then(
            (a) => (this.able = a),
            () => {},
          );
      });
      // A program that could not even be built has nothing to show here. What the compiler says stands in the output.
      $effect(() => {
        const s = runner.state;
        if (s?.kernel) this.asked = false;
        else if (s?.phase === "done" && s.id && this.asked) {
          this.asked = false;
          if (ide.panel === "kernel") ide.show("output");
        }
      });
      $effect(() => {
        void this.version;
        ide.unmark("kernel");
        if (!wanted) return;
        for (const [path, lines] of this.story.lines)
          if (!this.stale.has(path))
            ide.mark(
              "kernel",
              path,
              [...lines].map(([line, n]) => ({
                line,
                after: `${n.toLocaleString("en")} ${n === 1 ? "call" : "calls"}`,
                afterClass: "kernel-count",
              })),
            );
      });
      $effect(() => {
        const at = wanted && this.call && this.spot(this.call);
        ide.unmark("kernel-line");
        if (at && !this.stale.has(at[0]))
          ide.mark("kernel-line", at[0], [{ line: at[1], whole: true, class: "kernel-at" }]);
      });
    });
  }
}
export const watcher = new Watcher();
