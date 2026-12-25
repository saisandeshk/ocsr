// Draws a scene of the map and moves between scenes. One canvas, redrawn only when something changes.
// A change of scene starts from what is on the screen at that moment, station by station, so nothing is ever cut.
import type { State } from "../../../../shared/progress";
import type { Atlas } from "../../../../shared/types";
import { after, before } from "./graph.ts";
import { LINE, POINTS, type Name, type Scene, type Spot, type Track } from "./layout.ts";

export type Hit = { topic?: string; path?: string };
type Box = [number, number, number, number];
type Place = { x: number; y: number; r: number; a: number };
export type Shown = { spots: Map<string, Place>; tracks: Map<string, { track: Track; pts: Float32Array; a: number }> };

const SANS = '"Inter Variable", "Inter", system-ui, sans-serif';
const MONO = '"JetBrains Mono Variable", monospace';
const MOVE = 620;
const INTRO = 1100;
const AWAY = 2.4;
export const font = { system: `500 11.5px ${SANS}`, line: `500 13px ${SANS}`, way: `500 13px ${SANS}` };
const ruler = document.createElement("canvas").getContext("2d")!;
const widths = new Map<string, number>();
export const measure = (f: string) => (text: string) => {
  const k = f + text;
  let w = widths.get(k);
  if (w === undefined) {
    ruler.font = f;
    widths.set(k, (w = ruler.measureText(text).width));
  }
  return w;
};
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const rgb = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const hits = (a: Box, b: Box) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

export class Chart {
  scene: Scene | null = null;
  cam = { x: 0, y: 0, k: 1 };
  aim = { x: 0, y: 0, k: 1 };
  /** What the outside sets, then calls `draw()`. */
  state: (id: string) => State = () => "new";
  here = "";
  selected = "";
  cursor = "";
  /** Where the arrow keys begin. It has the ring, and nothing is lit for it. */
  start = "";
  hover: Hit = {};
  cover = 0;
  signs: Record<string, { code: string; short: string }> = {};
  still = false;
  onframe: () => void = () => {};
  private canvas: HTMLCanvasElement;
  private g: CanvasRenderingContext2D;
  private atlas: Atlas;
  private w = 0;
  private h = 0;
  private dpr = 1;
  private frame = 0;
  private last = 0;
  private was: Shown | null = null;
  now: Shown = { spots: new Map(), tracks: new Map() };
  private began = 0;
  private intro = 0;
  private warp = { ax: 0, ay: 0, bx: 0, by: 0, z: 1 };
  private lit: { spots: Set<string>; tracks: Set<string>; paths: Set<string> } | null = null;
  private litKey = "";
  private glow = new Map<string, number>();
  private boxes: { id: string; box: Box }[] = [];
  private tagBoxes: { path: string; box: Box }[] = [];
  private named = new Map<string, number>();
  private under = new Set<string>();
  private c: Record<string, string> = {};
  private hue = new Map<string, string>();
  private tints = new Map<string, string>();

  constructor(canvas: HTMLCanvasElement, atlas: Atlas) {
    this.canvas = canvas;
    this.g = canvas.getContext("2d")!;
    this.atlas = atlas;
    this.signs = Object.fromEntries(atlas.paths.map((p) => [p.id, { code: p.code, short: p.short }]));
  }
  stop() {
    cancelAnimationFrame(this.frame);
    this.frame = -1;
  }
  /** Reads the colors again: call when the theme changes. */
  paint() {
    this.tints.clear();
    const s = getComputedStyle(this.canvas);
    const v = (n: string) => s.getPropertyValue(n).trim();
    this.c = Object.fromEntries(
      ["bg", "ink", "ink-2", "ink-3", "ink-4", "line-2", "line-3", "on-path"].map((n) => [n, v("--" + n)]),
    );
    for (const p of this.atlas.paths) this.hue.set(p.id, v("--p-" + p.id) || this.c["ink-3"]);
    this.draw();
  }
  /** A color faded towards the ground. Unlike transparency it does not add up where lines run over each other. */
  private tint(color: string, v: number) {
    if (v > 0.995 || color.length !== 7) return color;
    const key = color + ((v * 100) | 0);
    let c = this.tints.get(key);
    if (!c) {
      const a = rgb(color);
      const b = rgb(this.c.bg);
      this.tints.set(key, (c = `rgb(${a.map((x, i) => Math.round(b[i] + (x - b[i]) * v)).join(" ")})`));
    }
    return c;
  }
  resize(w: number, h: number) {
    this.dpr = Math.min(3, devicePixelRatio || 1);
    this.w = w;
    this.h = h;
    this.canvas.width = Math.round(w * this.dpr);
    this.canvas.height = Math.round(h * this.dpr);
  }

  /** Shows a scene. Unless `still`, everything travels from where it is now to where it belongs. */
  show(scene: Scene, o: { still?: boolean; intro?: boolean } = {}) {
    // The same stations drawn again, because one of them is known now: nothing has to move.
    const old = this.scene;
    const first = !old && !this.now.spots.size;
    if (
      old &&
      !o.still &&
      old.key === scene.key &&
      old.spots.size === scene.spots.size &&
      [...scene.spots.keys()].every((id) => old.spots.has(id))
    ) {
      this.scene = scene;
      this.litKey = "";
      this.draw();
      return;
    }
    this.scene = scene;
    this.litKey = "";
    this.under.clear();
    this.aim = this.natural();
    this.cam = { ...this.aim };
    if (first || o.still || this.still) {
      this.was = null;
      this.intro = o.intro && !this.still ? performance.now() : 0;
      this.draw();
      return;
    }
    this.was = this.now;
    this.now = { spots: new Map(), tracks: new Map() };
    this.began = performance.now();
    this.intro = 0;
    // What the two scenes share says how the rest should move: towards the reader when zooming in, away when zooming out.
    const both = [...scene.spots.values()].filter((s) => (this.was!.spots.get(s.id)?.a ?? 0) > 0.2);
    const n = Math.max(1, both.length);
    const a = both.map((s) => this.was!.spots.get(s.id)!);
    const sum = (l: number[]) => l.reduce((x, y) => x + y, 0) / n;
    const goal = both.map((s) => this.project(s, this.aim));
    const ax = both.length ? sum(a.map((p) => p.x)) : this.w / 2;
    const ay = both.length ? sum(a.map((p) => p.y)) : this.h / 2;
    const bx = both.length ? sum(goal.map((p) => p[0])) : ax;
    const by = both.length ? sum(goal.map((p) => p[1])) : ay;
    this.warp = { ax, ay, bx, by, z: scene.kind === "system" ? 1 / AWAY : AWAY };
    this.draw();
  }
  /** Takes over what another map showed, so that the change from one to the other is a movement too. */
  adopt(from: Shown, dx: number, dy: number) {
    const at = (p: Place): Place => ({ ...p, x: p.x + dx, y: p.y + dy });
    this.now = {
      spots: new Map([...from.spots].map(([id, p]) => [id, at(p)])),
      tracks: new Map(
        [...from.tracks].map(([key, t]) => [key, { ...t, pts: t.pts.map((v, i) => v + (i % 2 ? dy : dx)) }]),
      ),
    };
  }
  private project(s: { x: number; y: number }, c = this.cam): [number, number] {
    return [s.x * c.k + c.x, s.y * c.k + c.y];
  }
  get moving() {
    return !!this.was || !!this.intro;
  }

  /* the camera */
  private least() {
    const s = this.scene!;
    return Math.min(1, Math.max(0.5, Math.min(this.w / s.w, this.h / s.h)));
  }
  private most() {
    return this.scene?.kind === "system" ? 3.4 : 2.2;
  }
  /** The zoom a scene is made for: all of it, unless that would make its names too small to read. */
  natural() {
    const s = this.scene!;
    const k = Math.max(s.kind === "system" ? 0.5 : 0.9, this.least());
    const x = s.w * k <= this.w + 1 ? (this.w - s.w * k) / 2 : 0;
    const y = s.h * k <= this.h + 1 ? (this.h - s.h * k) / 2 : 0;
    return { x, y, k };
  }
  private hold() {
    const s = this.scene!;
    const a = this.aim;
    const mx = Math.min(this.w * 0.35, 260);
    const my = this.h * 0.3;
    a.x = clamp(a.x, Math.min(this.w - s.w * a.k - mx - this.cover, -mx), Math.max(mx, this.w - s.w * a.k));
    a.y = clamp(a.y, Math.min(this.h - s.h * a.k - my, 0), Math.max(my, this.h - s.h * a.k));
  }
  /** Returns false when it was already as near, or as far, as it goes. */
  zoom(by: number, x = (this.w - this.cover) / 2, y = this.h / 2) {
    if (!this.scene) return true;
    const k = clamp(this.aim.k * by, this.least() * 0.96, this.most());
    const f = k / this.aim.k;
    if (Math.abs(f - 1) < 0.001) return false;
    this.aim = { k, x: x - (x - this.aim.x) * f, y: y - (y - this.aim.y) * f };
    this.hold();
    this.draw();
    return true;
  }
  pan(dx: number, dy: number, direct = false) {
    if (!this.scene) return;
    this.aim.x += dx;
    this.aim.y += dy;
    if (!direct) this.hold();
    if (direct) {
      this.cam.x = this.aim.x;
      this.cam.y = this.aim.y;
    }
    this.draw();
  }
  release(vx: number, vy: number) {
    this.aim.x += vx * 140;
    this.aim.y += vy * 140;
    this.hold();
    this.draw();
  }
  fit() {
    if (this.scene) {
      this.aim = this.natural();
      this.draw();
    }
  }
  /** Moves as little as it can to bring a station, its name and some of its neighbours into view. */
  reveal(id: string, near = false) {
    const s = this.scene?.spots.get(id);
    if (!s) return;
    if (near && this.aim.k < 1) this.aim.k = 1;
    const [x, y] = this.project(s, this.aim);
    const right = this.w - this.cover - Math.max(60, s.name.center ? s.name.w / 2 + 16 : s.name.w + 24);
    const left = s.name.center ? s.name.w / 2 + 16 : 40;
    this.aim.x += x > right ? right - x : x < left ? left - x : 0;
    this.aim.y += y > this.h - 70 ? this.h - 70 - y : y < 96 ? 96 - y : 0;
    this.draw();
  }
  /** Where a station is on the screen now. */
  at(id: string) {
    const p = this.now.spots.get(id);
    return p && p.a > 0.05 ? p : null;
  }

  /* what the pointer is on */
  hit(x: number, y: number, reach = 12): Hit | null {
    if (!this.scene) return null;
    for (const t of this.tagBoxes)
      if (x >= t.box[0] - 4 && x <= t.box[2] + 4 && y >= t.box[1] - 4 && y <= t.box[3] + 4) return { path: t.path };
    let best = "";
    let d = Infinity;
    for (const [id, p] of this.now.spots) {
      if (!this.scene.spots.has(id)) continue;
      const e = Math.hypot(p.x - x, p.y - y) - p.r;
      if (e < reach && e < d) {
        d = e;
        best = id;
      }
    }
    if (best) return { topic: best };
    for (const b of this.boxes)
      if (x >= b.box[0] - 2 && x <= b.box[2] + 2 && y >= b.box[1] - 2 && y <= b.box[3] + 4) return { topic: b.id };
    if (this.scene.kind === "system")
      for (const { track, pts } of this.now.tracks.values())
        if (track.kind === "line")
          for (let i = 0; i < POINTS - 1; i++) {
            const x1 = pts[i * 2];
            const y1 = pts[i * 2 + 1];
            const vx = pts[i * 2 + 2] - x1;
            const vy = pts[i * 2 + 3] - y1;
            const t = clamp(((x - x1) * vx + (y - y1) * vy) / (vx * vx + vy * vy || 1), 0, 1);
            if (Math.hypot(x - x1 - t * vx, y - y1 - t * vy) < 7) return { path: track.path };
          }
    return null;
  }
  /** The station nearest in a direction, for the arrow keys. */
  toward(id: string, dx: number, dy: number) {
    const from = this.scene?.spots.get(id);
    if (!from) return "";
    let best = "";
    let low = Infinity;
    for (const s of this.scene!.spots.values()) {
      const x = s.x - from.x;
      const y = s.y - from.y;
      const along = x * dx + y * dy;
      const off = Math.abs(x * dy - y * dx);
      if (along <= 1 || off > along * 2.5 + 2) continue;
      const c = along + off * 2.2;
      if (c < low) {
        low = c;
        best = s.id;
      }
    }
    return best;
  }

  /* what is lit: everything a station rests on and opens, or a line with all that feeds it and all it feeds */
  private trace() {
    const s = this.scene!;
    const topic = this.hover.topic || this.cursor || (this.hover.path ? "" : this.selected);
    const path = topic ? "" : this.hover.path || "";
    const key = s.key + "|" + topic + "|" + path;
    if (key === this.litKey) return;
    this.litKey = key;
    if (!(topic && s.spots.has(topic)) && !path) {
      this.lit = null;
      return;
    }
    const spots = new Set<string>();
    const tracks = new Set<string>();
    const paths = new Set<string>();
    if (path) {
      paths.add(path);
      for (const p of s.spots.values()) if (p.path === path) spots.add(p.id);
      for (const t of s.tracks)
        if (t.path === path || s.spots.get(t.from)?.path === path) {
          if (t.kind === "line" && t.path !== path) continue;
          tracks.add(t.key);
          spots.add(t.from).add(t.to);
        }
      for (const id of spots) paths.add(s.spots.get(id)!.path);
    } else if (s.kind === "way") {
      this.lit = null;
      return;
    } else if (s.kind === "line") {
      const walk = (id: string, end: "from" | "to") => {
        for (const t of s.tracks)
          if (t[end === "from" ? "to" : "from"] === id && !tracks.has(t.key)) {
            tracks.add(t.key);
            spots.add(t[end]);
            walk(t[end], end);
          }
      };
      spots.add(topic);
      walk(topic, "from");
      const up = new Set(tracks);
      tracks.clear();
      walk(topic, "to");
      up.forEach((k) => tracks.add(k));
    } else {
      before(this.atlas, topic, spots);
      after(this.atlas, topic, spots);
      spots.add(topic);
      for (const t of s.tracks) if (spots.has(t.from) && spots.has(t.to)) tracks.add(t.key);
      for (const id of spots) paths.add(s.spots.get(id)!.path);
    }
    this.lit = { spots, tracks, paths };
  }

  draw() {
    if (!this.frame)
      this.frame = requestAnimationFrame((t) => {
        this.frame = 0;
        this.render(t);
      });
  }
  private render(t: number) {
    const s = this.scene;
    const g = this.g;
    if (!s || !this.w) return;
    const dt = Math.min(64, t - this.last || 16);
    this.last = t;
    let more = false;
    const pull = this.still ? 1 : 1 - Math.exp(-dt / 52);
    for (const k of ["x", "y", "k"] as const) {
      const d = this.aim[k] - this.cam[k];
      if (Math.abs(d) > (k === "k" ? 0.0004 : 0.08)) {
        this.cam[k] += d * pull;
        more = true;
      } else this.cam[k] = this.aim[k];
    }
    let e = 1;
    if (this.was) {
      e = clamp((t - this.began) / MOVE, 0, 1);
      if (e >= 1) this.was = null;
      else more = true;
      e = ease(e);
    }
    let front = Infinity;
    if (this.intro) {
      const p = (t - this.intro) / INTRO;
      if (p >= 1) this.intro = 0;
      else {
        front = mix(-40, this.w + 60 + this.h * 0.4, 1 - (1 - clamp(p, 0, 1)) ** 2);
        more = true;
      }
    }
    const middle = this.now.spots.get(this.atlas.paths[0]?.topics[0])?.y ?? this.h / 2;
    this.trace();
    const fade = this.still ? 1 : 1 - Math.exp(-dt / 60);
    const glowOf = (key: string, on: boolean, low: number) => {
      const goal = on ? 1 : low;
      const v = this.glow.get(key) ?? 1;
      const n = Math.abs(goal - v) < 0.01 ? goal : v + (goal - v) * fade;
      if (n !== goal) more = true;
      this.glow.set(key, n);
      return n;
    };
    const { was, now, warp: q } = this;
    const k = this.cam.k;
    const size = clamp(k < 1 ? k : k ** 0.45, 0.6, 1.5);

    now.spots.clear();
    for (const p of s.spots.values()) {
      const [x, y] = this.project(p);
      const r = p.r * size;
      const w = was?.spots.get(p.id);
      if (!was) now.spots.set(p.id, { x, y, r, a: 1 });
      else {
        const f = w ?? { x: q.ax + (x - q.bx) / q.z, y: q.ay + (y - q.by) / q.z, r, a: 0 };
        now.spots.set(p.id, {
          x: mix(f.x, x, e),
          y: mix(f.y, y, e),
          r: mix(f.r, r, e),
          a: mix(f.a, 1, w ? e : clamp(e * 2 - 1, 0, 1)),
        });
      }
    }
    if (was)
      for (const [id, w] of was.spots)
        if (!s.spots.has(id)) {
          const a = w.a * clamp(1 - e * 1.7, 0, 1);
          if (a > 0.01)
            now.spots.set(id, {
              x: mix(w.x, q.bx + (w.x - q.ax) * q.z, e),
              y: mix(w.y, q.by + (w.y - q.ay) * q.z, e),
              r: w.r,
              a,
            });
        }

    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    g.clearRect(0, 0, this.w, this.h);
    g.lineJoin = "round";
    g.lineCap = "round";
    g.textBaseline = "alphabetic";
    // Tracks follow their two stations: a connection stretches with them, whether it is arriving, staying or leaving.
    const old = was?.tracks;
    const order = { feed: 0, help: 1, need: 2, line: 3, way: 4 };
    now.tracks.clear();
    const follow = (track: Track, pts: Float32Array, home: (id: string) => [number, number] | null, a: number) => {
      const p = now.spots.get(track.from);
      const n = now.spots.get(track.to);
      const hp = home(track.from);
      const hn = home(track.to);
      const out = new Float32Array(POINTS * 2);
      const d = p && n && hp && hn ? [p.x - hp[0], p.y - hp[1], n.x - hn[0], n.y - hn[1]] : [0, 0, 0, 0];
      for (let i = 0; i < POINTS; i++) {
        const u = i / (POINTS - 1);
        out[i * 2] = pts[i * 2] + mix(d[0], d[2], u);
        out[i * 2 + 1] = pts[i * 2 + 1] + mix(d[1], d[3], u);
      }
      now.tracks.set(track.key, { track, pts: out, a });
    };
    const seen = (v: Float32Array) => {
      const out = new Float32Array(v.length);
      for (let i = 0; i < v.length; i += 2) {
        out[i] = v[i] * k + this.cam.x;
        out[i + 1] = v[i + 1] * k + this.cam.y;
      }
      return out;
    };
    for (const track of s.tracks) {
      const pts = seen(track.pts);
      const w = old?.get(track.key);
      if (!was) now.tracks.set(track.key, { track, pts, a: 1 });
      else if (w) {
        for (let i = 0; i < pts.length; i++) pts[i] = mix(w.pts[i], pts[i], e);
        now.tracks.set(track.key, { track, pts, a: mix(w.a, 1, e) });
      } else
        follow(
          track,
          pts,
          (id) => {
            const p = s.spots.get(id);
            return p ? this.project(p) : null;
          },
          clamp(e * 1.6 - 0.45, 0, 1),
        );
    }
    if (old)
      for (const [key, w] of old)
        if (!now.tracks.has(key)) {
          const a = w.a * clamp(1 - e * 1.9, 0, 1);
          if (a > 0.01) {
            now.tracks.set(key, w);
            follow(
              w.track,
              w.pts,
              (id) => {
                const p = was!.spots.get(id);
                return p ? [p.x, p.y] : null;
              },
              a,
            );
          }
        }
    const low = this.hover.topic || this.hover.path || this.cursor ? 0 : 0.14;
    const frontAt = (y: number) => front - Math.abs(y - middle) * 0.5;
    const isLit = (t: Track) => !!this.lit?.tracks.has(t.key);
    for (const { track, pts, a } of [...now.tracks.values()].sort(
      (x, y) => Number(isLit(x.track)) - Number(isLit(y.track)) || order[x.track.kind] - order[y.track.kind],
    )) {
      const quiet = track.kind === "feed" || track.kind === "help";
      const on = !this.lit || isLit(track);
      const v = glowOf(track.key, on, low + (track.kind === "feed" ? 0.02 : 0.13));
      const guest = s.spots.get(track.from)?.guest;
      g.globalAlpha = a;
      g.strokeStyle = this.tint(
        this.hue.get(track.path) ?? this.c["ink-3"],
        v * (this.lit && on ? 1 : track.kind === "feed" ? 0.32 : track.kind === "help" ? 0.5 : guest ? 0.72 : 1),
      );
      g.lineWidth = (quiet ? 1.2 : track.kind === "line" ? 3 : track.kind === "way" ? 5 : guest ? 1.6 : 2.6) * size;
      g.setLineDash(track.kind === "help" ? [2, 5] : []);
      g.beginPath();
      let pen = false;
      for (let i = 0; i < POINTS; i++) {
        if (pts[i * 2] > frontAt(pts[i * 2 + 1])) break;
        if (pen) g.lineTo(pts[i * 2], pts[i * 2 + 1]);
        else {
          g.moveTo(pts[i * 2], pts[i * 2 + 1]);
          pen = true;
        }
      }
      g.stroke();
    }
    g.setLineDash([]);

    for (const [id, p] of now.spots) {
      const spot = s.spots.get(id);
      const on = !this.lit || this.lit.spots.has(id);
      const v = glowOf(id, on, 0.2 + low * 1.6);
      const grow = front === Infinity ? 1 : clamp((frontAt(p.y) - p.x) / 46, 0, 1);
      if (!grow) continue;
      const st = this.state(id);
      const color = this.hue.get(spot?.path ?? this.atlas.topics[id]?.paths[0]) ?? this.c["ink-3"];
      const r = p.r * grow;
      const chosen = id === this.selected || id === this.cursor || id === this.start;
      g.globalAlpha = p.a;
      g.fillStyle = this.c.bg;
      g.beginPath();
      g.arc(p.x, p.y, r + 2.6 * size, 0, 7);
      g.fill();
      g.globalAlpha = p.a * v;
      const ring = Math.max(1.5, r * 0.34);
      if (st === "known") {
        g.fillStyle = color;
        g.beginPath();
        g.arc(p.x, p.y, r + ring / 2, 0, 7);
        g.fill();
        if (r > 5) {
          g.strokeStyle = this.c.bg;
          g.lineWidth = Math.max(1.4, r * 0.24);
          g.beginPath();
          g.moveTo(p.x - r * 0.42, p.y + r * 0.04);
          g.lineTo(p.x - r * 0.1, p.y + r * 0.36);
          g.lineTo(p.x + r * 0.46, p.y - r * 0.32);
          g.stroke();
        }
      } else {
        g.strokeStyle = color;
        g.lineWidth = ring;
        g.lineCap = "butt";
        if (st === "fading") {
          g.setLineDash([(r * Math.PI) / 5, (r * Math.PI) / 5]);
          g.fillStyle = color;
          g.globalAlpha *= 0.34;
          g.beginPath();
          g.arc(p.x, p.y, r, 0, 7);
          g.fill();
          g.globalAlpha = p.a * v;
        }
        g.beginPath();
        g.arc(p.x, p.y, r, 0, Math.PI * 2);
        g.stroke();
        g.setLineDash([]);
        g.lineCap = "round";
        if (st === "underway") {
          g.fillStyle = color;
          g.beginPath();
          g.arc(p.x, p.y, r * 0.46, 0, 7);
          g.fill();
        }
      }
      if (spot?.hub && s.kind === "system") {
        g.strokeStyle = this.c["ink-2"];
        g.lineWidth = 1.2;
        g.beginPath();
        g.arc(p.x, p.y, r + ring / 2 + 1.6 * size, 0, 7);
        g.stroke();
      }
      if (chosen) {
        g.globalAlpha = p.a;
        g.strokeStyle = this.c.ink;
        g.lineWidth = 1.75;
        g.beginPath();
        g.arc(p.x, p.y, r + 6, 0, 7);
        g.stroke();
      }
      if (s.kind === "way" && spot?.no) {
        g.globalAlpha = p.a * 0.9;
        g.fillStyle = this.c["ink-4"];
        g.font = `500 11px ${MONO}`;
        g.textAlign = "center";
        g.fillText(String(spot.no), p.x, p.y - r - 11);
      }
    }
    more = this.write(s, e, size, frontAt, low, fade, glowOf) || more;
    // The stages stay in sight on a band of their own, and the drawing goes under it.
    if (s.stages.length) {
      const a = clamp(e * 2 - 1, 0, 1);
      const band = g.createLinearGradient(0, s.head - 7, 0, s.head + 3);
      band.addColorStop(0, this.c.bg);
      band.addColorStop(1, this.c.bg + "00");
      g.globalAlpha = a;
      g.fillStyle = band;
      g.fillRect(0, 0, this.w, s.head + 3);
      g.font = `500 11px ${MONO}`;
      g.textAlign = "left";
      g.fillStyle = this.c["ink-4"];
      (g as any).letterSpacing = "0.04em";
      for (const c of s.stages) g.fillText(c.text, c.x * k + this.cam.x, s.head - 10);
      (g as any).letterSpacing = "0px";
    }
    g.globalAlpha = 1;
    this.onframe();
    if (more) this.draw();
  }

  /** Names. The most important go first and one that would touch another is left out until there is room, so no two ever collide. */
  private write(
    s: Scene,
    e: number,
    size: number,
    front: (y: number) => number,
    low: number,
    fade: number,
    glowOf: (key: string, on: boolean, low: number) => number,
  ) {
    const g = this.g;
    const taken: Box[] = [];
    const out = clamp(e * 1.6 - 0.6, 0, 1);
    const scale = clamp(this.cam.k < 1 ? this.cam.k : this.cam.k ** 0.3, 0.75, 1.25);
    const sys = s.kind === "system";
    let more = false;
    this.boxes = [];
    this.tagBoxes = [];
    for (const tag of s.tags) {
      const [x, y0] = this.project(tag);
      const y = y0 - (tag.above ? 44 : 0);
      const sign = this.signs[tag.path];
      if (!sign) continue;
      const at = tag.above ? x - 10 : x + 15 * size;
      const f = `600 12.5px ${SANS}`;
      const w = measure(f)(sign.short);
      const box: Box = [at, y - 9, at + 29 + w, y + 9];
      const hot = this.hover.path === tag.path;
      if (sys) this.tagBoxes.push({ path: tag.path, box });
      taken.push(box);
      const v = glowOf("tag:" + tag.path, !this.lit || this.lit.paths.has(tag.path), 0.25);
      const a = out * v * clamp((front(y) - at) / 60, 0, 1);
      if (!a) continue;
      g.globalAlpha = a;
      g.fillStyle = this.c.bg;
      g.beginPath();
      g.roundRect(box[0] - 4, box[1] - 1, box[2] - box[0] + 8, 20, 5);
      g.fill();
      g.fillStyle = this.hue.get(tag.path)!;
      g.beginPath();
      g.roundRect(at, y - 8, 21, 16, 4);
      g.fill();
      g.fillStyle = this.c["on-path"];
      g.font = `700 9.5px ${MONO}`;
      g.textAlign = "center";
      g.fillText(sign.code, at + 10.5, y + 3.4);
      g.fillStyle = hot ? this.c.ink : this.c["ink-2"];
      g.font = f;
      g.textAlign = "left";
      g.fillText(sign.short, at + 28, y + 4.4);
    }
    const now = this.now.spots;
    if (sys)
      for (const [id, p] of now)
        if (s.spots.has(id)) taken.push([p.x - p.r - 3, p.y - p.r - 3, p.x + p.r + 3, p.y + p.r + 3]);
    const weight = (p: Spot) =>
      (p.id === this.hover.topic || p.id === this.cursor
        ? 900
        : p.id === this.selected
          ? 800
          : p.id === this.here
            ? 700
            : 0) +
      (this.lit ? (this.lit.spots.has(p.id) ? 300 : 0) : 0) +
      (p.end ? 60 : 0) +
      (this.state(p.id) === "underway" ? 80 : 0) +
      (p.hub ? 12 : 0) +
      (this.atlas.topics[p.id]?.opens.length ?? 0) * 3 -
      (p.guest ? 20 : 0);
    const base = font[s.kind];
    const px = parseFloat(base.split(" ")[1]);
    const lead = (sys ? 14 : LINE) * scale;
    g.textAlign = "left";
    for (const p of [...s.spots.values()].sort((a, b) => weight(b) - weight(a))) {
      // At the edge of the whole map a name slides inwards, as far as it still lies over its station.
      const at = now.get(p.id);
      if (!at) continue;
      const n: Name = p.name;
      const w = n.w * scale;
      const h = n.lines.length * lead;
      const x0 = at.x + (n.center ? -w / 2 : n.dx * size);
      const slide = sys ? clamp(clamp(x0, 6, this.w - w - 6) - x0, -w / 2, w / 2) : 0;
      const x = x0 + slide;
      const must = weight(p) >= 600;
      const up = at.y + (n.dy > 0 ? n.dy * size : n.dy * size - h);
      const below = at.y - n.dy * size - 1;
      const tries = sys ? (this.under.has(p.id) ? [below, up] : [up, below]) : [up];
      let box: Box | null = null;
      for (const y of tries) {
        const b: Box = [x - 3, y, x + w + 3, y + h];
        if (must || (!taken.some((t) => hits(t, b)) && (!sys || (b[0] > 2 && b[2] < this.w - 2)))) {
          box = b;
          if (sys) this.under[y === below ? "add" : "delete"](p.id);
          break;
        }
      }
      const goal = box ? 1 : 0;
      const a0 = this.named.get(p.id) ?? (this.was || this.intro ? 0 : goal);
      const a1 = Math.abs(goal - a0) < 0.02 ? goal : a0 + (goal - a0) * fade;
      this.named.set(p.id, a1);
      if (a1 !== goal) more = true;
      if (!box) {
        if (a1 > 0.02 && sys) box = [x - 3, tries[0], x + w + 3, tries[0] + h];
        else continue;
      } else {
        taken.push(box);
        this.boxes.push({ id: p.id, box });
      }
      const lit = !this.lit || this.lit.spots.has(p.id);
      const v = glowOf("name:" + p.id, lit, 0.22 + low * 1.8);
      const a = at.a * a1 * v * (this.was ? out : 1) * clamp((front(at.y) - at.x) / 90, 0, 1);
      if (a < 0.02) continue;
      const strong = must || (this.lit && lit);
      g.font = `${p.end ? 650 : strong && !sys ? 550 : 500} ${(px * scale).toFixed(2)}px ${SANS}`;
      g.lineWidth = 4;
      g.strokeStyle = this.c.bg;
      g.fillStyle = strong
        ? this.c.ink
        : sys || p.guest
          ? this.c["ink-3"]
          : this.state(p.id) === "new" && s.kind === "line"
            ? this.c["ink-2"]
            : this.c.ink;
      n.lines.forEach((text, i) => {
        const ty = box![1] + lead * (i + 0.76);
        const tx = n.center ? at.x - g.measureText(text).width / 2 + slide : x;
        g.globalAlpha = a;
        g.strokeText(text, tx, ty);
        g.fillText(text, tx, ty);
      });
    }
    return more;
  }
}
