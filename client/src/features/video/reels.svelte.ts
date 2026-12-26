// The open videos, and which of them the keys and the reader's typing are about.
import { FastForward, Play, Rewind, StickyNote } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { prefs } from "../../core/prefs.svelte";
import { hands, key, rest } from "./typing";

export type Reel = {
  id: string;
  title: string;
  playing: boolean;
  /** Waiting for the reader to stop typing. */ held: boolean;
  at: number;
  length: number;
  play: () => void;
  pause: () => void;
  seek: (at: number) => void;
  note: () => void;
};
export const reels = $state<{ list: Reel[]; /** The one played last. */ last: string }>({ list: [], last: "" });

const busy = (r: Reel) => r.playing || r.held;
const seen = (r: Reel) => desk.ws?.active === r.id && desk.ws.view !== "code";
/** The one that plays, or else the one in front, or else the one played last. */
export const current = () =>
  reels.list.find(busy) ?? reels.list.find(seen) ?? reels.list.find((r) => r.id === reels.last);
/** One that was playing and is out of sight now. The top bar keeps a hand on it. */
export const away = () => reels.list.find((r) => r.id === reels.last && !seen(r));

export function add(r: Reel) {
  reels.list.push(r);
  return () => {
    reels.list = reels.list.filter((x) => x.id !== r.id);
  };
}
/** Two videos at once are of no use to anyone. */
export function started(r: Reel) {
  reels.last = r.id;
  for (const x of reels.list)
    if (x.id !== r.id && busy(x)) {
      x.held = false;
      x.pause();
    }
}
export function toggle(r: Reel) {
  if (r.held) mine(r);
  else if (r.playing) r.pause();
  else r.play();
}
/** The reader wants it to play although they are typing. */
export function mine(r: Reel) {
  h.both = true;
  r.held = false;
  clearTimeout(timer);
  r.play();
}

/* Something else wants the reader's whole attention, or sends them back to it. */
on("hush", () => reels.list.filter(busy).forEach((r) => ((r.held = false), r.pause())));
on("resume", (id?: string) => reels.list.find((r) => r.id === id)?.play());

const h = hands();
let timer = 0;
function typed() {
  if (!prefs.pauseVideo) return;
  const now = performance.now();
  const wait = key(h, now);
  const r = reels.list.find(busy);
  if (!r) return;
  if (r.playing && !r.held && wait) {
    r.held = true;
    r.pause();
  }
  if (!r.held) return;
  clearTimeout(timer);
  timer = window.setTimeout(() => {
    if (!r.held) return;
    r.held = false;
    r.play();
  }, rest(h));
}
const into = (e: KeyboardEvent, where: string) =>
  (e.key.length === 1 || e.key === "Process") &&
  !e.ctrlKey &&
  !e.altKey &&
  !e.metaKey &&
  !!(e.target as Element | null)?.closest?.(where);
// A terminal keeps its keys to itself. In an editor, a key that something has already used (Vim's motions) writes nothing.
addEventListener(
  "keydown",
  (e) => {
    if (into(e, ".xterm")) typed();
  },
  true,
);
addEventListener("keydown", (e) => {
  if (
    !e.defaultPrevented &&
    into(e, ".monaco-editor, textarea, .toast input, [contenteditable]:not([contenteditable=false])")
  )
    typed();
});

const some = () => !!current();
const skip = (d: number) => {
  const r = current()!;
  r.seek(Math.max(0, r.at + d));
};
command(
  {
    id: "video.play",
    title: "Play or pause the video",
    group: "Video",
    keys: "Alt+K",
    icon: Play,
    when: some,
    run: () => toggle(current()!),
  },
  {
    id: "video.back",
    title: "Back 5 seconds",
    group: "Video",
    keys: "Alt+J",
    icon: Rewind,
    when: some,
    run: () => skip(-5),
  },
  {
    id: "video.on",
    title: "Forward 5 seconds",
    group: "Video",
    keys: "Alt+L",
    icon: FastForward,
    when: some,
    run: () => skip(5),
  },
  {
    id: "video.note",
    title: "Note this moment",
    group: "Video",
    keys: "Alt+S",
    icon: StickyNote,
    when: () => {
      const r = current();
      return !!r && (busy(r) || seen(r));
    },
    run: () => current()!.note(),
  },
);
