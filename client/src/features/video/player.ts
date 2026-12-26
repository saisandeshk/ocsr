// Three kinds of players, spoken to in one way. YouTube and Vimeo each answer to messages, described in their own
// player scripts; those scripts are not loaded, because a few messages are all that is needed.
import { clipUrl, type Chapter, type Clip } from "../../../../shared/web";
import { site } from "../site/helper.svelte";

export type Subtitles = { languageCode: string; kind?: string };
/** What a player reports, a few facts at a time. */
export type Heard = Partial<{
  ready: boolean;
  phase: "idle" | "playing" | "paused" | "waiting" | "ended";
  at: number;
  length: number;
  live: boolean;
  title: string;
  error: string;
  item: string;
  items: string[];
  chapters: Chapter[];
  tracks: Subtitles[];
  track: Subtitles | null;
}>;
export type Player = {
  play(): void;
  pause(): void;
  seek(at: number): void;
  rate(r: number): void;
  /** Goes to a video of the playlist. */ pick?(i: number): void;
  /** Loads the captions, or takes them off again. */ captions?(t: Subtitles | "load" | null): void;
  end(): void;
};

const listen = (frame: HTMLIFrameElement, origin: string, f: (m: any) => void) => {
  const on = (e: MessageEvent) => {
    if (e.source !== frame.contentWindow || e.origin !== origin) return;
    let m = e.data;
    if (typeof m === "string")
      try {
        m = JSON.parse(m);
      } catch {
        return;
      }
    f(m);
  };
  addEventListener("message", on);
  return () => removeEventListener("message", on);
};

const tube = "https://www.youtube-nocookie.com";
const phases: Record<number, Heard["phase"]> = {
  [-1]: "idle",
  0: "ended",
  1: "playing",
  2: "paused",
  3: "waiting",
  5: "idle",
};
export function frameUrl(c: Clip, start = 0) {
  const t = Math.floor(start);
  if (c.on === "vimeo")
    return `https://player.vimeo.com/video/${c.id}?dnt=1&playsinline=1${c.hash ? "&h=" + c.hash : ""}${t ? `#t=${t}s` : ""}`;
  return `${tube}/embed/${c.id || "videoseries"}?${new URLSearchParams({ enablejsapi: "1", rel: "0", playsinline: "1", origin: location.origin, ...(c.list ? { list: c.list } : {}), ...(t ? { start: String(t) } : {}) })}`;
}

export function youtube(frame: HTMLIFrameElement, hear: (h: Heard) => void): Player {
  const post = (m: object) =>
    frame.contentWindow?.postMessage(JSON.stringify({ id: 1, channel: "widget", ...m }), tube);
  const tell = (func: string, ...args: unknown[]) => post({ event: "command", func, args });
  // It answers only after it was greeted, and a greeting sent too early is lost.
  let met = false;
  const greet = () => {
    if (met) return;
    post({ event: "listening" });
    tell("addEventListener", "onError");
  };
  const again = setInterval(greet, 250);
  frame.addEventListener("load", greet);
  const off = listen(frame, tube, (m) => {
    met = true;
    clearInterval(again);
    const i = m.info;
    if (m.event === "onError") return hear({ error: String(i) });
    if (m.event === "onReady") return hear({ ready: true });
    if (m.event === "apiInfoDelivery" && i?.captions)
      return hear({
        tracks: i.captions.tracklist || [],
        track: i.captions.track?.languageCode ? i.captions.track : null,
      });
    if ((m.event !== "infoDelivery" && m.event !== "initialDelivery") || !i) return;
    const h: Heard = {};
    const v = i.videoData;
    if (i.playerState !== undefined) h.phase = phases[i.playerState];
    if (i.currentTime !== undefined) h.at = i.currentTime;
    if (i.duration) h.length = i.duration;
    if (v) {
      if (v.title) h.title = v.title;
      h.live = !!v.isLive;
      if (v.video_id) h.item = v.video_id;
    }
    if (Array.isArray(i.playlist)) h.items = i.playlist;
    hear(h);
  });
  return {
    play: () => tell("playVideo"),
    pause: () => tell("pauseVideo"),
    seek: (at) => tell("seekTo", at, true),
    rate: (r) => tell("setPlaybackRate", r),
    pick: (i) => tell("playVideoAt", i),
    captions: (t) => (t === "load" ? tell("loadModule", "captions") : tell("setOption", "captions", "track", t || {})),
    end: () => {
      clearInterval(again);
      off();
    },
  };
}

/** YouTube's own page, for a video that plays nowhere else: the helper shows its player and nothing around it. It takes the helper. */
export function page(hole: HTMLElement, id: string, clip: Clip, start: number, hear: (h: Heard) => void): Player {
  const tell = (what: "play" | "pause" | "seek" | "rate" | "words" | "bare", at?: number) =>
    site.ask(id, { ask: "film", do: what, at });
  let met = false;
  const greet = () => site.ask(id, { ask: "film" });
  // It is said again until it answers: the page has much to load before its player is there.
  const again = setInterval(greet, 700);
  const shut = site.open(id, clipUrl({ ...clip, list: undefined }, start), hole, (m) => {
    if (m.say === "here") {
      met = false;
      greet();
    } else if (m.say === "failed") hear({ error: "silent" });
    else if (m.say === "film") {
      if (!met) hear({ ready: true });
      met = true;
      clearInterval(again);
      const { phase, at, length, item } = m;
      if (m.error) return hear({ error: "stopped" });
      hear({
        phase,
        ...(at !== undefined ? { at } : {}),
        ...(length ? { length } : {}),
        ...(item ? { item } : {}),
      });
    }
  });
  return {
    play: () => tell("play"),
    pause: () => tell("pause"),
    seek: (at) => tell("seek", at),
    rate: (r) => tell("rate", r),
    captions: (t) => tell(t === null ? "bare" : "words"),
    end: () => {
      clearInterval(again);
      shut();
    },
  };
}

export function vimeo(frame: HTMLIFrameElement, hear: (h: Heard) => void): Player {
  const home = "https://player.vimeo.com";
  const tell = (method: string, value?: unknown) => frame.contentWindow?.postMessage({ method, value }, home);
  const off = listen(frame, home, (m) => {
    const d = m.data;
    if (m.event === "ready") {
      for (const e of ["timeupdate", "play", "pause", "ended", "bufferstart", "bufferend", "error"])
        tell("addEventListener", e);
      tell("getDuration");
      tell("getChapters");
      hear({ ready: true, phase: "idle" });
    } else if (m.event === "error") {
      if (d?.method === undefined) hear({ error: d?.name || "error" });
    } else if (m.event === "timeupdate") hear({ at: d.seconds, length: d.duration });
    else if (m.event) {
      const phase = (
        { play: "playing", pause: "paused", ended: "ended", bufferstart: "waiting", bufferend: "playing" } as const
      )[m.event as "play"];
      if (phase) hear({ phase });
    } else if (m.method === "getDuration" && m.value) hear({ length: m.value });
    else if (m.method === "getChapters" && m.value?.length > 1)
      hear({ chapters: m.value.map((c: any) => ({ at: c.startTime, title: c.title })) });
  });
  return {
    play: () => tell("play"),
    pause: () => tell("pause"),
    seek: (at) => tell("setCurrentTime", at),
    rate: (r) => tell("setPlaybackRate", r),
    end: off,
  };
}

export function file(el: HTMLVideoElement, hear: (h: Heard) => void): Player {
  const stop = new AbortController();
  const on = (names: string, f: () => void) =>
    names.split(" ").forEach((n) => el.addEventListener(n, f, { signal: stop.signal }));
  // A film that was recorded as it was sent does not know how long it is.
  on("loadedmetadata durationchange", () =>
    hear({ ready: true, length: Number.isFinite(el.duration) ? el.duration : 0 }),
  );
  on("timeupdate seeked", () => hear({ at: el.currentTime }));
  on("error", () => hear({ error: "file" }));
  on("playing", () => hear({ phase: "playing" }));
  on("pause", () => hear({ phase: el.ended ? "ended" : "paused" }));
  on("ended", () => hear({ phase: "ended" }));
  on("waiting", () => hear({ phase: "waiting" }));
  return {
    play: () => void el.play().catch(() => {}),
    pause: () => el.pause(),
    seek: (at) => {
      el.currentTime = at;
    },
    rate: (r) => {
      el.playbackRate = el.defaultPlaybackRate = r;
    },
    end: () => stop.abort(),
  };
}
