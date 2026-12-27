// The time machine in the window: one recording at a time, the moment that is shown, and what that moment draws in the
// editor. The recording is decoded here, so moving through it never waits for the network.
import type { Ask, Tell } from "../../../../shared/trace/protocol";
import { traced } from "../../../../shared/trace/protocol";
import type { NativeTimeline } from "../../../../shared/trace/native";
import type { ObjectTimeline } from "../../../../shared/trace/objects";
import type { State, Timeline, Value } from "../../../../shared/trace/timeline";
import { langOf } from "../../../../shared/syntax";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { socket } from "../../core/line";
import { fail, toast } from "../../core/toast.svelte";
import { atEnds } from "../../ide/ends";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { said } from "./say";

export type Phase = "idle" | "building" | "recording" | "ready" | "failed";
export const speeds = [0.5, 1, 2, 4, 8, 20];
/** What reads recordings comes with the first one. */
let readers: { native: typeof NativeTimeline; objects: typeof ObjectTimeline } | undefined;
const reading = async () =>
  (readers ??= await Promise.all([
    import("../../../../shared/trace/native"),
    import("../../../../shared/trace/objects"),
  ]).then(([n, o]) => ({ native: n.NativeTimeline, objects: o.ObjectTimeline })));
/** Moments a second at speed 1: slow enough to look at each. */
const PACE = 2.2;

/** A test that is watched: which one, and what it says about the result. */
export type Watched = {
  id: string;
  name: string;
  call?: string;
  got?: string;
  want?: string;
  error?: string;
  /** What it is called with, for a problem with cases. */ input?: Record<string, unknown>;
};

class Machine {
  phase = $state<Phase>("idle");
  /** The program that was recorded, and why it could not be: a sentence, and what the compiler said. */
  path = $state<string | null>(null);
  message = $state("");
  log = $state("");
  /** Not the program by itself, but one of its tests. */
  test = $state.raw<Watched | null>(null);
  timeline = $state.raw<Timeline | null>(null);
  /** Grows with what arrives: a timeline is not replaced as it gets longer. */
  version = $state(0);
  /** Which stop is shown. */
  at = $state(0);
  playing = $state(false);
  speed = $state(1);
  /** One of its files is no longer what it was when it was recorded. */
  stale = $state(false);
  /** The value whose life is drawn on the track. */
  focus = $state.raw<{ place: string; name: string } | null>(null);
  /** Values that are unfolded, by function and name, so that they are still open the next time round. */
  open = $state<Record<string, boolean>>({});
  /** Whether the panel is in front. Only then does it draw in the editor and take clicks in the margin. */
  front = $state(false);

  count = $derived.by(() => (void this.version, this.timeline?.stops.length ?? 0));
  now = $derived.by<State | null>(() =>
    this.count ? this.timeline!.state(this.timeline!.stops[Math.min(this.at, this.count - 1)]) : null,
  );
  private before = $derived.by<State | null>(() =>
    this.count && this.at > 0
      ? this.timeline!.state(this.timeline!.stops[Math.min(this.at, this.count - 1) - 1])
      : null,
  );
  /** The places whose value the last line changed. */
  changed = $derived.by(() => (this.now && this.before ? differences(this.before, this.now) : new Set<string>()));
  /** What happened at this moment: an exception, a signal, the end. */
  events = $derived.by(() => {
    const n = this.now?.step;
    const last = this.at >= this.count - 1;
    return n === undefined ? [] : this.timeline!.events.filter((e) => e.step === n || (last && e.step > n));
  });
  last = $derived(this.count > 0 && this.at >= this.count - 1);

  /** It has been recording for longer than a blink. */
  long = $state(false);
  private ws: WebSocket | null = null;
  private slow = 0;
  private timer = 0;
  private frame = 0;
  private waiting = false;
  private again = 0;

  /* ── Recording ─────────────────────────────────────────────────────────── */

  can(path: string | null | undefined): path is string {
    return !!path && traced.has(langOf(path));
  }

  /** `test`: watch one of its tests. Left out, a program that is recorded again is recorded the way it was. */
  async record(
    path = this.can(runner.path) ? runner.path : this.path,
    test: Watched | null = path === this.path ? this.test : null,
  ) {
    if (!desk.ws) return;
    if (!this.can(path))
      return void toast(
        path ? "The time machine records C, C++, Rust, Zig and Python." : "Open a program to record it.",
      );
    const same = path === this.path && test?.id === this.test?.id && !!this.timeline;
    this.again = same ? this.at : -1;
    this.path = path;
    this.test = test;
    this.phase = "building";
    this.message = "";
    this.log = "";
    this.playing = false;
    if (ide.panel !== "trace") ide.show("trace");
    await Promise.all([ide.saveAll(), reading()]);
    const k = runner.kept(path);
    const { lesson: _, warnings: __, ...options } = k.options ?? {};
    const request = {
      path,
      args: k.args,
      stdin: k.box ? (k.stdin ?? "") : runner.typed.get(path),
      options: $state.snapshot(options),
    };
    this.close();
    const ws = (this.ws = socket(`/ws/trace/${desk.ws.id}`));
    ws.binaryType = "arraybuffer";
    ws.onopen = () =>
      ws.send(
        JSON.stringify({
          do: "record",
          request,
          test: test
            ? { id: test.id, cases: $state.snapshot(desk.ws?.ide.cases?.[path] ?? []), input: test.input }
            : undefined,
        } satisfies Ask),
      );
    ws.onmessage = (e) => {
      if (this.ws === ws)
        try {
          this.hear(e.data);
        } catch (x) {
          this.broken(x);
        }
    };
    ws.onclose = () => {
      if (this.ws !== ws) return;
      this.ws = null;
      if (this.phase === "building") this.broken(new Error("Your machine is not answering."));
      else if (this.phase === "recording") this.phase = "ready";
    };
  }
  private broken(e: any) {
    this.close();
    this.phase = "failed";
    this.message = e?.message || "The recording could not be read.";
  }
  private close() {
    const ws = this.ws;
    this.ws = null;
    ws?.close();
  }

  private hear(data: string | ArrayBuffer) {
    const t = this.timeline;
    if (typeof data !== "string") {
      (t as NativeTimeline).add(new Uint8Array(data));
      return this.grown();
    }
    const m = JSON.parse(data) as Tell;
    switch (m.say) {
      case "building":
        break;
      case "native":
      case "python":
        this.timeline =
          m.say === "native" ? new readers!.native(m.program, m.sources) : new readers!.objects(m.sources);
        this.phase = "recording";
        this.long = false;
        clearTimeout(this.slow);
        this.slow = window.setTimeout(() => (this.long = this.phase === "recording"), 700);
        this.stale = false;
        this.at = 0;
        this.focus = null;
        this.version++;
        break;
      case "lines":
        (t as ObjectTimeline).add(m.text);
        this.grown();
        break;
      case "end": {
        // The program may have ended in a way its recorder could not write down.
        if (m.why) t?.broke(m.why);
        else if (t instanceof readers!.objects && !t.paused) t.end(m.code, m.signal);
        else if (t?.length && !t.paused) t.broke(m.problem || "The recording broke off.");
        this.close();
        this.grown(true);
        this.phase = "ready";
        if (!t?.length) {
          this.phase = "failed";
          this.message = m.problem
            ? "It could not be recorded."
            : t?.events.some((e) => e.kind === "fork")
              ? "Your code ran in a process that this one started, and only this one is followed."
              : "It ended before the first line.";
          this.log = m.problem ?? "";
        } else this.arrive();
        break;
      }
      case "failed":
        this.close();
        this.phase = "failed";
        this.message = m.message;
        this.log = m.log ?? "";
        break;
    }
  }
  /** Shows what has arrived, once for each picture on the screen. */
  private grown(now = false) {
    if (now) {
      cancelAnimationFrame(this.frame);
      this.frame = 0;
      this.version++;
    } else if (!this.frame)
      this.frame = requestAnimationFrame(() => {
        this.frame = 0;
        this.version++;
        if (this.timeline?.paused) {
          this.phase = "ready";
          this.arrive();
        }
      });
  }
  private arrived: Timeline | null = null;
  /** A program that failed opens where it failed; one recorded again stays where you were; others open at the beginning. */
  private arrive() {
    const t = this.timeline!;
    if (this.arrived === t) return;
    this.arrived = t;
    const crash = t.events.find((e) => e.kind === "crash");
    this.at = this.again >= 0 ? Math.min(this.again, this.count - 1) : crash ? t.stopAt(crash.step) : 0;
  }
  /** The recording stopped after many steps. The program still waits, and can go on. */
  more() {
    if (this.ws?.readyState === 1 && this.timeline?.paused) {
      this.timeline.paused = false;
      this.phase = "recording";
      this.ws.send(JSON.stringify({ do: "more" } satisfies Ask));
    }
  }
  /** Ends the program, a server for example, and keeps what it has done so far. */
  stop() {
    this.close();
    if (this.phase === "recording") {
      this.grown(true);
      this.phase = "ready";
      this.arrive();
    } else if (this.phase === "building") this.phase = this.timeline ? "ready" : "idle";
  }

  /* ── Moving ────────────────────────────────────────────────────────────── */

  /** Moments follow each other too fast for anything to glide to its new place. */
  still = $state(false);
  private moved = 0;
  go(i: number) {
    const to = Math.max(0, Math.min(Math.round(i), this.count - 1));
    const now = performance.now();
    if (to === this.at) return;
    this.still = now - this.moved < 90;
    this.moved = now;
    this.at = to;
  }
  goStep(step: number) {
    if (this.timeline) this.go(this.timeline.stopAt(step));
  }
  step(by: number) {
    this.pause();
    this.go(this.at + by);
  }
  private depth(i: number) {
    const t = this.timeline!;
    return t.call(t.stops[i]).depth;
  }
  /** To the next or the previous stop that is not inside a call made from here. */
  over(by: 1 | -1) {
    if (!this.count) return;
    this.pause();
    const d = this.depth(this.at);
    let i = this.at + by;
    while (i > 0 && i < this.count - 1 && this.depth(i) > d) i += by;
    this.go(i);
  }
  /** To where the current call begins or ends; from there, to the call that made it. */
  edge(by: 1 | -1) {
    const t = this.timeline;
    if (!t || !this.count) return;
    this.pause();
    const c = t.call(t.stops[this.at]);
    const first = t.stopAt(c.start);
    const from = t.stops[first] < c.start ? first + 1 : first;
    const to = by < 0 ? from : t.stopAt(c.end);
    this.go(to === this.at ? to + by : to);
  }
  /** The next or the previous time a line ran, starting over at the end. */
  visit(path: string, line: number, by: 1 | -1) {
    const t = this.timeline;
    if (!t) return false;
    const all = t.visits(path, line);
    if (!all.length) return false;
    this.pause();
    const next = by > 0 ? (all.find((i) => i > this.at) ?? all[0]) : (all.findLast((i) => i < this.at) ?? all.at(-1)!);
    this.go(next);
    return true;
  }
  /** To the line that gave a value what it holds now. */
  origin(place: string) {
    const n = this.now && this.timeline!.lastWrite(place, this.now.step);
    if (n === null || n === undefined) return void toast("Nothing in the recording stored it.");
    this.pause();
    this.goStep(n);
  }

  toggle() {
    if (this.playing) this.pause();
    else this.play();
  }
  play() {
    if (this.count < 2) return;
    if (this.last) this.at = 0;
    this.playing = true;
    this.beat(performance.now());
  }
  pause() {
    this.playing = false;
    clearTimeout(this.timer);
  }
  private beat(due: number) {
    clearTimeout(this.timer);
    if (!this.playing) return;
    const pace = 1000 / (PACE * this.speed);
    const next = due + pace;
    this.timer = window.setTimeout(
      () => {
        if (!this.playing) return;
        // Faster than the screen can draw means several at once.
        const by = Math.max(1, Math.round((performance.now() - due) / pace));
        this.go(this.at + by);
        if (this.last) this.pause();
        else this.beat(Math.max(next, performance.now() - pace));
      },
      Math.max(12, next - performance.now()),
    );
  }

  /* ── In the editor ─────────────────────────────────────────────────────── */

  /** Whether clicks in the margin of a file mean moments and not breakpoints. */
  holds(path: string) {
    return this.front && !this.stale && this.count > 0 && this.timeline!.files.includes(path);
  }
  private draw() {
    ide.unmark("moment");
    ide.unmark("moment-values");
    const s = this.now;
    const t = this.timeline;
    if (!this.front || !s || !t || this.stale || !s.path) return;
    const bad = this.events.some((e) => e.kind === "crash");
    const top = s.frames[0];
    const call = t.call(s.step);
    ide.mark("moment", s.path, [
      {
        line: s.line,
        whole: true,
        class: bad ? "stopped bad" : "stopped",
        glyph: "here",
        ruler: bad ? "--bad" : "--path",
      },
    ]);
    const m = ide.model(s.path);
    if (!m) return;
    let from = s.line;
    for (let k = call.start; k <= s.step && k < call.start + 400; k++)
      if (t.call(k) === call) from = Math.min(from, t.line(k));
    const values = new Map(
      [...s.globals, ...top.vars]
        .filter((v) => v.set || v.items)
        .map((v) => {
          const t = said(v, s);
          return [v.name, (t.tone === "to" ? "→ " : "") + t.text];
        }),
    );
    const fresh = new Set(top.vars.filter((v) => touched(v, this.changed)).map((v) => v.name));
    ide.mark(
      "moment-values",
      s.path,
      atEnds(m, Math.min(from, s.line), s.line, values, (name) =>
        fresh.has(name) ? "debug-value fresh" : "debug-value",
      ),
    );
  }
  private async follow() {
    const s = this.now;
    if (!this.front || !s?.path || this.stale || this.waiting) return;
    this.waiting = true;
    try {
      await ide.open(s.path, { line: s.line, focus: false, preview: true, still: true });
    } catch {
      /* the file is gone: the recording has its text */
    } finally {
      this.waiting = false;
    }
    if (this.now && this.now !== s && this.now.path !== s.path) void this.follow();
    else this.draw();
  }

  leave() {
    this.pause();
    this.close();
    this.timeline = null;
    this.arrived = null;
    this.phase = "idle";
    this.path = null;
    this.test = null;
    this.version++;
    this.at = 0;
    this.focus = null;
    this.stale = false;
    this.draw();
  }

  listen() {
    ide.onGutter((line, path) => this.holds(path) && this.visit(path, line, held ? -1 : 1));
    let held = false;
    addEventListener("pointerdown", (e) => (held = e.shiftKey), true);
    ide.onChange((path) => {
      const was = this.timeline?.sources[path];
      if (was !== undefined)
        this.stale = ide.model(path)?.getValue().replace(/\r\n/g, "\n") !== was.replace(/\r\n/g, "\n");
    });
    let ws = "";
    on("ide", () => {
      if (desk.ws?.id !== ws) {
        ws = desk.ws?.id ?? "";
        this.leave();
      }
    });
    $effect.root(() => {
      $effect(() => {
        void this.now;
        void this.front;
        void this.stale;
        void this.follow().catch(fail);
        if (!this.front || !this.now || this.stale) this.draw();
      });
      $effect(() => {
        this.front = ide.panel === "trace" && desk.ws?.view !== "read";
        if (!this.front) this.pause();
      });
    });
  }
}
export const machine = new Machine();

/** Whether a value, or a part of it, is among the changed ones. */
export function touched(v: Value, changed: Set<string>, depth = 0): boolean {
  return changed.has(v.place) || (depth < 3 && !!v.items?.some((x) => touched(x, changed, depth + 1)));
}

/** The places that read differently in two states. Something that was not there before counts, a whole new call does not. */
function differences(a: State, b: State) {
  const was = new Map<string, string>();
  const out = new Set<string>();
  const note = (v: Value) => {
    if (v.items && v.kind !== "text") v.items.forEach(note);
    else was.set(v.place, (v.set ? "" : "?") + v.text + (v.to?.id ?? ""));
  };
  const look = (v: Value) => {
    if (v.items && v.kind !== "text") {
      v.items.forEach(look);
      return;
    }
    if (v.set && was.get(v.place) !== v.text + (v.to?.id ?? "")) out.add(v.place);
  };
  const calls = new Set(a.frames.map((f) => f.call));
  const objects = new Set(a.objects.map((o) => o.id));
  for (const f of a.frames) f.vars.forEach(note);
  a.globals.forEach(note);
  a.objects.forEach((o) => note(o.value));
  for (const f of b.frames) if (calls.has(f.call)) f.vars.forEach(look);
  b.globals.forEach(look);
  for (const o of b.objects)
    if (objects.has(o.id)) look(o.value);
    else out.add(o.id);
  return out;
}
