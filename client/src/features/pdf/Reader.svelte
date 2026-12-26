<script lang="ts">
  // A book on the reading side: brings the file here if it is on the web, opens it where you left it, and holds the tools around the pages.
  import { sight, type Scope } from "../../core/sights.svelte";
  import {
    ArrowLeft,
    ArrowRight,
    ChevronDown,
    ChevronUp,
    ListTree,
    Lock,
    Minus,
    PanelLeft,
    Plus,
    Search,
    SlidersHorizontal,
    X,
  } from "@lucide/svelte";
  import { tick, untrack } from "svelte";
  import { lastOf, type Book, type Heading, type Highlight, type Place } from "../../../../shared/pdf";
  import type { Source } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { command, run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { emit, on } from "../../core/events.svelte";
  import { look, prefs, setPref } from "../../core/prefs.svelte";
  import { signed } from "../../core/signed";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { pretty, tip } from "../../ui/tip";
  import Drawer, { type Shelf } from "./Drawer.svelte";
  import Card from "./Card.svelte";
  import Page from "./Page.svelte";
  import Pick from "./Pick.svelte";
  import Pinned from "./Pinned.svelte";
  import { Reading } from "./reading.svelte";
  import { endingOf, type Spot } from "./text";
  let { source, active }: { source: Source; active: boolean } = $props();
  let r = $state.raw<Reading | null>(null);
  let getting = $state.raw<{ got: number; total: number } | null>(null);
  let refused = $state("");
  let password = $state("");
  let wrong = $state("");
  let unlocking = $state(false);
  let root: HTMLElement;
  let el = $state<HTMLElement>();
  let findBox = $state<HTMLInputElement>();
  let pageBox = $state<HTMLInputElement>();
  let pick = $state<Pick>();
  let more = $state<Menu>();
  let inside = $state(true);
  let width = $state(0);
  let drawer = $state(false);
  let shelf = $state<Shelf>("contents");
  let dragging = $state(false);
  let code = $state(false);
  const narrow = $derived(width < 860);
  const info = $derived(r?.info);
  const title = $derived(info ? info.outline[r!.heading] : undefined);
  const over = $derived.by(() => {
    const o = info?.outline;
    if (!o || !title) return;
    for (let i = r!.heading - 1; i >= 0; i--) if (o[i].depth < title.depth) return o[i];
  });

  /* ── From an address, or a book, to its pages ────────────────────────────── */

  $effect(() => {
    const { ref, url } = source;
    untrack(() => {
      if (ref) begin(ref);
      else if (url) void fetchIt(url);
    });
  });
  $effect(() => () => {
    keepPlace(false, true);
    r?.close();
  });
  async function fetchIt(url: string) {
    refused = "";
    getting = { got: 0, total: 0 };
    const stop = on("library-get", (e) => {
      if (e.url === url) getting = { got: e.got, total: e.total };
    });
    try {
      const b = await api.post<Book>("/library/fetch", { url }).catch(async (e) => {
        // Refused, or a page instead of it: the reader may have signed in there.
        const got = [403, 415].includes(e.status) && (await signed.fetch?.(url));
        if (!got || !(await got.data.slice(0, 1024).text()).includes("%PDF-")) throw e;
        const name = (got.name || lastOf(new URL(url))).replace(/(\.pdf)?$/i, ".pdf");
        return await api.post<Book>(`/library?${new URLSearchParams({ name, url })}`, got.data);
      });
      desk.patch(source.id, { ref: b.id, title: b.title, by: b.by, url: b.url || url }, source.title);
    } catch (e: any) {
      refused = e.message;
    } finally {
      stop();
      getting = null;
    }
  }
  function begin(id: string) {
    if (r?.id === id) return;
    r?.close();
    const next = new Reading(id);
    const { spot, ...ask } = source.at || {};
    r = next;
    wrong = "";
    void next
      .open(
        Object.keys(ask).length
          ? ask.page
            ? { page: ask.page, y: ask.y }
            : undefined
          : spot
            ? { page: spot[0], y: spot[1] }
            : undefined,
      )
      .then(() => {
        if (next.info && r === next) {
          if (next.info.title !== source.title && !next.info.bad)
            desk.patch(source.id, { title: next.info.title, by: next.info.by });
        }
      });
  }
  // Anything beside `spot` in the source's place is a request from elsewhere: a lesson that cites 9.8, a note that kept a passage.
  $effect(() => {
    const { spot, ...ask } = source.at || {};
    if (r?.info && Object.keys(ask).length) untrack(() => void visit(ask));
  });
  let visits = 0;
  async function visit(ask: Record<string, any>) {
    const book = r!;
    const first = !visits++ && !source.at?.spot;
    desk.patch(source.id, { at: { spot: spotNow() } });
    let to: Place & { at?: number; end?: number } = { page: ask.page, y: ask.y };
    if (ask.section || ask.find || ask.printed)
      try {
        const q = new URLSearchParams(
          Object.entries({ section: ask.section, find: ask.find, page: ask.printed, near: ask.page })
            .filter((x) => x[1])
            .map(([k, v]) => [k, String(v)]),
        );
        to = await api.get(`/library/${book.id}/place?${q}`);
      } catch (e: any) {
        toast(e.message);
        if (!ask.page) return;
      }
    if (r !== book || !to.page) return;
    const t = { ...to, mark: to.y !== undefined };
    if (first) book.go(t);
    else book.jump(t);
  }
  const spotNow = () => {
    const p = r?.placeAt(0);
    return p && r!.h ? [p.page, +(p.y ?? 0).toFixed(4), r!.label(r!.here.page)] : source.at?.spot;
  };
  let kept = "";
  let timer = 0;
  /** With `gone` its tab has been closed or turned to something else. While that happens this still sees the tabs of before, and
   *  writing to them would bring them all back. */
  function keepPlace(leaving = false, gone = false) {
    const at = spotNow();
    if (!r?.info || !r.h || !at || kept === at.join()) return;
    kept = at.join();
    if (!gone && desk.sources.some((s) => s.id === source.id)) desk.patch(source.id, { at: { spot: at } });
    void api
      .patch("/library/" + r.id, { at: { page: at[0], y: at[1], on: r.here.page } }, { keepalive: leaving })
      .catch(() => (kept = ""));
  }
  $effect(() =>
    on("leaving", () => {
      keepPlace(true);
      r?.keep();
    }),
  );
  $effect(() => {
    if (!r?.info || !active) return;
    void r.top;
    void r.layout;
    clearTimeout(timer);
    timer = window.setTimeout(() => {
      keepPlace();
      if (r?.file) void r.ahead().then(() => r?.pointing.ahead());
    }, 700);
  });
  // What the words point to is little, and wanted from the first sentence on.
  $effect(() => {
    if (r?.file && active) untrack(() => void r!.pointing.load());
  });
  /** Whoever comes to the last page from the one before has read up to there. Who leaps there has not. */
  let before = 0;
  $effect(() => {
    const now = r?.info && active ? r.here.page : 0;
    if (now === before) return;
    if (now > 1 && now === info?.pages && before && before >= now - 2) emit("last-page", { id: source.id });
    before = now;
  });
  $effect(() =>
    on("pdf-marks", (e) => {
      if (r && e.id === r.id) r.marks = e.marks;
    }),
  );
  $effect(() =>
    on("library-read", (e) => {
      if (e.id === r?.id) void r!.refresh();
    }),
  );
  $effect(() =>
    on("reconnected", () => {
      if (r?.trouble || r?.error) r.retry();
    }),
  );

  /* ── The window onto the pages ───────────────────────────────────────────── */

  $effect(() => {
    if (!r || !el) return;
    const book = r;
    book.el = el;
    // On a screen at 150% the pane is a fraction of a pixel wide. clientWidth rounds that up, and a page of that width would
    // have a scrollbar under it.
    const see = new ResizeObserver(([{ contentRect: room }]) => {
      const was = book.w;
      book.resize(Math.floor(room.width), Math.floor(room.height));
      if (was === book.w && el!.scrollTop !== book.top) book.settle();
    });
    see.observe(el);
    return () => {
      see.disconnect();
      book.el = null;
    };
  });
  let set = false;
  $effect(() => {
    if (!r?.layout.rows.length || !el) {
      set = false;
      return;
    }
    untrack(() => {
      r!.settle();
      if (!set) {
        set = true;
        r!.arrived();
      }
    });
  });
  $effect(() => {
    if (active && el) untrack(() => desk.takes(source.id) && el!.focus({ preventScroll: true }));
  });
  function wheel(e: WheelEvent) {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const b = el!.getBoundingClientRect();
    r!.zoomBy(Math.exp(-Math.max(-120, Math.min(120, e.deltaMode ? e.deltaY * 33 : e.deltaY)) * 0.0022), {
      x: e.clientX - b.left,
      y: e.clientY - b.top,
    });
  }

  type Span = [Spot, Spot];
  let anchor: Span | null = null;
  let unit: "letter" | "word" | "paragraph" = "letter";
  let began = { x: 0, y: 0 };
  let last = { x: 0, y: 0 };
  let rolling = 0;
  const reach = (x: number, y: number): Span | null => {
    const s = r!.spot(x, y);
    if (!s) return null;
    const w = r!.ready.get(s.page)!;
    const [a, b] = unit === "word" ? w.word(s.at) : unit === "paragraph" ? w.paragraph(s.at) : [s.at, s.at];
    return [
      [s.page, a],
      [s.page, b],
    ];
  };
  const less = (a: Spot, b: Spot) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
  function down(e: MouseEvent) {
    if (!r?.info || (e.target as HTMLElement).closest("button")) return;
    const b = el!.getBoundingClientRect();
    if (e.clientX > b.left + el!.clientWidth || e.clientY > b.top + el!.clientHeight) return;
    if (!(e.target as HTMLElement).closest(".spot")) r.pointing.shut();
    if (e.button === 2) {
      const s = r.spot(e.clientX, e.clientY);
      const m = r.markAt(s);
      const g = r.range;
      if (g && s && !less([s.page, s.at], g[0]) && !less(g[1], [s.page, s.at])) return;
      r.sel = null;
      if (m) r.picked = m.id;
      return;
    }
    if (e.button) return;
    e.preventDefault();
    el!.focus({ preventScroll: true });
    getSelection()?.removeAllRanges();
    r.picked = "";
    unit = e.detail === 2 ? "word" : e.detail > 2 ? "paragraph" : "letter";
    const at = reach(e.clientX, e.clientY);
    if (e.shiftKey && r.sel && at) {
      anchor = [r.sel.a, r.sel.a];
      r.sel = { a: r.sel.a, b: at[1] };
    } else {
      anchor = at;
      r.sel = at && unit !== "letter" ? { a: at[0], b: at[1] } : null;
    }
    began = last = { x: e.clientX, y: e.clientY };
    dragging = !!anchor;
    if (anchor) roll();
  }
  function stretch() {
    if (!anchor || Math.hypot(last.x - began.x, last.y - began.y) < 3) return;
    const to = reach(last.x, last.y);
    if (to) r!.sel = less(to[0], anchor[0]) ? { a: anchor[1], b: to[0] } : { a: anchor[0], b: to[1] };
  }
  function moved(e: MouseEvent) {
    if (dragging) {
      last = { x: e.clientX, y: e.clientY };
      stretch();
    }
  }
  /** Past the edge, the pages roll on by themselves. */
  function roll() {
    cancelAnimationFrame(rolling);
    if (!dragging || !el) return;
    const b = el.getBoundingClientRect();
    const d = last.y < b.top + 12 ? last.y - b.top - 12 : last.y > b.bottom - 12 ? last.y - b.bottom + 12 : 0;
    if (d && Math.hypot(last.x - began.x, last.y - began.y) > 3) {
      r!.nudge(Math.sign(d) * Math.min(36, 2 + Math.abs(d) * 0.35));
      stretch();
    }
    rolling = requestAnimationFrame(roll);
  }
  function up(e: MouseEvent) {
    if (!dragging) return;
    dragging = false;
    if (!r!.range) {
      r!.sel = null;
      if (!(e.target as HTMLElement).closest?.("a")) {
        const m = r!.markAt(r!.spot(e.clientX, e.clientY));
        if (m) r!.picked = m.id;
      }
    }
  }
  let cursor = $state("default");
  function hover(e: MouseEvent) {
    if (dragging || !r) return;
    if (!(e.target as HTMLElement).closest(".spot")) r.pointing.pass(e.clientX, e.clientY);
    const s = r.spot(e.clientX, e.clientY);
    cursor = s?.on ? (r.marks.length && r.markAt(s) ? "pointer" : "text") : "default";
  }
  $effect(() => {
    const g = r?.range;
    code = false;
    if (g && !dragging)
      void r!.text(g).then(
        (t) => {
          if (r?.range === g) code = t.code;
        },
        () => {},
      );
  });
  const pickedMark = () => r!.marks.find((m) => m.id === r!.picked);
  const chosen = (): Span | null => {
    const m = pickedMark();
    return m ? [m.from, m.to] : r!.range;
  };

  function copyNow(e: ClipboardEvent) {
    const t = r?.textNow(chosen());
    if (!t?.text) return;
    e.preventDefault();
    e.clipboardData!.setData("text/plain", t.text);
  }
  const copy = async () => {
    try {
      const t = await r!.text(chosen());
      if (t.text) await navigator.clipboard.writeText(t.text);
    } catch (e) {
      fail(e);
    }
  };
  async function toNotes() {
    const g = chosen();
    if (!g) return;
    const { text } = await r!.text(g);
    const o = info!.outline;
    const h = o[r!.heading];
    const m: Highlight | undefined = pickedMark();
    emit("capture", {
      kind: "pdf",
      ref: r!.id,
      title: info!.title,
      page: g[0][0],
      label: r!.label(g[0][0]),
      section: h && (h.no ? h.no + " " : "") + h.title,
      text,
      note: m?.note,
    });
    r!.sel = null;
  }
  async function toAsk() {
    const g = chosen();
    if (!g) return emit("ask");
    const { text } = await r!.text(g);
    emit("ask", { part: { kind: "passage", title: "the selected words", text } });
    r!.sel = null;
  }
  async function toEditor() {
    const g = chosen();
    if (!g || !desk.ws) return;
    const { text } = await r!.text(g);
    const end = endingOf(text, { python: "py", cpp: "cpp", rust: "rs", go: "go", zig: "zig" }[prefs.lang] || "c");
    const have = new Set(ide.files().map((f) => f.path));
    const stem = `page-${r!.label(g[0][0]) || g[0][0]}`;
    let name = `${stem}.${end}`;
    for (let n = 2; have.has(name); n++) name = `${stem}-${n}.${end}`;
    try {
      await ide.write({ [name]: text + "\n" });
      r!.sel = null;
    } catch (e) {
      fail(e);
    }
  }

  /* ── Tools ───────────────────────────────────────────────────────────────── */

  function open(what: Shelf) {
    if (drawer && shelf === what) drawer = false;
    else {
      shelf = what;
      drawer = true;
    }
    if (!narrow) setPref("pdfDrawer", drawer);
  }
  let wide = $state<boolean>();
  $effect(() => {
    if (width && wide === undefined) {
      wide = !narrow;
      drawer = wide && !!prefs.pdfDrawer;
    }
  });
  function shutDrawer() {
    drawer = false;
    if (!narrow) setPref("pdfDrawer", false);
    if (shelf === "found") shelf = "contents";
    el?.focus({ preventScroll: true });
  }
  /** The words stay where they are on the screen while the bar above them comes or goes. */
  async function still(change: () => void) {
    const at = () => el?.getBoundingClientRect().top ?? 0;
    const was = at();
    change();
    await tick();
    r?.nudge(at() - was);
  }
  async function find() {
    const t = r!.textNow()?.text;
    await still(() => (r!.find.open = true));
    if (t && t.length < 80 && !t.includes("\n")) void r!.search(t);
    findBox?.focus();
    findBox?.select();
  }
  function shutFind() {
    void still(() => r!.shut());
    if (shelf === "found") {
      shelf = "contents";
      if (narrow || !prefs.pdfDrawer) drawer = false;
    }
    el?.focus({ preventScroll: true });
  }
  let typed = $state<string | null>(null);
  async function toPage(e: Event) {
    e.preventDefault();
    const t = (typed ?? "").trim();
    typed = null;
    el?.focus({ preventScroll: true });
    if (!t || t === r!.label(r!.here.page)) return;
    const l = info!.labels;
    const i = l ? l.findIndex((x) => x.toLowerCase() === t.toLowerCase()) : /^\d+$/.test(t) ? +t - 1 : -1;
    if (i >= 0 && i < info!.pages) return r!.jump({ page: i + 1 });
    if (l && /^\d+$/.test(t) && +t <= info!.pages && +t > 0) return r!.jump({ page: +t });
    try {
      r!.jump({ ...(await api.get(`/library/${r!.id}/place?section=${encodeURIComponent(t)}`)), mark: true });
    } catch {
      toast(`There is no page or section ${t} in this book.`);
    }
  }
  const zooms = [
    ["width", "Fit the width"],
    ["text", "Fit the text"],
    ["page", "Fit the page"],
  ] as const;
  const menu = (): Item[] => {
    const b = r!;
    const v = b.view;
    return [
      ...zooms
        .filter(([z]) => z !== "text" || info!.column)
        .map(([z, label]) => ({ label, checked: b.zoom === z, run: () => b.set({ zoom: z }) })),
      ...[1, 1.25, 1.5, 2].map((z) => ({
        label: `${z * 100}%`,
        checked: typeof b.zoom === "number" && Math.abs(b.zoom - z) < 0.005,
        run: () => b.set({ zoom: z }),
      })),
      "line",
      { label: "Two pages side by side", checked: !!v.two, disabled: !b.roomForTwo, run: () => b.set({ two: !v.two }) },
      { label: "Turn right", run: () => b.set({ turn: (b.turn + 90) % 360 }) },
      ...(look.dark
        ? [
            {
              label: "Dark pages",
              checked: b.dark,
              note: v.dark === undefined ? undefined : "this book",
              run: () => b.set({ dark: !b.dark }),
            },
          ]
        : []),
      "line",
      ...(narrow
        ? [
            { label: "Contents", icon: ListTree, run: () => open("contents") },
            { label: "Marks", run: () => open("marks") },
            ...(b.pointing.paper?.entries.length ? [{ label: "Cited", run: () => open("cited") }] : []),
          ]
        : []),
      { label: "Open the file itself", run: () => void window.open(`/api/library/${b.id}/file`, "_blank", "noopener") },
    ];
  };
  // What its first page says tells the editor which language goes with it.
  $effect(() => {
    if (!active || !r?.info || r.info.bad) return;
    let here = true;
    void r.words(1).then(
      (w) => here && (desk.said = `${info?.title}\n${w.text.slice(0, 6000)}`),
      () => {},
    );
    return () => {
      here = false;
      desk.said = "";
    };
  });
  /** Some pages as text, each under its printed number. From the heading they begin with, up to the one that ends them. */
  async function pages(book: Reading, from: number, to: number, first?: Heading, next?: Heading) {
    const out: string[] = [];
    const find = (text: string, h?: Heading) => (h ? text.toLowerCase().indexOf(h.title.toLowerCase()) : -1);
    for (let n = from; n <= Math.min(to, from + 79, book.sizes.length); n++) {
      let { text } = await book.words(n);
      const end = n === next?.page ? find(text, next) : -1;
      if (end > 0) text = text.slice(0, end);
      const start = n === first?.page ? find(text, first) : -1;
      if (start > 0) text = text.slice(start);
      out.push(`[page ${book.label(n)}]\n${text.trim()}`);
    }
    return out.join("\n\n");
  }
  /** What one can be asked about: the section at hand and those around it, the page, the last few pages. */
  function scopes(book: Reading): Scope[] {
    const o = info!.outline;
    const n = book.here.page;
    const all = book.sizes.length;
    const leaf = (a: number, b: number) =>
      a === b ? `page ${book.label(a)}` : `pages ${book.label(a)} to ${book.label(b)}`;
    const section = (i: number): Scope => {
      const h = o[i];
      const next = o.slice(i + 1).find((x) => x.depth <= h.depth);
      const last = Math.max(h.page, next ? (next.y > 0.12 ? next.page : next.page - 1) : all);
      return {
        id: `pdf/${book.id}/${h.no ?? ""}${h.title}`,
        title: `${h.no ? h.no + " " : ""}${h.title}`,
        note: leaf(h.page, last),
        text: () => pages(book, h.page, last, h, next),
        at: { page: h.page, y: h.y },
      };
    };
    const run = (id: string, title: string, a: number, b: number): Scope => ({
      id: `pdf/${book.id}/${id}`,
      title,
      note: leaf(a, b),
      text: () => pages(book, a, b),
      at: { page: a, y: 0 },
    });
    // The section at hand, and what it is a part of.
    const around: number[] = [];
    for (let i = book.heading, d = Infinity; i >= 0; i--)
      if (o[i].depth < d) {
        around.push(i);
        d = o[i].depth;
      }
    return [
      ...around.map(section),
      run(String(n), "This page", n, n),
      ...(n > 4 ? [run(`${n - 4}-${n}`, "The last five pages", n - 4, n)] : []),
      ...(all <= 40 ? [run("all", info!.title || source.title, 1, all)] : []),
      ...o.flatMap((h, i) => (h.depth === (o[0]?.depth ?? 0) && !around.includes(i) ? [section(i)] : [])),
    ];
  }
  $effect(() => {
    if (!active || !r?.info || r.info.bad) return;
    const book = r;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      scopes: () => scopes(book),
      title: () => `${info?.title || source.title}, page ${book.label(book.here.page)}`,
      get: async () => (await book.words(book.here.page)).text,
      offers: () => ["Explain this page"],
    });
  });
  const here = () => active && !!r?.info && !r.info.bad;
  const mine = () => here() && inside;
  $effect(() => {
    if (!active) return;
    return untrack(() =>
      command(
        {
          id: "pdf.back",
          title: "Back to where you were",
          group: "Book",
          keys: "Alt+ArrowLeft",
          when: here,
          run: () => r!.travel(-1),
        },
        {
          id: "pdf.forth",
          title: "Forward again",
          group: "Book",
          keys: "Alt+ArrowRight",
          when: here,
          run: () => r!.travel(1),
        },
        {
          id: "pdf.find",
          title: "Find in this book",
          group: "Book",
          keys: "Mod+F",
          icon: Search,
          here: true,
          when: mine,
          run: find,
        },
        {
          id: "pdf.page",
          title: "Go to a page or section",
          group: "Book",
          keys: "Mod+G",
          here: true,
          when: mine,
          run: () => {
            typed = r!.label(r!.here.page);
            pageBox?.focus();
            requestAnimationFrame(() => pageBox?.select());
          },
        },
        {
          id: "pdf.contents",
          title: "Contents of this book",
          group: "Book",
          keys: "Mod+Shift+O",
          here: true,
          when: mine,
          run: () => open("contents"),
        },
        { id: "pdf.marks", title: "Marks in this book", group: "Book", when: here, run: () => open("marks") },
        {
          id: "pdf.cited",
          title: "Papers that this one cites",
          group: "Book",
          when: () => here() && !!r!.pointing.paper?.entries.length,
          run: () => open("cited"),
        },
        { id: "pdf.pages", title: "Pages of this book", group: "Book", when: here, run: () => open("pages") },
        {
          id: "pdf.in",
          title: "Zoom in",
          group: "Book",
          keys: "Mod+= Mod+Shift+=",
          here: true,
          when: mine,
          run: () => r!.zoomStep(1),
        },
        {
          id: "pdf.out",
          title: "Zoom out",
          group: "Book",
          keys: "Mod+-",
          here: true,
          when: mine,
          run: () => r!.zoomStep(-1),
        },
        {
          id: "pdf.width",
          title: "Fit the width",
          group: "Book",
          keys: "Mod+0",
          here: true,
          when: mine,
          run: () => r!.set({ zoom: "width" }),
        },
        {
          id: "pdf.text",
          title: "Fit the text, without margins",
          group: "Book",
          when: () => here() && !!info?.column,
          run: () => r!.set({ zoom: "text" }),
        },
        {
          id: "pdf.two",
          title: "Two pages side by side",
          group: "Book",
          when: () => here() && r!.roomForTwo,
          run: () => r!.set({ two: !r!.view.two }),
        },
        {
          id: "pdf.dark",
          title: "Dark or printed pages in this book",
          group: "Book",
          when: () => here() && look.dark,
          run: () => r!.set({ dark: !r!.dark }),
        },
        {
          id: "pdf.mark",
          title: "Highlight the selection",
          group: "Book",
          keys: "H",
          when: () => mine() && !!r!.range,
          run: () => r!.mark("mark"),
        },
        {
          id: "pdf.question",
          title: "Mark the selection as a question",
          group: "Book",
          keys: "Q",
          when: () => mine() && !!r!.range,
          run: () => r!.mark("question"),
        },
        {
          id: "pdf.note",
          title: "Write a note on the selection",
          group: "Book",
          keys: "N",
          when: () => mine() && !!r!.range,
          run: () => pick?.write(),
        },
      ),
    );
  });
  /** A click on a tool leaves the keys with the pages. */
  const handBack = (e: MouseEvent) => {
    if ((e.target as HTMLElement).closest("input, dialog, [popover]")) return;
    e.preventDefault();
    el?.focus({ preventScroll: true });
  };
  /** Keys belong to the book when it was the last thing touched; the palette and menus do not count. */
  const touched = (e: Event) => {
    const t = e.target as HTMLElement;
    if (t instanceof Element && !t.closest("dialog, [popover]")) inside = root.contains(t);
  };
  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const go = (f: () => void) => {
      e.preventDefault();
      f();
    };
    const b = r!;
    const spot = (e.target as HTMLElement).closest<HTMLElement>(".spot");
    if (e.key === "Tab" && !e.shiftKey && e.target === el) {
      if (reachSpot()) e.preventDefault();
    } else if (spot && /^Arrow/.test(e.key)) go(() => reachSpot(spot, /Right|Down/.test(e.key) ? 1 : -1));
    else if (spot && e.key === "Enter")
      go(() => b.pointing.card?.querySelector<HTMLElement>("button")?.focus({ preventScroll: true }));
    else if (e.key === "Escape") {
      if (b.pointing.open)
        go(() => {
          const back = b.pointing.at;
          b.pointing.shut();
          if (!spot && back) el!.querySelector<HTMLElement>(`[data-spot="${back}"]`)?.focus({ preventScroll: true });
          else if (!spot) el!.focus({ preventScroll: true });
        });
      else if (spot) go(() => el!.focus({ preventScroll: true }));
      else if (b.range || b.picked)
        go(() => {
          b.sel = null;
          b.picked = "";
        });
      else if (b.find.open) go(shutFind);
      else if (drawer && narrow) go(shutDrawer);
    } else if (e.key === "F3" && b.find.hits.length) go(() => b.next(e.shiftKey ? -1 : 1));
    else if ((e.key === "ArrowRight" || e.key === "ArrowLeft") && b.layout.w <= b.w + 1)
      go(() => b.turnPage(e.key === "ArrowRight" ? 1 : -1));
    else if (e.key === "Home") go(() => b.jump({ page: 1 }));
    else if (e.key === "End") go(() => b.jump({ page: info!.pages }));
  }
  /** The keys go from one thing that the text points to, to the next: from the first in sight, or from the one they are at. */
  function reachSpot(from?: HTMLElement, d: 1 | -1 = 1) {
    const all = [...el!.querySelectorAll<HTMLElement>(".spot")]
      .map((x) => ({ x, key: x.dataset.spot!.split(":").map(Number), b: x.firstElementChild?.getBoundingClientRect() }))
      .filter((o) => o.b)
      .sort((a, b) => a.key[0] - b.key[0] || a.key[1] - b.key[1]);
    const [top, end] = [el!.getBoundingClientRect().top, el!.getBoundingClientRect().bottom];
    const i = from ? all.findIndex((o) => o.x === from) + d : all.findIndex((o) => o.b!.top > top && o.b!.bottom < end);
    const to = all[i];
    if (!to) return false;
    const { page, s } = { page: to.key[0], s: r!.pointing.spots(to.key[0]).find((s) => s.at === to.key[1])! };
    to.x.focus({ preventScroll: true });
    if (to.b!.top < top + 30) r!.nudge(to.b!.top - top - r!.h * 0.3);
    else if (to.b!.bottom > end - 30) r!.nudge(to.b!.bottom - end + r!.h * 0.3);
    r!.pointing.at = to.x.dataset.spot!;
    void r!.pointing.show(page, s, true);
    return true;
  }
  function finding(e: KeyboardEvent) {
    if (e.key === "Enter" || e.key === "F3") {
      e.preventDefault();
      r!.next(e.shiftKey ? -1 : 1);
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      shutFind();
    }
  }
  async function unlock(e: Event) {
    e.preventDefault();
    if (!password) return;
    unlocking = true;
    wrong = "";
    try {
      await r!.unlock(password);
      password = "";
    } catch (x: any) {
      wrong = x.message;
    } finally {
      unlocking = false;
    }
  }
  const mb = (n: number) => (n / 1e6).toFixed(n < 1e7 ? 1 : 0);
</script>

<svelte:window onmousemove={moved} onmouseup={up} onfocusin={touched} onpointerdowncapture={touched} />
<div bind:this={root} bind:clientWidth={width} class={["reader", { narrow }]} data-busy={!r?.info || undefined}>
  {#if refused}
    <div class="say">
      <h3>{refused}</h3>
      <p class="cut">{source.url}</p>
      <div class="acts">
        {#if /web page/.test(refused)}<Button look="path" onclick={() => desk.patch(source.id, { kind: "site" })}>
            Open as a website
          </Button>{:else}<Button look="line" onclick={() => fetchIt(source.url!)}>Try again</Button>{/if}<Button
          look="quiet"
          onclick={() => window.open(source.url, "_blank", "noopener")}
        >
          Open in your browser
        </Button>
      </div>
    </div>
  {:else if getting}
    <div class="say">
      <h3>
        {getting.total
          ? `${mb(getting.got)} of ${mb(getting.total)} MB`
          : getting.got
            ? `${mb(getting.got)} MB`
            : "Bringing the PDF to your library"}
      </h3>
      <div
        class="bar"
        role="progressbar"
        aria-valuenow={getting.total ? Math.round((getting.got / getting.total) * 100) : undefined}
      >
        <i
          class={[{ any: !getting.total }]}
          style:width={getting.total ? `${(getting.got / getting.total) * 100}%` : "30%"}
        ></i>
      </div>
      <p class="cut">{source.url}</p>
    </div>
  {:else if r?.locked}
    <form class="say" onsubmit={unlock}>
      <Lock size={18} strokeWidth={1.75} />
      <h3>This PDF is locked</h3>
      <div class="acts">
        <!-- svelte-ignore a11y_autofocus --><input
          type="password"
          autofocus
          bind:value={password}
          placeholder="Password"
          aria-label="Password"
        /><Button look="path" type="submit" busy={unlocking} disabled={!password}>Unlock</Button>
      </div>
      <p>{wrong || "The password is kept with your desk, so you enter it once."}</p>
    </form>
  {:else if r?.error}
    <div class="say">
      <h3>{r.error}</h3>
      <div class="acts">
        <Button look="line" onclick={() => r!.retry()}>Try again</Button>{#if source.url}<Button
            look="quiet"
            onclick={() => window.open(source.url, "_blank", "noopener")}
          >
            Open in your browser
          </Button>{/if}
      </div>
    </div>
  {:else if r}
    <div class="tools" role="toolbar" tabindex="-1" aria-label="Book" onmousedown={handBack}>
      <Button
        look="quiet"
        size="s"
        icon={PanelLeft}
        label="Contents"
        keys="Mod+Shift+O"
        pressed={drawer}
        onclick={() => (drawer ? shutDrawer() : open(shelf))}
      />
      {#if r.back || r.forth}<Button
          look="quiet"
          size="s"
          icon={ArrowLeft}
          label={r.back ? `Back to page ${r.label(r.back.on ?? r.back.page)}` : "Back"}
          keys="Alt+ArrowLeft"
          disabled={!r.back}
          onclick={() => r!.travel(-1)}
        />{#if !narrow || r.forth}<Button
            look="quiet"
            size="s"
            icon={ArrowRight}
            label={r.forth ? `Forward to page ${r.label(r.forth.on ?? r.forth.page)}` : "Forward"}
            keys="Alt+ArrowRight"
            disabled={!r.forth}
            onclick={() => r!.travel(1)}
          />{/if}{/if}
      <button
        class="where"
        onclick={() => open("contents")}
        {@attach tip(
          title
            ? [over && (over.no ? over.no + " " : "") + over.title, (title.no ? title.no + " " : "") + title.title]
                .filter(Boolean)
                .join("  ›  ")
            : "",
        )}
      >
        {#if over}<span class="over cut">{over.title}</span><span class="over">›</span>{/if}{#if title?.no}<b
            class="num"
          >
            {title.no}
          </b>{/if}<span class="cut">{title?.title || info?.title || source.title}</span>
      </button>
      {#if info}<form class="page" onsubmit={toPage}>
          <input
            bind:this={pageBox}
            value={typed ?? r.label(r.here.page)}
            style:width={Math.max(3, String(info.pages).length, (typed ?? "").length) + 1.6 + "ch"}
            oninput={(e) => (typed = e.currentTarget.value)}
            onfocus={(e) => e.currentTarget.select()}
            onblur={() => (typed = null)}
            onkeydown={(e) => {
              if (e.key === "Escape") {
                e.stopPropagation();
                el?.focus({ preventScroll: true });
              }
            }}
            aria-label="Page, or a section such as 6.4"
            {@attach tip("Page, or a section such as 6.4", "Mod+G")}
            spellcheck="false"
          /><span class="num">
            {info.labels && r.label(r.here.page) !== String(r.here.page)
              ? `(${r.here.page} of ${info.pages})`
              : `of ${info.pages}`}
          </span>
        </form>
        <span class="zoom">
          <Button
            look="quiet"
            size="s"
            icon={Minus}
            label="Zoom out"
            keys="Mod+-"
            onclick={() => r!.zoomStep(-1)}
          /><span class="num">{r.percent}%</span><Button
            look="quiet"
            size="s"
            icon={Plus}
            label="Zoom in"
            keys="Mod+="
            onclick={() => r!.zoomStep(1)}
          />
        </span>
        <Button
          look="quiet"
          size="s"
          icon={Search}
          label="Find in this book"
          keys="Mod+F"
          pressed={r.find.open}
          onclick={() => (r!.find.open ? shutFind() : find())}
        />
        <Menu bind:this={more} items={menu} align="end" width={230}>
          {#snippet button({ toggle })}<Button
              look="quiet"
              size="s"
              icon={SlidersHorizontal}
              label="How it is shown"
              onclick={toggle}
            />{/snippet}
        </Menu>{/if}
    </div>
    {#if r.find.open}{const f = $derived(r.find)}
      <div class="find">
        <Search size={13} strokeWidth={1.75} /><input
          bind:this={findBox}
          value={f.q}
          oninput={(e) => r!.search(e.currentTarget.value)}
          onkeydown={finding}
          placeholder="Find in this book"
          aria-label="Find in this book"
          spellcheck="false"
        />
        <button
          class="num"
          disabled={!f.hits.length}
          onclick={() => open("found")}
          {@attach tip(f.hits.length ? "List them all" : "")}
        >
          {f.busy && !f.hits.length
            ? "Looking…"
            : !f.q.trim()
              ? ""
              : f.hits.length
                ? `${f.i + 1} of ${f.hits.length}${f.more ? "+" : ""}`
                : f.blank
                  ? "These pages are pictures, without text"
                  : "Nothing found"}
        </button>
        <Button
          look="quiet"
          size="s"
          icon={ChevronUp}
          label="Previous"
          keys="Shift+Enter"
          disabled={!f.hits.length}
          onclick={() => r!.next(-1)}
        /><Button
          look="quiet"
          size="s"
          icon={ChevronDown}
          label="Next"
          keys="Enter"
          disabled={!f.hits.length}
          onclick={() => r!.next(1)}
        /><Button look="quiet" size="s" icon={X} label="Close" keys="Esc" onclick={shutFind} />
      </div>{/if}
    <div class="body">
      {#if drawer && info}{#if narrow}<button class="veil" aria-label="Close" onclick={shutDrawer}></button>{/if}
        <div class="drawer">
          <Drawer
            {r}
            bind:shelf
            onpick={() => {
              if (narrow) drawer = false;
              el?.focus({ preventScroll: true });
            }}
            onclose={shutDrawer}
          />
        </div>{/if}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
      <div
        bind:this={el}
        class={["scroll", { dark: r.dark }]}
        style:cursor
        tabindex="0"
        role="document"
        aria-label={info?.title || source.title}
        onscroll={() => el!.clientHeight && r!.scrolled()}
        onwheel={wheel}
        onmousedown={down}
        onmousemove={hover}
        onkeydown={key}
        oncopy={copyNow}
        oncontextmenu={(e) => {
          if (r!.range || r!.picked) e.preventDefault();
        }}
      >
        <div class="paper" style:width={r.layout.w + "px"} style:height={r.layout.h + "px"}>
          {#each r.near as box (box.n)}<Page {r} {box} />{/each}{#if (r.range && !dragging) || r.picked}<Pick
              bind:this={pick}
              {r}
              {code}
              oncopy={copy}
              onnotes={toNotes}
              onask={toAsk}
              oncode={toEditor}
            />{/if}{#if r.pointing.open && r.box(r.pointing.open.page)}{#key r.pointing.open.spot}<Card
                {r}
              />{/key}{/if}
        </div>
      </div>
      <div
        class="afloat"
        style:width={r.w + "px"}
        style:right={(r.w && el ? el.offsetWidth - el.clientWidth : 0) + "px"}
      >
        {#each r.file ? r.pointing.pins : [] as pin (pin.id)}<Pinned {r} {pin} />{/each}
        {#if r.leapt !== null && r.back}<div class="sheet back" role="presentation" onmousedown={handBack}>
            <Button
              look="quiet"
              size="s"
              icon={ArrowLeft}
              onclick={() => {
                r!.travel(-1);
                el?.focus({ preventScroll: true });
              }}
            >
              Back to page {r.label(r.back.on ?? r.back.page)}<kbd>{pretty("Alt+ArrowLeft")}</kbd>
            </Button>
          </div>{/if}
      </div>
    </div>
  {/if}
</div>

<style>
  .reader {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
  }
  .tools {
    display: flex;
    align-items: center;
    gap: 2px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px;
    border-bottom: 1px solid var(--line);
    min-width: 0;
  }
  .where {
    display: flex;
    align-items: baseline;
    gap: 7px;
    flex: 1;
    min-width: 0;
    height: 26px;
    padding: 0 7px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 450 12.5px/26px var(--sans);
  }
  .where:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .where .cut {
    flex: 0 1 auto;
  }
  .where .over {
    color: var(--ink-4);
  }
  .where .over.cut {
    flex: 0 4 auto;
  }
  .where b {
    font-weight: 500;
    color: var(--path);
  }
  .narrow .over {
    display: none;
  }
  .page {
    display: flex;
    align-items: center;
    gap: 6px;
    flex: none;
    padding: 0 4px;
  }
  .page input {
    height: 22px;
    padding: 0 2px;
    border: 1px solid var(--line-2);
    border-radius: 5px;
    background: var(--bg);
    color: var(--ink);
    font: 500 11.5px/1 var(--mono);
    text-align: center;
    outline: none;
  }
  .page input:hover {
    border-color: var(--line-3);
  }
  .page input:focus {
    border-color: var(--path-line);
  }
  .page .num {
    font-size: 11.5px;
    white-space: nowrap;
  }
  .zoom {
    display: flex;
    align-items: center;
  }
  .zoom .num {
    width: 36px;
    text-align: center;
    font-size: 11px;
  }
  .narrow .zoom {
    display: none;
  }
  .find {
    display: flex;
    align-items: center;
    gap: 4px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px 0 13px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
    color: var(--ink-4);
  }
  .find input {
    flex: 1;
    min-width: 60px;
    height: 100%;
    padding: 0 5px;
    border: 0;
    background: none;
    color: var(--ink);
    font: 400 13px var(--sans);
    outline: none;
  }
  .find .num {
    padding: 5px 7px;
    border-radius: var(--r-1);
    font-size: 11.5px;
    white-space: nowrap;
    opacity: 1;
  }
  .find .num:hover:enabled {
    background: var(--hover);
    color: var(--ink);
  }
  .body {
    position: relative;
    display: flex;
    flex: 1;
    min-height: 0;
  }
  .drawer {
    flex: none;
    width: clamp(272px, 23%, 340px);
    border-right: 1px solid var(--line);
  }
  .narrow .drawer {
    position: absolute;
    z-index: 6;
    inset: 0 auto 0 0;
    width: min(296px, calc(100% - 44px));
    box-shadow: var(--shadow);
  }
  .veil {
    position: absolute;
    z-index: 5;
    inset: 0;
    background: var(--veil);
    opacity: 0.5;
  }
  .scroll {
    position: relative;
    flex: 1;
    min-width: 0;
    overflow: auto scroll;
    overflow-anchor: none;
    outline: none;
    background: var(--raised);
    user-select: none;
  }
  .scroll.dark {
    background: var(--bg);
  }
  .paper {
    position: relative;
    overflow: clip;
  }
  /* What stays where it is while the pages go by. */
  .afloat {
    position: absolute;
    top: 0;
    bottom: 0;
    pointer-events: none;
  }
  .afloat > :global(*) {
    pointer-events: auto;
  }
  .back {
    position: absolute;
    z-index: 3;
    left: 50%;
    bottom: 14px;
    padding: 3px;
    border-radius: var(--r-3);
    translate: -50% 0;
    white-space: nowrap;
  }
  .say {
    flex: 1;
    display: grid;
    align-content: center;
    justify-items: center;
    gap: 12px;
    padding: 24px;
    text-align: center;
    color: var(--ink-4);
  }
  .say h3 {
    font: 550 14px/1.5 var(--sans);
    max-width: 420px;
  }
  .say p {
    max-width: min(420px, 100%);
    color: var(--ink-4);
  }
  .acts {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
  }
  .say input {
    height: 30px;
    width: 200px;
    padding: 0 10px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    outline: none;
  }
  .say input:focus {
    border-color: var(--path-line);
  }
  .bar {
    width: min(280px, 80%);
    height: 3px;
    border-radius: 3px;
    background: var(--press);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    border-radius: 3px;
    background: var(--path);
    transition: width var(--move);
  }
  .bar .any {
    animation: look 1.1s var(--ease) infinite alternate;
  }
  @keyframes look {
    to {
      margin-left: 70%;
    }
  }
</style>
