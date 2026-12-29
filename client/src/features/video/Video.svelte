<script lang="ts">
  // A video, made for studying: its length as a line with the chapters on it, what is said beside it, and a hand on it
  // from everywhere. The picture and its own controls are the player's; everything around them is ours.
  import { sight, type Scope } from "../../core/sights.svelte";
  import {
    CircleQuestionMark,
    Copy,
    Ellipsis,
    ExternalLink,
    FastForward,
    Globe,
    ListTree,
    Pause,
    Play,
    Rewind,
    Search,
    StickyNote,
  } from "@lucide/svelte";
  import { onMount, untrack } from "svelte";
  import { on as listen } from "svelte/events";
  import type { FromHelper, Line } from "../../../../shared/helper";
  import type { Source } from "../../../../shared/types";
  import { clipOf, clipUrl, type Chapter, type Transcript as Said, type VideoFacts } from "../../../../shared/web";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { emit, on } from "../../core/events.svelte";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import { arrows } from "../../ui/strip";
  import { tip } from "../../ui/tip";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { helper, site } from "../site/helper.svelte";
  import Notice from "../site/Notice.svelte";

  import { clock, lineAt, passages } from "./lines";
  import { file, frameUrl, page as own_, vimeo, youtube, type Heard, type Player, type Subtitles } from "./player";
  import { asking } from "../ask/ask.svelte";
  import { quizzes } from "../quiz/quiz.svelte";
  import About from "./About.svelte";
  import { add, mine, started, toggle, type Reel } from "./reels.svelte";
  import Track from "./Track.svelte";
  import Transcript from "./Transcript.svelte";
  import { names, why } from "./words";
  /** `visible`: it stands beside the one in front, and plays on there. */
  let { source, active, visible = active }: { source: Source; active: boolean; visible?: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.id;
  // svelte-ignore state_referenced_locally
  const clip = clipOf(source.url!);
  // svelte-ignore state_referenced_locally
  const begin = Number(source.at?.seconds) || 0;
  let root: HTMLElement;
  let frame = $state<HTMLIFrameElement>();
  let movie = $state<HTMLVideoElement>();
  /** Some lectures play on YouTube's own page and nowhere else. With the helper that page stands here, and only its player is seen. */
  let hole = $state<HTMLElement>();
  let apart = $state(false);
  let player: Player | null = null;
  let ready = $state(false);
  let phase = $state<Heard["phase"]>("idle");
  let error = $state("");
  let live = $state(false);
  let again = $state(0);
  let item = $state(clip?.id ?? "");
  let items = $state.raw<string[]>([]);
  let own = $state.raw<Chapter[]>([]);
  let facts = $state.raw<VideoFacts | null>(null);
  let asked = $state(false);
  let list = $state.raw<VideoFacts | null>(null);
  let lines = $state.raw<Line[]>([]);
  let q = $state("");
  // svelte-ignore state_referenced_locally
  const reel: Reel = $state({
    id,
    title: source.title,
    playing: false,
    held: false,
    at: begin,
    length: 0,
    play,
    pause,
    seek,
    note,
  });
  const rate = $derived<number>(prefs.videoRate ?? 1);
  /** Chapters that are being found in what is said. */
  let found = $state.raw<Chapter[]>([]);
  let finding = $state(false);
  let lost = $state("");
  const chapters = $derived(facts?.chapters.length ? facts.chapters : own.length ? own : found);
  const chapter = $derived(chapters[lineAt(chapters, reel.at)]);
  const shape = $derived(facts?.shape ?? (clip?.tall ? 9 / 16 : 16 / 9));
  const queue = $derived(
    items.length > 1
      ? items.map(
          (v, n) => list?.items?.find((x) => x.id === v) ?? { id: v, title: `Video ${n + 1}`, seconds: undefined },
        )
      : (list?.items ?? []),
  );
  const trouble = $derived(
    !clip ? why("youtube", "2", false) : error && (error === "silent" || asked) ? why(clip.on, error, !!facts) : null,
  );
  const here = (at = 0) => clipUrl({ ...clip!, id: item, tall: clip!.tall && item === clip!.id }, at);
  const mineStill = () => desk.sources.some((s) => s.id === id);

  /* ── The player speaks ── */
  let sent = { at: 0, until: 0 };
  let stopped = 0;
  function hear(h: Heard) {
    if (h.ready && !ready) {
      ready = true;
      if (apart) void captions(); // its page has them in a list, also before it plays
      if (rate !== 1) player!.rate(rate);
      if (later !== null) {
        player!.seek(later);
        later = null;
      }
    }
    if (h.item && h.item !== item) moved(h.item);
    if (h.items) items = h.items;
    if (h.length) reel.length = h.length;
    if (h.live !== undefined) live = h.live;
    if (h.chapters) own = h.chapters;
    // Right after a jump the player still tells the old time for a moment.
    if (h.at !== undefined && !(performance.now() < sent.until && Math.abs(h.at - sent.at) > 2)) {
      if (reel.playing) went(reel.at, h.at);
      reel.at = h.at;
      if (Math.abs(h.at - marked) > 5) mark();
    }
    if (h.title) call(h.title);
    if (h.error && /^1[05]\d$/.test(h.error) && helper.ready && facts && !apart) {
      apart = true;
      return;
    }
    if (h.error) {
      error = h.error;
      phase = "idle";
      reel.playing = reel.held = halt = false;
    }
    if (h.phase && h.phase !== phase) turn(h.phase);
    else if (!shown && phase === "playing" && h.at !== undefined) moves(h.at);
    if (h.tracks) {
      const first = !tracks.length;
      tracks = h.tracks;
      if (!loadingWords) worn = !!h.track;
      else if (first) choose();
    }
  }
  // Until its time moves, which in the middle of a lecture can take seconds, YouTube's player takes neither a pause nor a
  // request for captions: it stops for good (error 5). So both wait for that.
  let shown = false;
  let halt = false;
  let begun = 0;
  function pause() {
    if (clip?.on !== "youtube" || apart || shown) return player?.pause();
    halt = true;
    reel.playing = false;
  }
  function play() {
    const comes = halt && (phase === "waiting" || phase === "playing");
    halt = false;
    if (comes) reel.playing = true;
    else player?.play();
  }
  function moves(at: number) {
    if (begun && at > begun) {
      shown = true;
      if (halt) player!.pause();
      else void captions();
      halt = false;
    }
    begun = at;
  }
  function turn(to: NonNullable<Heard["phase"]>) {
    phase = to;
    begun = 0;
    if (halt) return;
    const plays = to === "playing" || to === "waiting";
    if (plays) error = "";
    if (to === "playing" && (shown || apart)) void captions();
    if (plays === reel.playing) return;
    reel.playing = plays;
    // Started in the picture itself, while it was waiting for the typing to end: the reader's word counts.
    if (plays) {
      if (reel.held && performance.now() - stopped > 400) mine(reel);
      started(reel);
      player!.rate(rate);
    } else {
      stopped = performance.now();
      mark();
    }
  }
  function moved(v: string) {
    const was = item;
    item = v;
    shown = halt = false;
    own = [];
    tracks = [];
    loadingWords = false;
    if (was) {
      reel.at = 0;
      mark();
    }
    if (mineStill()) desk.patch(id, { url: here() });
    void learn(v);
  }
  let marked = begin;
  let last = untrack(() => source.at);
  function mark() {
    if (!mineStill()) return;
    marked = reel.at;
    desk.mark(id, { seconds: phase === "ended" ? 0 : Math.floor(reel.at) });
    last = desk.sources.find((s) => s.id === id)?.at;
  }
  $effect(() => on("leaving", mark));
  /** The video's own name takes the place of the one it was opened under, and names a workspace that was started from it. */
  function call(title: string, by?: string) {
    if (!mineStill() || (title === source.title && (by ?? source.by) === source.by)) return;
    reel.title = title;
    desk.patch(
      id,
      { title, ...(by ? { by } : {}) },
      Object.values(names).find((n) => n === desk.ws!.name),
    );
  }

  /* ── And is spoken to ── */
  let later: number | null = null;
  function seek(at: number) {
    const to = Math.max(0, reel.length ? Math.min(at, reel.length - 0.2) : at);
    reel.at = to;
    sent = { at: to, until: performance.now() + 1200 };
    if (ready) player!.seek(to);
    else later = to;
  }
  /** Chosen in a list: the keys go back to the video, so that Space plays it and does not choose again. */
  function jump(at: number) {
    seek(at);
    root.focus({ preventScroll: true });
  }
  // A note, or a link with a second in it, points at another moment of a video that is already open.
  const place = $derived(source.at);
  $effect(() => {
    const p = place;
    untrack(() => {
      if (p === last) return;
      last = p;
      if (typeof p?.seconds === "number") seek(p.seconds);
    });
  });
  function note() {
    emit("capture", { kind: "video", title: source.title, url: here(), at: Math.floor(reel.at) });
  }
  /* ── What one can be asked about: a chapter, or as far as one has watched ── */
  const until = (c: Chapter) => chapters[chapters.indexOf(c) + 1]?.at ?? (reel.length || facts?.seconds || Infinity);
  /** What was said from one moment to another, with the time before each passage. */
  const said = (from: number, to: number) =>
    lines
      .filter((l) => l.at > from - 2 && l.at < to - 1)
      .map((l) => `[${clock(l.at)}] ${l.text}`)
      .join("\n");
  const span = (id: string, title: string, from: number, to: number): Scope => ({
    id: `video/${item}/${id}`,
    title,
    note: to === Infinity ? `from ${clock(from)}` : `${clock(from)} to ${clock(to)}`,
    text: () => said(from, to),
    at: { seconds: Math.floor(from) },
  });
  const stretch = (c: Chapter) => span(String(Math.round(c.at)), c.title, c.at, until(c));
  /** The chapter that has just been watched to its end. For a while there is an offer in the place of the next one's name. */
  let passed = $state.raw<Scope | null>(null);
  let fades = 0;
  function went(from: number, to: number) {
    if (!lines.length || to <= from || to - from > 5) return;
    const c = chapters.find((c) => c.at > from && c.at <= to);
    const old = c && chapters[chapters.indexOf(c) - 1];
    if (!old || c.at - old.at < 90 || quizzes.about(stretch(old).id)) return;
    passed = stretch(old);
    clearTimeout(fades);
    fades = window.setTimeout(() => (passed = null), 40_000);
  }
  function scopes(): Scope[] {
    if (!lines.length) return [];
    const minute = Math.floor(reel.at / 60);
    const end = reel.length || facts?.seconds || Infinity;
    const last = Math.max(0, minute - 10);
    return [
      ...(chapter ? [stretch(chapter)] : []),
      ...(!chapter && minute > 12 ? [span(`${last}-${minute}`, "The last ten minutes", last * 60, reel.at)] : []),
      ...(minute > 2 && chapter !== chapters[0] ? [span(`0-${minute}`, "What I have watched so far", 0, reel.at)] : []),
      span("all", "The whole video", 0, end),
      ...chapters.filter((c) => c !== chapter).map(stretch),
    ];
  }
  /** Why nobody can be asked about it. */
  function none() {
    if (!asked || (loadingWords && performance.now() - loadingSince < 20_000))
      return "The transcript is still on its way.";
    if (helper.ready && clip?.on === "youtube" && tried !== item) return "The transcript comes once the video plays.";
    return "The desk has no transcript of this video.";
  }
  $effect(() => {
    if (!active) return;
    return sight({
      id: "reading",
      kind: "moment",
      order: 10,
      scopes,
      none,
      title: () => `${source.title} at ${clock(reel.at)}`,
      get: () =>
        lines
          .filter((l) => l.at > reel.at - 100 && l.at < reel.at + 25)
          .map((l) => `${clock(l.at)} ${l.text}`)
          .join("\n") || `The video "${source.title}" at ${clock(reel.at)}. It has no transcript.`,
      offers: () => (lines.length ? ["Explain what was just said"] : []),
    });
  });
  const speed = (r: number) => {
    setPref("videoRate", r);
    player?.rate(r);
  };
  $effect(() => {
    void again;
    if (!clip || !(frame || movie || hole)) return;
    const p = (player = hole
      ? own_(
          hole,
          id,
          untrack(() => ({ ...clip, id: item })),
          untrack(() => reel.at),
          hear,
        )
      : clip.on === "file"
        ? file(movie!, hear)
        : clip.on === "vimeo"
          ? vimeo(frame!, hear)
          : youtube(frame!, hear));
    const quiet = setTimeout(() => {
      if (!untrack(() => ready)) error = "silent";
    }, 15000);
    return () => {
      clearTimeout(quiet);
      p.end();
    };
  });
  $effect(() => {
    // What there is to say about it stands where the picture was.
    if (hole) site.show(id, visible && !trouble && desk.ws?.view !== "code");
  });
  function retry() {
    error = "";
    ready = shown = halt = false;
    later = reel.at || null;
    again++;
  }
  $effect(() => {
    if (error !== "silent") return;
    addEventListener("online", retry);
    return () => removeEventListener("online", retry);
  });

  /* ── What is known about it ── */
  const look = (url: string) => api.get<VideoFacts>("/web/video?url=" + encodeURIComponent(url)).catch(() => null);
  async function learn(v: string) {
    facts = null;
    asked = false;
    lines = [];
    found = [];
    lost = "";
    if (!clip || !v) return;
    const [f, t] = await Promise.all([
      look(clipUrl({ ...clip, id: v, list: undefined })),
      clip.on === "youtube" ? api.get<Said | null>("/web/lines/" + v).catch(() => null) : null,
    ]);
    if (item !== v) return;
    facts = f;
    asked = true;
    if (f?.apart && helper.ready) apart = true;
    if (f?.title) call(f.title, f.by);
    if (t?.lines.length && !lines.length) lines = passages(t.lines);
  }
  // Nobody but YouTube's own player is given the captions. So it is asked to load them, the helper reads them along
  // (see helper/site.js), and they are taken off the picture again unless the reader had them on.
  let tried = "";
  let tracks: Subtitles[] = [];
  let worn = false;
  let loadingWords = false;
  let loadingSince = 0;
  async function captions() {
    const v = item;
    if (tried === v || !helper.ready || clip?.on !== "youtube") return;
    tried = v;
    await new Promise((r) => setTimeout(r, 600));
    if (item !== v || lines.length || worn) return;
    if (!apart && phase !== "playing") return void (tried = "");
    loadingWords = true;
    loadingSince = performance.now();
    player!.captions!("load");
    choose();
  }
  function choose() {
    if (!loadingWords || !tracks.length) return;
    const en = tracks.filter((t) => t.languageCode.startsWith("en"));
    player!.captions!(en.find((t) => t.kind !== "asr") ?? en[0] ?? tracks.find((t) => t.kind === "asr") ?? tracks[0]);
  }
  onMount(() =>
    on("captions", (m: Extract<FromHelper, { on: "captions" }>) => {
      if (m.video !== item) return;
      if (!lines.length) {
        lines = passages(m.lines);
        void api.put("/web/lines/" + item, { lang: m.lang, lines: m.lines }).catch(() => {});
      }
      if (loadingWords) player?.captions?.(null);
      loadingWords = false;
    }),
  );
  onMount(() => {
    const off = add(reel);
    void learn(item);
    void quizzes.load();
    if (clip?.list)
      void look(clipUrl({ on: "youtube", id: "", list: clip.list })).then((l) => {
        list = l;
        if (l && !item) call(l.title, l.by);
      });
    return off;
  });

  $effect(() => {
    if (!active) return;
    desk.said = [source.title, facts?.about].filter(Boolean).join("\n");
    return () => (desk.said = "");
  });

  /** Most lectures have no chapters: they are found in the transcript, once. */
  async function divide() {
    const v = item;
    if (finding || !(await asking.helped())) return;
    finding = true;
    lost = "";
    try {
      const r = await fetch("/api/web/chapters/" + v, { method: "POST" });
      if (!r.ok || !r.body)
        throw new Error((await r.json().catch(() => null))?.error ?? "Your machine is not answering.");
      const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
      for (let rest = ""; ;) {
        const { value, done } = await reader.read();
        if (done || item !== v) break;
        const l = (rest + value).split("\n");
        rest = l.pop()!;
        for (const x of l.map((y) => JSON.parse(y) as Chapter | { error: string }))
          if ("error" in x) throw new Error(x.error);
          else found = [...found, x];
      }
    } catch (e: any) {
      if (item === v) {
        lost = e.message;
        found = [];
      }
    } finally {
      finding = false;
    }
  }

  /* ── Beside it ── */
  const parts = $derived([
    ...(lines.length ? [["said", "Transcript"]] : []),
    ...(chapters.length || (lines.length && clip?.on === "youtube") ? [["chapters", "Chapters"]] : []),
    ...(queue.length ? [["list", "Playlist"]] : []),
    ...(facts?.about ? [["about", "About"]] : []),
  ] as [string, string][]);
  // Nothing is left to do here but go elsewhere. While it may still play, or something else in the list does, the rest stays.
  // What was said in it can be read all the same, and asked about.
  const alone = $derived(!!trouble && !lines.length && !(trouble.retry ? parts.length : queue.length));
  // The one the reader looked at last, or else the playlist they came for, or else the words.
  const has = (p: string) => parts.some(([x]) => x === p);
  const part = $derived(has(prefs.videoPart) ? prefs.videoPart : clip?.list && has("list") ? "list" : parts[0]?.[0]);
  const page = () => {
    const s = {
      ...$state.snapshot(source),
      id: crypto.randomUUID().slice(0, 8),
      kind: "site" as const,
      url: here(reel.at),
      at: {},
    };
    // Beside the one in front it stays there.
    desk.set({ sources: desk.sources.map((x) => (x.id === id ? s : x)), ...(active ? { active: s.id } : {}) });
  };
  const tab = () => {
    player?.pause();
    window.open(here(reel.at), "_blank", "noopener");
  };
  const speeds = (): Item[] =>
    [0.75, 1, 1.25, 1.5, 1.75, 2].map((r) => ({
      label: r === 1 ? "Normal" : r + "×",
      checked: r === rate,
      run: () => {
        speed(r);
        root.focus({ preventScroll: true });
      },
    }));
  const more = (): Item[] => [
    {
      label: "Copy address at this moment",
      icon: Copy,
      note: clock(reel.at),
      run: () => navigator.clipboard.writeText(here(reel.at)).then(() => toast("Copied the address"), fail),
    },
    "line",
    ...(helper.ready && clip?.on !== "file" ? [{ label: "Open as a page", icon: Globe, run: page }] : []),
    { label: "Open in your browser", icon: ExternalLink, run: tab },
  ];
  $effect(() => {
    if (active && desk.takes(id)) root.focus({ preventScroll: true });
  });
  // The player takes the keyboard when it is clicked, and with it every shortcut. It gets the click; the keys come back.
  const back = () =>
    setTimeout(() => {
      if (frame && document.activeElement === frame) root.focus({ preventScroll: true });
    });
  const keys = (el: HTMLElement) =>
    listen(el, "keydown", (e) => {
      if (e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey) return;
      const t = e.target as HTMLElement;
      if (e.key === "Escape") {
        if (t.closest("input") && q) q = "";
        else ide.editor?.focus();
        return;
      }
      if (t.closest("input, button, [role=slider]")) return;
      const f = {
        " ": () => toggle(reel),
        k: () => toggle(reel),
        ArrowLeft: () => seek(reel.at - 5),
        ArrowRight: () => seek(reel.at + 5),
      }[e.key];
      if (f && !trouble) {
        e.preventDefault();
        f();
      }
    });
</script>

<svelte:window onblur={back} />

{#snippet notice(name?: string)}{#if trouble}<Notice {name} title={trouble.title} text={trouble.text}>
      {#if trouble.retry}<Button onclick={retry}>Try again</Button>{/if}{#if trouble.enter}<Button
          look="quiet"
          onclick={() =>
            desk.add({
              kind: "site",
              title: "YouTube",
              url: "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2F",
            })}
        >
          Sign in to YouTube
        </Button>{/if}{#if clip && clip.on !== "file" && helper.ready && !trouble.retry}<Button
          icon={Globe}
          onclick={page}
        >
          Open as a page
        </Button>{/if}<Button
        look={trouble.retry || helper.ready ? "quiet" : "line"}
        icon={ExternalLink}
        onclick={() => (clip ? tab() : window.open(source.url, "_blank", "noopener"))}
      >
        Open in your browser
      </Button>
    </Notice>{/if}{/snippet}

<div bind:this={root} class={["video", { split: parts.length > 0 }]} tabindex="-1" {@attach keys}>
  {#if alone}{@render notice(clip ? (source.by ?? names[clip.on]) : undefined)}{:else}
    <div class="watch">
      <div class="stage" style:--shape={shape}>
        {#key again}{#if clip?.on === "file"}<!-- svelte-ignore a11y_media_has_caption --><video
              bind:this={movie}
              src={clip.id + (begin ? "#t=" + begin : "")}
              preload="metadata"
              playsinline
              controls
            ></video>
          {:else if apart}<div class="hole" bind:this={hole}></div>
          {:else if clip}<iframe
              bind:this={frame}
              src={frameUrl(clip, begin)}
              title={source.title}
              allow="autoplay; fullscreen; encrypted-media; picture-in-picture; focus-without-user-activation 'none'"
              referrerpolicy="strict-origin-when-cross-origin"
            ></iframe>{/if}{/key}
        {@render notice()}
      </div>
      {#if !live}<Track at={reel.at} length={reel.length || facts?.seconds || 0} {chapters} onseek={seek} />{/if}
      <div class="row">
        <Button
          look="path"
          size="s"
          icon={reel.playing ? Pause : Play}
          label={reel.playing ? "Pause" : "Play"}
          keys="Alt+K"
          onclick={() => toggle(reel)}
        />
        {#if live}<span class="label">Live</span>{:else}<Button
            look="quiet"
            size="s"
            icon={Rewind}
            label="Back 5 seconds"
            keys="Alt+J"
            onclick={() => seek(reel.at - 5)}
          /><Button
            look="quiet"
            size="s"
            icon={FastForward}
            label="Forward 5 seconds"
            keys="Alt+L"
            onclick={() => seek(reel.at + 5)}
          />
          <span class="time num">
            <b>{clock(reel.at)}</b><span class="of">/ {clock(reel.length || facts?.seconds || 0)}</span>
          </span>{/if}
        <span class="where cut">
          {#if reel.held}Waits while you type{:else if passed}<button
              class="cut"
              onclick={() => void quizzes.start(passed!).catch(fail)}
              {@attach tip("Four questions about it, answered in your own words")}
            >
              Quiz me on “{passed.title}”
            </button>{:else}{chapter?.title ?? ""}{/if}
        </span>
        <Menu items={speeds} align="end" width={132}>
          {#snippet button({ toggle: open })}<Button look="quiet" size="s" label="Speed" onclick={open}>
              {rate}×
            </Button>{/snippet}
        </Menu>
        <Button look="quiet" size="s" icon={StickyNote} label="Note this moment" keys="Alt+S" onclick={note} />
        <Menu items={more} align="end" width={264}>
          {#snippet button({ toggle: open })}<Button
              look="quiet"
              size="s"
              icon={Ellipsis}
              label="More"
              onclick={open}
            />{/snippet}
        </Menu>
      </div>
      <div class="name">
        <h2>{source.title}</h2>
        {#if source.by}<p>{source.by}</p>{/if}
      </div>
    </div>
    {#if parts.length}
      <section class="beside">
        <div class="heads">
          <div role="tablist" aria-label="About this video" {@attach arrows}>
            {#each parts as [p, label]}<button
                role="tab"
                tabindex={part === p ? 0 : -1}
                aria-selected={part === p}
                onclick={() => setPref("videoPart", p)}
              >
                {label}{#if p === "list"}<span class="num">{queue.length}</span>{/if}
              </button>{/each}
          </div>
          {#if part === "said"}<label class="find">
              <Search size={13} strokeWidth={1.75} /><input
                bind:value={q}
                placeholder="Search"
                aria-label="Search the transcript"
                spellcheck="false"
              />
            </label>{/if}
        </div>
        <div class="part">
          {#if part === "said"}<Transcript {lines} at={reel.at} {q} onseek={jump} />
          {:else if part === "about"}<About about={facts!.about!} onseek={jump} />
          {:else if part === "chapters" && !chapters.length}<Blank>
              {lost ||
                (finding
                  ? "Looking for them in what is said."
                  : "This video has no chapters. They can be found in what is said.")}{#snippet action()}{#if !finding}<Button
                    icon={ListTree}
                    onclick={() => void divide().catch(fail)}
                  >
                    {lost ? "Try again" : "Find the chapters"}
                  </Button>{/if}{/snippet}
            </Blank>
          {:else if part === "chapters"}<ol class="stops">
              {#each chapters as c, n (c.at)}{const s = $derived(stretch(c))}{const had = $derived(quizzes.about(s.id))}
                <li>
                  <button
                    class={{ on: c === chapter, past: c.at <= reel.at, end: n === chapters.length - 1 }}
                    onclick={() => jump(c.at)}
                  >
                    <i></i><span>{c.title}</span><span class="num">{clock(c.at)}</span>
                  </button>{#if lines.length}<Button
                      look="quiet"
                      size="s"
                      class={had?.total ? "quiz had" : "quiz"}
                      icon={had?.total ? undefined : CircleQuestionMark}
                      label="Quiz me on this chapter"
                      about={had?.total
                        ? had.done < had.total
                          ? `${had.done} of ${had.total} questions answered. Go on with them`
                          : `${had.right} of ${had.total} understood. Ask me more`
                        : "Quiz me on this chapter"}
                      onclick={() => void quizzes.start(s).catch(fail)}
                    >
                      {#if had?.total}{had.right}/{had.total}{/if}
                    </Button>{/if}
                </li>{/each}
            </ol>
          {:else}<ol class="queue">
              {#each queue as v, n (n)}<li>
                  <button
                    class={{ on: v.id === item }}
                    aria-current={v.id === item || undefined}
                    onclick={() => player?.pick?.(n)}
                  >
                    <span class="num">{n + 1}</span><span>{v.title}</span>{#if v.seconds}<span class="num">
                        {clock(v.seconds)}
                      </span>{/if}
                  </button>
                </li>{/each}
            </ol>{/if}
        </div>
      </section>
    {/if}{/if}
</div>

<style>
  .video {
    position: relative;
    container: video / size;
    display: flex;
    flex-direction: column;
    height: 100%;
    outline: none;
    overflow: auto;
  }
  .watch {
    flex: none;
  }
  .video:not(.split) .watch {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }
  /* The picture is as wide as the pane, and gives way when there would be no room left to read under it. */
  .stage {
    position: relative;
    flex: 0 1 auto;
    width: 100%;
    min-height: 200px;
    aspect-ratio: var(--shape);
    background: #000;
  }
  .split .stage {
    max-height: max(200px, 45cqh, 100cqh - 320px);
  }
  .stage:has(:global(.notice)) {
    min-height: 230px;
  }
  iframe,
  .hole,
  video {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    border: 0;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 2px;
    height: 32px;
    padding: 0 9px 0 12px;
  }
  .time {
    display: flex;
    gap: 1ch;
    margin: 0 4px 0 8px;
    font-size: 12px;
    white-space: nowrap;
    color: var(--ink-4);
  }
  .time b {
    font-weight: 500;
    color: var(--ink);
  }
  .where {
    flex: 1;
    padding: 0 6px;
    color: var(--ink-3);
    font-size: 12.5px;
  }
  .where button {
    max-width: 100%;
    color: var(--path);
    font: inherit;
    vertical-align: bottom;
  }
  .where button:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .row > .label {
    margin-left: 10px;
  }
  .name {
    padding: 10px 16px 14px;
  }
  h2 {
    font: 600 16px/1.35 var(--sans);
    overflow-wrap: anywhere;
  }
  .name p {
    margin-top: 2px;
    color: var(--ink-3);
  }
  .beside {
    position: relative;
    display: flex;
    flex-direction: column;
    flex: 1 0 180px;
    height: 0;
    min-width: 0;
    border-top: 1px solid var(--line);
  }
  .heads {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex: none;
    height: var(--h-tool);
    padding: 0 8px 0 6px;
    border-bottom: 1px solid var(--line);
  }
  [role="tablist"] {
    display: flex;
    height: 100%;
  }
  [role="tab"] {
    position: relative;
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 0 10px;
    color: var(--ink-3);
    font: var(--t-control);
  }
  [role="tab"]:hover {
    color: var(--ink);
  }
  [aria-selected="true"] {
    color: var(--ink);
  }
  [aria-selected="true"]::after {
    content: "";
    position: absolute;
    left: 10px;
    right: 10px;
    bottom: -1px;
    height: 2px;
    background: var(--path);
  }
  .find {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    width: 150px;
    height: 24px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-4);
  }
  .find:hover {
    background: var(--hover);
  }
  .find:focus-within {
    background: var(--bg);
    box-shadow: 0 0 0 1px var(--line-3);
  }
  input {
    flex: 1;
    min-width: 0;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 12.5px/1 var(--sans);
  }
  .part {
    position: relative;
    flex: 1;
    min-height: 0;
  }
  ol {
    height: 100%;
    overflow: auto;
    padding: 6px 0 24px;
    overscroll-behavior: contain;
  }
  li button {
    position: relative;
    display: flex;
    align-items: baseline;
    gap: 10px;
    width: 100%;
    padding: 7px 16px;
    color: var(--ink-2);
    line-height: 1.45;
  }
  li button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  li button > span:not(.num) {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .on {
    color: var(--ink);
    font-weight: 550;
  }
  /* The same line as above, standing up. */
  .stops li {
    display: flex;
    align-items: center;
  }
  .stops li:hover {
    background: var(--hover);
  }
  .stops li > button {
    flex: 1;
    min-width: 0;
    padding-left: 38px;
    padding-right: 8px;
  }
  /* What the questions about a chapter came to, or the way to them when the pointer is there. */
  .stops :global(.quiz) {
    width: 44px;
    margin-right: 8px;
    padding: 0;
    opacity: 0;
  }
  .stops li:is(:hover, :focus-within) :global(.quiz),
  .stops :global(.quiz.had),
  .stops li:has(> .on) :global(.quiz) {
    opacity: 1;
  }
  .stops :global(.quiz.had) {
    color: var(--path);
  }
  .stops i {
    position: absolute;
    left: 17px;
    top: 11.5px;
    z-index: 1;
    width: 10px;
    height: 10px;
    border: 2px solid var(--line-3);
    border-radius: 50%;
    background: var(--surface);
  }
  .stops button::before {
    content: "";
    position: absolute;
    left: 20.5px;
    top: 16px;
    height: 100%;
    width: 3px;
    background: var(--line-2);
  }
  .stops .end::before {
    display: none;
  }
  .stops .past i {
    border-color: var(--path);
  }
  .stops .past:not(.on)::before {
    background: var(--path);
  }
  .stops .on i {
    background: var(--path);
  }
  .queue .num:first-child {
    width: 20px;
    text-align: right;
  }
  .queue .on .num:first-child {
    color: var(--path);
  }
  /* With the notes open under it, what is said matters more than a title the tab has too. */
  @container video (height < 560px) and (width < 960px) {
    .split .name {
      display: none;
    }
  }
  @container video (height < 440px) and (width < 960px) {
    .split .stage {
      min-height: 150px;
      max-height: 42cqh;
    }
    .split .beside {
      flex-basis: 120px;
    }
  }
  /* Room for both: the words stand beside the picture. */
  @container video (width >= 960px) {
    .split .watch {
      position: absolute;
      inset: 0 380px 0 0;
      display: flex;
      flex-direction: column;
      overflow: auto;
    }
    .split .stage {
      max-height: none;
    }
    .beside {
      position: absolute;
      inset: 0 0 0 auto;
      width: 380px;
      height: auto;
      border-top: 0;
      border-left: 1px solid var(--line);
    }
  }

  @container video (width < 440px) {
    .where {
      visibility: hidden;
      padding: 0;
    }
    .of {
      display: none;
    }
    .find {
      width: 110px;
    }
    .name {
      padding: 8px 14px 12px;
    }
  }
</style>
