<script lang="ts" module>
  import { sight, type Scope } from "../../core/sights.svelte";
  import type { Trail } from "./trail";
  /** Every open site's history: a step back in one must not move another. */
  const trails = new Map<string, Trail>();
  let seq = 0;
</script>

<script lang="ts">
  // A website beside the code. With the helper the page lies in the room this component leaves for it, signed in and with
  // the study tools; in an ordinary browser window, pages that allow it are shown in a plain frame.
  import {
    Archive,
    ArrowDown,
    ArrowLeft,
    ArrowRight,
    ArrowUp,
    CirclePlay,
    Copy,
    Ellipsis,
    ExternalLink,
    FileCode,
    FolderDown,
    Footprints,
    ListPlus,
    Milestone,
    Moon,
    PanelRight,
    RotateCw,
    Search,
    StickyNote,
    X,
    ZoomIn,
    ZoomOut,
  } from "@lucide/svelte";
  import { onMount, untrack } from "svelte";
  import type { Place, SiteAsk, SiteSays } from "../../../../shared/helper";
  import { enter, portOf, through } from "../../../../shared/ports";
  import type { Route, Source } from "../../../../shared/types";
  import { addressOf, filmOf, filmsIn, type Look } from "../../../../shared/web";
  import { api } from "../../core/api";
  import { roadmap } from "../../core/atlas.svelte";
  import { command, run } from "../../core/commands.svelte";
  import { desk, identify } from "../../core/desk.svelte";
  import { emit, on } from "../../core/events.svelte";
  import { look, prefs } from "../../core/prefs.svelte";
  import { sourceViews } from "../../core/registry";
  import { dismiss, fail, toast } from "../../core/toast.svelte";
  import { offerOf } from "../../../../shared/take";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { again, follow, followed, within } from "../course/course.svelte";
  import { here as trip, openRoute } from "../route/route.svelte";
  import {
    archived,
    gate,
    hostOf,
    nameOf,
    pretty,
    siteName,
    split,
    titleOf,
    trouble,
    typed,
    unlocked,
    walled,
  } from "./address";
  import { toFile } from "./code";
  import { helper, hostPrefs, pressedIn, setHost, site, toEditor, writing } from "./helper.svelte";
  import Notice from "./Notice.svelte";
  import { take } from "../take/take.svelte";
  import { around } from "../walk/walk.svelte";
  import { terminals } from "../terminal/terminals.svelte";
  import { arrive, start, walkable } from "./trail";

  /** `visible`: it stands beside the one in front. */
  let { source, active, visible = active }: { source: Source; active: boolean; visible?: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.id;
  // svelte-ignore state_referenced_locally
  const first = split(source.url!).url;
  let url = $state(first);
  let trail = $state.raw(start());
  let loading = $state(true);
  let failed = $state<{ url: string; error: string } | null>(null);
  /** The first page of this tab has been silent for a while. It may still come. */
  let silent = $state(false);
  /** The site says that this page no longer exists. */
  let gone = $state(false);
  /** What the browser says it is, when it is more than its address. */
  let type = $state<string>();
  const offer = $derived(portOf(url) ? undefined : offerOf(url, type));
  let seen = $state.raw<Look | null>(null);
  let hole = $state<HTMLElement>();
  let field = $state<HTMLInputElement>();
  let draft = $state<string | null>(null);
  /** The address that was there when the reader last wrote in the field. */
  let over = "";
  let finding = $state(false);
  let q = $state("");
  let found = $state({ n: 0, i: 0 });
  let box = $state<HTMLInputElement>();
  let nudge = $state(0);
  const at = $derived(pretty(url));
  /** A program of the reader's own shows itself as it is, unless they want it dark. */
  const mine = $derived(!!portOf(url));
  const host = $derived(hostOf(through(url, location.origin)));
  /** How large the page can be here with its text whole. That is its size, unless the reader has chosen another. */
  let fit = $state(1);
  const chosen = $derived(hostPrefs(host).zoom);
  const zoom = $derived(chosen ?? fit);
  const dark = $derived(hostPrefs(host).dark ?? (!mine && prefs.darkPages));
  const bad = $derived(failed ? trouble(failed.url, failed.error) : silent ? trouble(url, "SILENT") : null);
  const live = $derived(helper.ready && !bad);
  const patch = (change: Partial<Source>, stood?: string) =>
    desk.sources.some((s) => s.id === id) && desk.patch(id, change, stood);
  const named = titleOf(first);

  /* ── The page speaks ── */
  function hear(m: SiteSays) {
    if (m.say === "loading") {
      loading = true;
      failed = null;
    } else if (m.say === "loaded") {
      loading = false;
      if (m.saved) void wentAway(m.saved);
    } else if (m.say === "failed") {
      loading = false;
      void fell(m.url, m.error);
    } else if (m.say === "here") here(m);
    else if (m.say === "title") call(m.title, m.head);
    else if (m.say === "icon") patch({ icon: m.data || undefined });
    else if (m.say === "scroll") {
      if (visible && !active && !document.hasFocus()) desk.show(id); // it is this one of the two that is read
      if (active && !document.hasFocus()) desk.at("read"); // the keys are in its frame, where the desk cannot see them
      trail.steps[trail.i].at = m.at;
      mark(m.at);
      if (Math.abs(m.at.h - tall) > 200) {
        tall = m.at.h;
        survey();
      }
    } else if (m.say === "open") void beside(m.url, m.quiet).catch(fail);
    else if (m.say === "take" && m.self) offered(m.url, m.name);
    else if (m.say === "take") void keepFile(m.url, m.name).catch(fail);
    else if (m.say === "note") emit("capture", { kind: "site", text: m.text, url: m.url, title: source.title });
    else if (m.say === "code") void keep(m.text, m.hints).catch(fail);
    else if (m.say === "looks") waits.looks?.(m.text);
    else if (m.say === "page") waits.page?.(m.html);
    else if (m.say === "parts") parts = m.list;
    else if (m.say === "found") found = { n: m.n, i: m.i };
    else if (m.say === "zoom") scale(m.by);
    else if (m.say === "fit") fit = m.scale;
  }
  /** Its sections, for what one can be asked about. A page that grows is asked again. */
  let parts = $state.raw<{ title: string; depth: number; y: number }[]>([]);
  let tall = 0;
  const survey = () => setTimeout(() => active && live && site.ask(id, { ask: "parts" }), 500);
  /** Somebody wants to see where something is explained. */
  $effect(() =>
    on("place", (e: { id: string; at?: Place }) => {
      if (e.id === id && e.at?.y !== undefined) site.ask(id, { ask: "scroll", at: { ...e.at, h: e.at.h ?? 0 } });
    }),
  );
  $effect(() => {
    if (active && live && !loading) untrack(survey);
  });
  function scopes(): Scope[] {
    const page = `site/${url.replace(/#.*/, "")}`;
    const all: Scope = { id: page, title: source.title, note: "the whole page", text: () => words({ all: true }) };
    const y = source.at?.y ?? 0;
    // The heading that stands at the top of the window, or has just gone out of it.
    const now = parts.findLastIndex((p) => p.y <= y + 160);
    const section = (n: number): Scope => ({
      id: `${page}#${n}-${parts[n].title.slice(0, 40)}`,
      title: parts[n].title,
      note: "this section",
      text: () => words({ part: n }),
      at: { y: Math.max(0, parts[n].y - 12), h: source.at?.h },
    });
    const top = Math.min(...parts.map((p) => p.depth));
    return [
      ...(now > 0 ? [section(now)] : []),
      all,
      ...parts.flatMap((p, n) =>
        n !== now && p.depth <= (parts.filter((x) => x.depth === top).length > 1 ? top : top + 1) && n > 0
          ? [{ ...section(n), note: undefined }]
          : [],
      ),
    ];
  }
  /** Who waits for an answer of the page. An older helper does not know the question, and stays silent. */
  const waits: { looks?: (text: string) => void; page?: (html: string) => void } = {};
  const answer = (say: "looks" | "page", ask: SiteAsk) =>
    new Promise<string>((done) => {
      const end = (text: string) => {
        clearTimeout(late);
        delete waits[say];
        done(text);
      };
      const late = setTimeout(() => end(""), 1200);
      waits[say] = end;
      site.ask(id, ask);
    });
  /** What the page says: what can be seen of it, all of it, or a section. */
  const words = (what: { all?: boolean; part?: number } = {}) => answer("looks", { ask: "look", ...what });

  /* ── What is it: a course, the page of a lecture? ── */
  const page = $derived(addressOf(url));
  /** What there is to follow on it, in a few words, and the film that it was made for. */
  let holds = $state.raw({ page: "", course: "", film: "" });
  const known = $derived(followed(url));
  /** The other pages of a course that one follows are not another course. */
  const part = $derived(!!roadmap.own?.some((r) => within(url, r)));
  void roadmap.load();
  const drawn = async () => (live ? await answer("page", { ask: "page" }) : "") || undefined;
  $effect(() => {
    const to = page;
    if (!active || loading || bad || mine || !roadmap.own || (live && trail.i < 0)) return;
    if (untrack(() => holds.page) === to) return;
    let t = 0;
    // Some pages are drawn by scripts, and players are put there by them. Those are not there yet when the page is.
    const look = (wait: number, last: boolean) => {
      t = window.setTimeout(async () => {
        const html = await drawn();
        const { spot } = await import("../course/spot");
        const [course, films] = await Promise.all([
          part ? "" : spot(url, html),
          html ? filmsIn(html, url) : ask(url).then((l) => l?.films ?? []),
        ]);
        if (to !== page) return;
        const had = holds.page === to ? holds : { course: "", film: "" };
        holds = { page: to, course: course || had.course, film: filmOf(films) || had.film };
        if (!last && !(part ? holds.film : holds.course)) look(3000, true);
      }, wait);
    };
    look(500, !live);
    return () => clearTimeout(t);
  });
  const track = async () => follow(url, await drawn());
  /** The film itself: with its transcript, its chapters and questions. On a route it is the same step. */
  async function watch() {
    const s = await identify(holds.film);
    if (!s) return;
    const { step } = source;
    desk.add({ ...s, ...(step ? { step, title: source.title } : {}) }, { after: id });
  }
  /** For what is new it has to come anew: it may have been open since last week. */
  async function renew(r: Route) {
    const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));
    reload();
    for (let i = 0; loading && i < 60; i++) await pause(200);
    await pause(800); // for what scripts put into it
    await again(r, await drawn());
  }
  $effect(() => {
    if (!active) return;
    // In a browser a page stands here, but nobody else can read it.
    if (!live && !bad && !helper.app)
      return sight({
        id: "reading",
        kind: "page",
        order: 10,
        title: () => null,
        get: () => null,
        none: () => "What a website says can be read along only in the ocsr app.",
      });
    if (!live) return;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      title: () => source.title,
      get: async () => `${source.title}\n${url}\n\n${await words()}`,
      offers: () => ["Explain this"],
      scopes,
    });
  });
  function here(m: Extract<SiteSays, { say: "here" }>) {
    const back = helper.app ? "" : walled(m.url);
    if (back) {
      url = back;
      return void (failed = { url: back, error: "SIGN_IN" });
    }
    const fresh = trail.i < 0;
    const asked = trail.want;
    const was = trail.steps[asked]?.key;
    trail = arrive(trail, m, ++seq);
    trails.set(id, trail);
    if (m.url.replace(/#.*/, "") !== url.replace(/#.*/, "")) parts = [];
    url = m.url;
    type = m.type;
    failed = null;
    silent = false;
    gone = (m.status === 404 || m.status === 410) && !mine && !m.url.startsWith("https://web.archive.org/");
    // A page may move by itself while the reader writes where to go next.
    if (document.activeElement !== field) draft = null;
    const place = (fresh ? source.at : asked >= 0 && was !== m.key ? trail.steps[trail.i].at : undefined) as
      Place | undefined;
    if (place?.y) site.ask(id, { ask: "scroll", at: $state.snapshot(place) as Place });
    if (!fresh) patch({ url: m.url, by: siteName(m.url), at: {} });
    else if (m.url !== source.url) patch({ url: m.url });
    if (finding && q) seek();
  }
  const mark = (p: Place) => desk.sources.some((s) => s.id === id) && desk.mark(id, { box: undefined, ...p });
  /** The page's own title takes the place of the one made from its address, and names a workspace that was started from it. */
  function call(said: string, head?: string) {
    if (failed) return;
    const title = nameOf(said, url);
    const path = (href?: string) => (href ? split(href).url.replace(/#.*/, "") : "");
    const here = path(url);
    // The same name for another page, in this tab or beside it, tells nobody which one this is.
    const taken =
      (titles.get(title) ?? here) !== here ||
      desk.sources.some((s) => s.id !== id && s.kind === "site" && s.title === title && path(s.url) !== here);
    if (!titles.has(title)) titles.set(title, here);
    patch({ title: taken && head ? head : title }, gate(url) ? undefined : named);
  }
  const titles = new Map<string, string>();
  const ask = async (at: string) =>
    portOf(at) ? null : api.get<Look>("/web/look?url=" + encodeURIComponent(at)).catch(() => null);
  /** The desk reads a PDF better than a frame does. When nothing else was open here, it takes this tab's place. */
  function pdf(at: string, l: Look | null, instead: boolean) {
    if (l?.type !== "application/pdf" || !sourceViews.has("pdf")) return false;
    desk.add({ kind: "pdf", title: titleOf(at), url: at }, { after: id });
    if (instead) desk.set({ sources: desk.sources.filter((s) => s.id !== id) });
    return true;
  }
  async function fell(at: string, error: string) {
    if (/BLOCKED|ABORTED/.test(error) && pdf(at, await ask(at), trail.i < 0)) {
      if (trail.i >= 0) site.go(id, url, true);
      return;
    }
    url = at;
    failed = { url: at, error };
  }
  /** A click ended with a file: a PDF opens, anything else may be wanted beside the code. */
  async function wentAway(at: string) {
    const l = await ask(at);
    if (!l?.type || /html/.test(l.type)) return;
    const first = trail.i < 0;
    if (pdf(at, l, first)) return;
    toast(`${l.title} went to your laptop`, {
      ms: 12_000,
      action: { label: "Put it into the workspace", run: () => void take(at, { type: l.type, name: "" }) },
    });
    if (first) desk.set({ sources: desk.sources.filter((s) => s.id !== id) });
  }
  async function keepFile(at: string, name = "") {
    const s = await identify(at);
    if (s && s.kind !== "site" && s.kind !== "files") desk.add(s, { after: id });
    else await take(at, { name });
  }
  /** Nobody has asked for this one, so it waits for a word. A page that comes with many gets one message, for the last of them. */
  function offered(at: string, name = "") {
    dismiss(offering);
    // The site chooses the name, and one without end would cover the desk.
    const short = name.length > 90 ? `${name.slice(0, 70)}…${name.slice(-16)}` : name;
    offering = toast(`${siteName(url)} offers ${short || "a file"}`, {
      ms: 20_000,
      action: { label: "Put it into the workspace", run: () => void keepFile(at, name).catch(fail) },
    });
  }
  let offering = 0;
  let kin = id; // the last tab opened from here, so that several opened in a row keep their order
  async function beside(href: string, quiet = false) {
    const s = await identify(href);
    if (!s) return;
    if (!desk.sources.some((x) => x.id === kin)) kin = id;
    kin = desk.add(s, { after: kin, quiet })?.id ?? id;
  }
  async function keep(text: string, hints: Parameters<typeof toFile>[1]) {
    const f = toFile(text, hints, new Set(ide.files().map((x) => x.path)));
    if (hints.shell) return void (await terminals.put(f.text));
    await ide.write({ [f.name]: f.text });
    toEditor();
  }

  /* ── And is spoken to ── */
  function walk(d: 1 | -1) {
    const to = trail.i + d;
    const step = trail.steps[to];
    if (!step) return;
    trail = { ...trail, want: to };
    trails.set(id, trail);
    if (
      !failed &&
      walkable(
        trail,
        to,
        [...trails].filter(([k]) => k !== id).map(([, t]) => t),
      )
    )
      site.ask(id, { ask: "traverse", key: step.key });
    else site.go(id, step.url, true);
  }
  const visit = (href: string) => {
    failed = null;
    silent = gone = false;
    loading = true;
    if (helper.ready) site.go(id, href);
    else {
      url = href;
      patch({ url: href, title: titleOf(href), by: siteName(href), at: {}, icon: undefined });
      void peek();
    }
  };
  const reload = () => {
    loading = true;
    if (failed) {
      const to = failed.url;
      failed = null;
      site.go(id, to, true);
    } else if (helper.ready) site.ask(id, { ask: "reload" });
    else nudge++;
  };
  const sizes = [0.5, 0.6, 0.67, 0.75, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3];
  const scale = (by: 1 | 0 | -1) => {
    // From a size in between, not to the one right beside it: a key press is to be seen.
    const next = by > 0 ? sizes.find((z) => z > zoom * 1.05) : sizes.findLast((z) => z < zoom * 0.95);
    setHost(host, { zoom: !by || next === fit ? undefined : (next ?? zoom) });
  };
  async function submit(e: Event) {
    e.preventDefault();
    const text = draft;
    const to = typed(text ?? "");
    if (!to) return void (draft = null);
    const s = await identify(to);
    // Whoever writes the next one already keeps it, and the keyboard.
    const on = draft !== text;
    if (!on) {
      draft = null;
      field?.blur();
    }
    if (s && s.kind !== "site") desk.add(s, { after: id });
    else visit(to);
    if (!on) site.focus(id);
  }
  const seek = (step?: 1 | -1) => site.ask(id, { ask: "find", text: q, step });
  function find() {
    finding = true;
    requestAnimationFrame(() => {
      box?.focus();
      box?.select();
    });
    if (q) seek();
  }
  function done() {
    finding = false;
    found = { n: 0, i: 0 };
    site.ask(id, { ask: "find", text: "" });
    site.focus(id);
  }
  const tab = () => void window.open(enter(url, location.origin), "_blank", "noopener");
  const copy = () => navigator.clipboard.writeText(url).then(() => toast("Copied the address"), fail);
  /** For sites that insist on a window of their own: one that covers the reading side and leaves the code in view. */
  const aside = () =>
    void window.open(
      enter(url, location.origin),
      "ocsr-beside",
      `popup,width=${Math.round(hole!.clientWidth)},height=${Math.round(innerHeight)},left=${screenX + Math.round(hole!.getBoundingClientRect().left)},top=${screenY}`,
    );

  $effect(() => {
    if (!helper.ready || !hole) return;
    const el = hole;
    return untrack(() => {
      const shut = site.open(id, first, el, hear);
      return () => {
        shut();
        trails.delete(id);
      };
    });
  });
  $effect(() => {
    site.show(id, visible && live && desk.ws?.view !== "code");
  });
  $effect(() => {
    if (helper.ready) site.ask(id, { ask: "mute", on: !visible });
  });
  $effect(() => {
    if (active && live && desk.takes(id)) site.focus(id);
  });
  // Something that points at a passage (a note, a citation) sends it here.
  $effect(() => {
    const text = source.at?.passage as string | undefined;
    if (text && trail.i >= 0) {
      site.ask(id, { ask: "passage", text });
      untrack(() => desk.mark(id, { passage: undefined }));
    }
  });
  // The reader's own program was started again: its page follows.
  $effect(() => on("port", (e) => void (portOf(url)?.port === e.port && reload())));
  // The browser says it is online a little before anything gets through, so once is not enough.
  $effect(() => {
    if (!bad?.waits) return;
    const t = setInterval(() => navigator.onLine && reload(), 1500);
    return () => clearInterval(t);
  });

  // A browser gives a server minutes to answer. A reader wants to know sooner what else there is.
  $effect(() => {
    if (!loading || !helper.ready || trail.i >= 0) return;
    const t = setTimeout(() => (silent = true), 12_000);
    return () => clearTimeout(t);
  });
  $effect(() => {
    if (failed?.error !== "SIGN_IN") return;
    addEventListener("focus", reload);
    return () => removeEventListener("focus", reload);
  });

  /* ── In an ordinary window ── */
  async function peek() {
    const to = url;
    seen = null;
    loading = true;
    const l = await ask(to);
    if (to !== url || pdf(to, l, true)) return;
    loading = false;
    seen = l || { frame: "yes", title: "", icon: "", type: "" };
    if (l?.title) call(l.title);
    if (l?.icon) patch({ icon: l.icon });
  }
  onMount(() => {
    if (!helper.here) void peek();
  });

  $effect(() => {
    if (!active) return;
    const page = () => live && !writing.on;
    return command(
      {
        id: "site.back",
        title: "Back in this page",
        group: "Page",
        keys: "Alt+ArrowLeft",
        icon: ArrowLeft,
        when: () => page() && trail.i > 0,
        run: () => walk(-1),
      },
      {
        id: "site.forward",
        title: "Forward in this page",
        group: "Page",
        keys: "Alt+ArrowRight",
        icon: ArrowRight,
        when: () => page() && trail.i < trail.steps.length - 1,
        run: () => walk(1),
      },
      {
        id: "site.reload",
        title: "Load this page again",
        group: "Page",
        keys: "Mod+R",
        icon: RotateCw,
        when: () => !writing.on,
        run: reload,
      },
      {
        id: "site.address",
        title: "Edit this page's address",
        group: "Page",
        keys: "Alt+D",
        when: () => !writing.on,
        run: () => field?.focus(),
      },
      {
        id: "site.find",
        title: "Find on this page",
        group: "Page",
        keys: "Mod+F",
        icon: Search,
        when: page,
        run: find,
      },
      {
        id: "site.dark",
        title: "Turn the dark look of this site on or off",
        group: "Page",
        icon: Moon,
        when: () => live && look.dark,
        run: () => setHost(host, { dark: !dark }),
      },
      {
        id: "site.larger",
        title: "Larger page",
        group: "Page",
        keys: "Mod+= Mod+Shift+=",
        icon: ZoomIn,
        when: page,
        run: () => scale(1),
      },
      {
        id: "site.smaller",
        title: "Smaller page",
        group: "Page",
        keys: "Mod+-",
        icon: ZoomOut,
        when: page,
        run: () => scale(-1),
      },
      { id: "site.size", title: "Page at its own size", group: "Page", keys: "Mod+0", when: page, run: () => scale(0) },
      {
        id: "site.note",
        title: "Add the selected text to notes",
        group: "Page",
        icon: StickyNote,
        when: () => live,
        run: () => site.ask(id, { ask: "take", what: "note" }),
      },
      {
        id: "site.code",
        title: "Open the selected code in the editor",
        group: "Page",
        icon: FileCode,
        when: () => live,
        run: () => site.ask(id, { ask: "take", what: "code" }),
      },
      { id: "site.tab", title: "Open this page in your browser", group: "Page", icon: ExternalLink, run: tab },
      {
        id: "course.follow",
        title: "Follow this course",
        also: "route track progress lectures schedule",
        group: "Route",
        icon: Milestone,
        when: () => !mine && !bad && !known,
        run: track,
      },
      {
        id: "source.focus",
        title: "Go between the page and the code",
        group: "View",
        keys: "F6",
        when: () => live,
        run: () => (pressedIn() ? toEditor() : site.focus(id)),
      },
    );
  });
  const items = (): Item[] => [
    ...(live
      ? ([
          { label: "Find on this page", icon: Search, keys: "Mod+F", run: find },
          {
            label: "Larger",
            icon: ZoomIn,
            keys: "Mod+=",
            note: zoom === 1 ? undefined : Math.round(zoom * 100) + "%",
            run: () => scale(1),
          },
          { label: "Smaller", icon: ZoomOut, keys: "Mod+-", run: () => scale(-1) },
          ...(look.dark
            ? [
                {
                  label: "Dark look",
                  icon: dark ? undefined : Moon,
                  checked: dark,
                  note: "this site",
                  run: () => run("site.dark"),
                },
              ]
            : []),
          ...(helper.state?.quiet && !mine
            ? [
                {
                  label: "Advertising",
                  checked: !!hostPrefs(host).ads,
                  note: "this site",
                  run: () => {
                    setHost(host, { ads: hostPrefs(host).ads ? undefined : true });
                    setTimeout(reload, 100);
                  },
                },
              ]
            : []),
          "line",
        ] as Item[])
      : []),
    ...(mine || bad
      ? []
      : ([
          ...(known ? [] : [{ label: "Follow as a course", icon: Milestone, run: track }]),
          { label: "Add to a route", icon: ListPlus, run: () => run("course.add") },
          "line",
        ] as Item[])),
    { label: "Copy address", icon: Copy, run: copy },
    ...(mine ? [] : [{ label: "Archived copy", icon: Archive, run: () => visit(archived(url)) }]),
    { label: "Open in your browser", icon: ExternalLink, run: tab },
  ];
</script>

<div class="site">
  <div class="tools">
    {#if finding}
      <form
        class="box find"
        onsubmit={(e) => {
          e.preventDefault();
          seek(1);
        }}
      >
        <Search size={14} strokeWidth={1.75} /><input
          bind:this={box}
          bind:value={q}
          oninput={() => seek()}
          placeholder="Find on this page"
          aria-label="Find on this page"
          spellcheck="false"
          onkeydown={(e) => {
            if (e.key === "Escape") {
              e.stopPropagation();
              done();
            } else if (e.key === "Enter" && e.shiftKey) {
              e.preventDefault();
              seek(-1);
            }
          }}
        />{#if q}<span class="num">
            {found.n ? `${found.i} of ${found.n}${found.n >= 5000 ? "+" : ""}` : "None"}
          </span>{/if}
      </form>
      <Button
        look="quiet"
        size="s"
        icon={ArrowUp}
        label="Previous"
        keys="Shift+Enter"
        disabled={!found.n}
        onclick={() => seek(-1)}
      /><Button
        look="quiet"
        size="s"
        icon={ArrowDown}
        label="Next"
        keys="Enter"
        disabled={!found.n}
        onclick={() => seek(1)}
      /><Button look="quiet" size="s" icon={X} label="Done" keys="Esc" onclick={done} />
    {:else}
      {#if helper.here}<Button
          look="quiet"
          size="s"
          icon={ArrowLeft}
          label="Back"
          keys="Alt+ArrowLeft"
          disabled={trail.i < 1}
          onclick={() => walk(-1)}
        /><Button
          look="quiet"
          size="s"
          icon={ArrowRight}
          label="Forward"
          keys="Alt+ArrowRight"
          disabled={trail.i >= trail.steps.length - 1}
          onclick={() => walk(1)}
        />{/if}
      <Button look="quiet" size="s" icon={RotateCw} label="Load again" keys="Mod+R" onclick={reload} />
      <form class="box" onsubmit={submit}>
        <input
          bind:this={field}
          value={draft ?? url}
          oninput={(e) => {
            over = url;
            draft = e.currentTarget.value;
          }}
          onfocus={(e) => {
            // The reader was in the page meanwhile, and it is another one by now.
            if (draft !== null && over !== url) {
              draft = null;
              e.currentTarget.value = url;
            }
            if (draft === null) e.currentTarget.select();
          }}
          onblur={(e) => {
            // When another window comes in front, the field is still the one that is written in, and what was begun stays.
            if (document.activeElement !== e.currentTarget && !e.relatedTarget) draft = null;
            e.currentTarget.scrollLeft = 0;
          }}
          onkeydown={(e) => {
            if (e.key === "Escape") {
              e.stopPropagation();
              draft = null;
              site.focus(id);
            }
          }}
          aria-label="Address"
          spellcheck="false"
          autocomplete="off"
        /><span class="at cut" aria-hidden="true">
          {#if at.plain}<i>{at.plain}</i>{/if}<b>{at.host}</b>{at.rest}
        </span>
      </form>
      {#if offer}<Button
          look="quiet"
          size="s"
          icon={FolderDown}
          label="Put {offer.name || 'this file'} into the workspace"
          onclick={() => void take(url, { type })}
        >
          <span class="get">Get the {offer.what === "folder" || offer.what === "file" ? offer.what : "code"}</span>
        </Button>{/if}
      {#if offer?.kind === "repo"}<Button
          look="quiet"
          size="s"
          icon={Footprints}
          label="Get the code, and be led through it"
          onclick={() => void around(url).catch(fail)}
        >
          <span class="get">Show me around</span>
        </Button>{/if}
      {#if holds.film && holds.page === page}<Button
          look="quiet"
          size="s"
          icon={CirclePlay}
          about="In the desk's own player: with what is said, line by line, its chapters, notes and questions"
          onclick={() => void watch().catch(fail)}
        >
          <span class="get">Watch the film</span>
        </Button>{/if}
      {#if known && known !== trip.route}<Button
          look="quiet"
          size="s"
          icon={Milestone}
          about="You follow this course"
          onclick={() => void openRoute(known)}
        >
          Your route
        </Button>{:else if known && live && trail.i >= 0}<Button
          look="quiet"
          size="s"
          icon={Milestone}
          about="Adds to your route what is new on this page"
          disabled={loading}
          onclick={() => void renew(known!)}
        >
          Look again
        </Button>{:else if holds.course && holds.page === page && !known && !part}<Button
          look="quiet"
          size="s"
          icon={Milestone}
          about={holds.course}
          onclick={() => void track()}
        >
          Follow
        </Button>{/if}
      {#if chosen && live}<Button
          look="quiet"
          size="s"
          label="Back to its own size"
          aria-label="{Math.round(chosen * 100)}%, back to its own size"
          keys="Mod+0"
          onclick={() => scale(0)}
        >
          <span class="num">{Math.round(chosen * 100)}%</span>
        </Button>{/if}
      <Menu {items} align="end" width={228}>
        {#snippet button({ toggle })}<Button
            look="quiet"
            size="s"
            icon={Ellipsis}
            label="More"
            onclick={toggle}
          />{/snippet}
      </Menu>
    {/if}
    {#if loading}<i class="line" aria-hidden="true"></i>{/if}
  </div>
  {#if gone && live}<p class="gone">
      <span>The site no longer has this page.</span>
      <Button look="quiet" size="s" icon={Archive} onclick={() => visit(archived(url))}>Open the archived copy</Button>
      <Button look="quiet" size="s" icon={X} label="Close" onclick={() => (gone = false)} />
    </p>{/if}
  <div bind:this={hole} class={["hole", { clear: live }]}>
    {#if bad}<Notice icon={source.icon} name={siteName(url)} title={bad.title} text={bad.text}>
        {#if bad.retry}<Button onclick={reload}>Try again</Button>{/if}
        {#if bad.plain && url.startsWith("https:")}<Button onclick={() => visit(unlocked(url))}>
            Open without encryption
          </Button>{/if}
        {#if bad.old}<Button look="quiet" icon={Archive} onclick={() => visit(archived(url))}>
            Archived copy
          </Button>{/if}
        <Button look={bad.retry || bad.plain ? "quiet" : "line"} icon={ExternalLink} onclick={tab}>
          {bad.old ? "Your browser" : "Open in your browser"}
        </Button>
      </Notice>
    {:else if helper.old}<Notice
        title="The helper is older than the desk"
        text="Close this window and open ocsr again: it brings the new one. Until then, websites open in your browser."
      >
        <Button icon={ExternalLink} onclick={tab}>Open in your browser</Button>
      </Notice>
    {:else if seen?.frame === "yes"}{#key [url, nudge]}<iframe
          src={enter(url, location.origin)}
          title={source.title}
          allow="fullscreen; clipboard-write; autoplay; focus-without-user-activation 'none'"
        ></iframe>{/key}
    {:else if seen}<Notice
        icon={seen.icon}
        name={siteName(url)}
        title={seen.title || titleOf(url)}
        text="This site does not open inside other pages. It can stand beside this window instead."
        note="In the ocsr app every site opens right here, with your own sign-ins. Settings, This desk says how to get it."
      >
        <Button look="solid" icon={PanelRight} onclick={aside}>Open beside this window</Button><Button onclick={tab}>
          Open in a tab
        </Button>
      </Notice>{/if}
  </div>
</div>

<style>
  .site {
    display: flex;
    flex-direction: column;
    height: 100%;
  }
  .gone {
    display: flex;
    align-items: center;
    gap: 6px;
    flex: none;
    padding: 4px 5px 4px 14px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    font: var(--t-control);
    color: var(--ink-3);
  }
  .gone span {
    flex: 1;
  }
  .hole {
    position: relative;
    flex: 1;
    min-height: 0;
  }
  iframe {
    width: 100%;
    height: 100%;
    border: 0;
    /* Seen until the site answers. From then on the browser puts white under a page that has no color of its own. */
    background: var(--surface);
  }
  /* The page lies behind the app here while something floats over it, so nothing may be painted in front of it. */
  :global(.pane:has(> .views > .on > .site > .clear)) {
    background: transparent;
  }
  .tools {
    position: relative;
    display: flex;
    align-items: center;
    gap: 2px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  .box {
    position: relative;
    display: flex;
    align-items: center;
    flex: 1;
    min-width: 0;
    height: 26px;
    margin: 0 4px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    transition: background var(--fast);
  }
  .box:hover {
    background: var(--hover);
  }
  .box:focus-within {
    background: var(--bg);
    box-shadow: 0 0 0 1px var(--line-3);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    padding: 0 9px;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 12.5px/1 var(--sans);
  }
  .at {
    position: absolute;
    inset: 0 9px;
    font: 400 12.5px/26px var(--sans);
    color: var(--ink-4);
    pointer-events: none;
  }
  .at b {
    font-weight: 450;
    color: var(--ink-2);
  }
  .at i {
    font-style: normal;
  }
  .box:not(.find, :focus-within) input {
    color: transparent;
  }
  .box:focus-within .at {
    display: none;
  }
  .find {
    padding: 0 9px;
    gap: 8px;
    background: var(--bg);
    box-shadow: 0 0 0 1px var(--line-2);
  }
  .find input {
    padding: 0;
  }
  .find .num {
    flex: none;
  }
  /* Shown only when a page takes its time. */
  .line {
    position: absolute;
    left: 0;
    bottom: -1px;
    width: 30%;
    height: 1.5px;
    background: var(--path);
    opacity: 0;
    animation:
      show 0s 0.3s forwards,
      run 1.1s 0.3s var(--ease) infinite alternate;
  }
  @keyframes show {
    to {
      opacity: 1;
    }
  }
  @keyframes run {
    to {
      left: 70%;
    }
  }
</style>
