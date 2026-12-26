// A stand-in for YouTube's player: it answers the same messages in the same order as the real one was heard to, and its
// "video" is a clock. Ids say what happens: "gone…" is refused, "breaks…" stops with an error after a second, once, "slow…" needs
// a second and a half before there is a picture, and until then it takes a pause or a request for captions as badly as the real one.
import type { BrowserContext } from "playwright-core";

export async function fakeYouTube(
  context: BrowserContext,
  o: { list?: string[]; length?: number; captions?: { at: number; for: number; text: string }[]; on?: boolean } = {},
) {
  const { list = [], length = 600, captions = [], on = false } = o;
  await context.route("https://www.youtube-nocookie.com/**", (r) => {
    const u = new URL(r.request().url());
    if (u.pathname === "/api/timedtext")
      return r.fulfill({
        contentType: "application/json",
        body: JSON.stringify({
          events: captions.map((c) => ({ tStartMs: c.at * 1000, dDurationMs: c.for * 1000, segs: [{ utf8: c.text }] })),
        }),
      });
    if (!u.pathname.startsWith("/embed/")) return r.fulfill({ status: 404, body: "" });
    const id = u.pathname.slice(7);
    const ids = id === "videoseries" ? list : [id];
    return r.fulfill({
      contentType: "text/html",
      body: `<!doctype html><body style="margin:0;background:#123;color:#fff;font:20px sans-serif"><p id=t></p><script>(${play})(${JSON.stringify({ ids: list.length && u.searchParams.has("list") ? list : ids, id: ids[0], start: Number(u.searchParams.get("start") || 0), length, words: captions.length > 0, on })})</script>`,
    });
  });
}
/** Runs inside the player's frame. */
function play(o: { ids: string[]; id: string; start: number; length: number; words: boolean; on: boolean }) {
  let state = 5;
  let at = o.start;
  let id = o.id;
  let rate = 1;
  let met = false;
  let timer: any = 0;
  let starts: any = 0;
  let hurt = false;
  let last = 0;
  const say = (m: object) => parent.postMessage(JSON.stringify({ ...m, id: 1, channel: "widget" }), "*");
  const all = () => ({
    playerState: state,
    currentTime: at,
    duration: o.length,
    playbackRate: rate,
    videoData: { video_id: id, title: "Film " + id, author: "", isLive: false },
    playlist: o.ids.length > 1 ? o.ids : null,
  });
  const info = (i: object) => {
    document.querySelector("#t")!.textContent = `${id} ${state} ${at.toFixed(1)}`;
    if (met) say({ event: "infoDelivery", info: i });
  };
  const turn = (s: number) => {
    state = s;
    info(all());
  };
  const words = () => void fetch(`/api/timedtext?v=${id}&lang=en&fmt=json3`);
  const run = () => {
    if (id.startsWith("gone")) return;
    turn(-1);
    turn(3);
    clearInterval(timer);
    last = performance.now();
    if (o.words) {
      say({
        event: "apiInfoDelivery",
        info: {
          captions: {
            tracklist: [
              { languageCode: "de", kind: "" },
              { languageCode: "en", kind: "asr" },
            ],
            track: o.on ? { languageCode: "en" } : {},
          },
        },
      });
      if (o.on) words();
    }
    starts = setTimeout(
      () => {
        turn(1);
        timer = setInterval(tick, 100);
      },
      id.startsWith("slow") ? 1500 : 60,
    );
  };
  const tick = () => {
    const now = performance.now();
    at += ((now - last) / 1000) * rate;
    last = now;
    if (id.startsWith("breaks") && at > o.start + 1 && !localStorage.broke) {
      localStorage.broke = "1";
      stop(-1);
      return say({ event: "onError", info: 5 });
    }
    if (at >= o.length) {
      at = o.length;
      return stop(0);
    }
    info({ currentTime: at });
  };
  const stop = (s: number) => {
    clearInterval(timer);
    turn(s);
  };
  const does: Record<string, (...a: any[]) => void> = {
    playVideo: () => {
      if (hurt) return say({ event: "onError", info: 5 });
      if (state === 0) at = 0;
      if (state !== 1) run();
    },
    pauseVideo: () => {
      hurt ||= state === 3 && id.startsWith("slow");
      if (hurt) clearTimeout(starts);
      if (state === 1 || state === 3) stop(2);
    },
    seekTo: (t) => {
      at = t;
      if (state === 5 || state === -1) run();
      else info({ currentTime: at });
    },
    setPlaybackRate: (r) => {
      rate = r;
      info({ playbackRate: r });
    },
    playVideoAt: (i) => {
      id = o.ids[i];
      at = 0;
      run();
    },
    setOption: (m, k, v) => {
      document.body.dataset.captions = v?.languageCode || "";
      if (m === "captions" && k === "track" && v?.languageCode) words();
    },
    addEventListener: () => {},
    loadModule: () => {
      if (state !== 3 || !id.startsWith("slow")) return;
      clearTimeout(starts);
      stop(-1);
      say({ event: "onError", info: 5 });
    },
  };
  addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (m.event === "listening") {
      met = true;
      say({ event: "initialDelivery", info: all() });
      say({ event: "onReady", info: null });
      if (id.startsWith("gone")) say({ event: "onError", info: 150 });
    } else if (m.event === "command") does[m.func]?.(...m.args);
  });
  addEventListener("click", () => (state === 1 ? does.pauseVideo() : does.playVideo()));
}
