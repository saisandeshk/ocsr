<script lang="ts">
  // Lessons, exercises and problems: one reader for all three. The server writes the text; this gives it a place to be read in.
  import { sight, type Scope } from "../../core/sights.svelte";
  import From from "../made/From.svelte";
  import "katex/dist/katex.min.css";
  import "./lesson.css";
  import { mount, onMount, tick, unmount, untrack } from "svelte";
  import {
    ArrowLeft,
    ArrowRight,
    Check,
    ChevronLeft,
    ChevronRight,
    ListTree,
    PencilLine,
    Play,
    RotateCcw,
    Volume2,
  } from "@lucide/svelte";
  import { langName } from "../../../../shared/syntax";
  import { finished, made } from "../../../../shared/progress";
  import type { Doc, Source } from "../../../../shared/types";
  import { api, enc } from "../../core/api";
  import { mark, progress, roadmap } from "../../core/atlas.svelte";
  import { can, command, run } from "../../core/commands.svelte";
  import { desk, openLink } from "../../core/desk.svelte";
  import { emit, on } from "../../core/events.svelte";
  import { look, prefs } from "../../core/prefs.svelte";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty, tip } from "../../ui/tip";
  import Menu from "../../ui/Menu.svelte";
  import End from "../route/End.svelte";
  import { after, goOn, here as route, isDone, openRoute, openStep, placeOf as placeOn } from "../route/route.svelte";
  import LabHead from "../labs/Head.svelte";
  import Practice from "../gym/After.svelte";
  import { gym } from "../gym/gym.svelte";
  import Station from "../topic/Station.svelte";
  import { today } from "../today/today.svelte";
  import { alive, copied } from "./alive";
  import Aloud from "./Aloud.svelte";
  import { aloud } from "./aloud.svelte";
  import { begin, begun, elsewhere, langsOf, startOver, takeOver, tongue, type Begun } from "./begin";
  import { Copy } from "./copy.svelte";
  import { fetchDoc, have, kindOf, said, title, turnBack, turnTo } from "./docs";
  import { Lab } from "./lab.svelte";
  import { Marks } from "./marks.svelte";
  import Outline from "./Outline.svelte";
  import Peek, { type Look } from "./Peek.svelte";
  import Pick from "./Pick.svelte";
  import { flash, goTo, placeOf } from "./place";
  import { fit } from "./room";
  import { Words } from "./words";
  import Zoom from "./Zoom.svelte";
  /** What one does in a lab. */
  const KINDS = { build: "Build it", fix: "Mend it", metric: "Reach a score", open: "Write a report" };
  let { source, active }: { source: Source; active: boolean } = $props();
  const id = untrack(() => source.id);
  const ref = untrack(() => source.ref!);
  const marks = new Marks(ref);
  const words = new Words();
  let d = $state.raw<Doc | null>(have(ref) ?? null);
  let failed = $state("");
  let view = $state<HTMLElement>();
  let body = $state<HTMLElement>();
  let page = $state<HTMLElement>();
  let width = $state(0);
  let share = $state(0);
  let now = $state("");
  let lab = $state.raw<Lab>();
  let copy = $state.raw<Copy>();
  let past = $state(false);
  let wants = $state<boolean | null>(null);
  const load = () => {
    failed = "";
    void fetchDoc(ref).then(
      (x) => (d = x),
      (e) => (failed = e.message),
    );
  };
  if (!untrack(() => d)) load();

  const mine = $derived(progress.marks[ref]);
  const done = $derived(d?.kind === "lesson" ? finished(mine) : made(mine));
  const wide = $derived(width >= 1120);
  const outline = $derived((wants ?? wide) && !!d?.toc.length);
  const gutter = $derived(width >= 620);
  const section = $derived(d?.toc.findLast((t, i) => t.depth === 1 && i <= d!.toc.findIndex((x) => x.id === now)));
  const own = $derived(d ? begun(d) : null);
  // Begun in another workspace: at its station, or on another route.
  let other = $state.raw<Begun>();
  $effect(() => {
    if (!d || d.kind === "lesson" || own) return;
    void elsewhere(ref).then(
      (x) => (other = x),
      () => {},
    );
  });
  // On a route, the next step follows, and not the next lesson of the course.
  const place = $derived(placeOn(route.route, source));
  const step = $derived(place?.at);
  /** The lesson behind a problem, for one who does not get on. */
  const taught = $derived(d?.kind === "problem" ? gym.lessonFor(ref) : undefined);
  /** Where one goes on: with what else trains the same lesson, or else with what follows in the course or in the set. */
  const onto = $derived((taught && gym.after(ref)) || d?.next);
  /** The course that it is a lesson of. */
  const course = $derived(d?.kind === "lesson" ? roadmap.courses.find((c) => c.id === d!.course) : undefined);
  /** On a route that somebody has put together one is told so. In its course the next lesson is simply the next. */
  const trip = $derived(place && !place.route.course ? place : null);
  // Where it stands in its course or project. On a route that counts, and two numbers would be one too many.
  const number = $derived(d && !(place && d.kind !== "lesson") ? said(d) : "");
  const ahead = $derived(place && after(place));
  // Figures arrive in the colors of the page they will stand on.
  const html = $derived(
    d
      ? untrack(() => look.dark)
        ? d.html.replace(/(<figure class="fig"[^>]*data-themes[^>]*>\s*<img src="[^"?]+)"/g, '$1?theme=dark"')
        : d.html
      : "",
  );
  $effect(() => {
    const dark = look.dark;
    body?.querySelectorAll<HTMLImageElement>(".fig[data-themes] img").forEach((i) => {
      const plain = i.src.replace(/\?theme=dark$/, "");
      const want = dark ? plain + "?theme=dark" : plain;
      if (i.src !== want) i.src = want;
    });
  });

  $effect(() => {
    // the page has been laid out: bring it to life, and go to where the reader was
    if (!d || !body || !view) return;
    const doc = d;
    const b = body;
    const v = view;
    return untrack(() => {
      const l = (lab = new Lab(doc));
      copy = doc.notebook && new Copy(doc);
      const stop = alive(b, doc, l, copy);
      fit(b);
      const at = source.at;
      const target = at && goTo(v, b, at);
      if (at?.flash) {
        flash(target || null);
        desk.mark(source.id, { flash: undefined });
      }
      measure();
      if (ide.tree.length) void l.recall();
      const idle = requestIdleCallback(
        () => {
          marks.paint(b);
          words.read(b, marks.letters!);
          void marks.load().then(
            () => marks.paint(b),
            () => {},
          );
          for (const x of [doc.next, doc.prev]) if (x) void fetchDoc(x.ref).catch(() => {});
        },
        { timeout: 600 },
      );
      return () => {
        cancelIdleCallback(idle);
        stop();
        l.close();
        copy?.close();
        marks.clear();
        words.clear();
      };
    });
  });
  $effect(() => {
    void marks.list;
    if (body && marks.letters) untrack(() => marks.paint(body!));
  });
  $effect(() => {
    // Where the stretch of the route ends, the page says so.
    const until = step?.until;
    if (!until || !d || !body) return;
    const head = body.querySelector(`[id="${CSS.escape(until)}"]`);
    const at = head?.closest(".step") ?? (head?.matches(".sec > :first-child") ? head.parentElement : head);
    if (!at) return;
    const target = document.createElement("div");
    target.dataset.ours = "";
    const was = at.getBoundingClientRect().top;
    at.before(target);
    const end = mount(End, { target, props: { place: untrack(() => place!) } });
    // Whoever is behind it stays on the same line.
    const v = untrack(() => view);
    if (v && was < v.getBoundingClientRect().top) v.scrollTop += at.getBoundingClientRect().top - was;
    return () => {
      void unmount(end);
      target.remove();
    };
  });
  $effect(() => {
    void marks.picked;
    untrack(() => marks.point());
  });

  /* ── Where you are ─────────────────────────────────────────────────────── */
  let top = 90;
  let heads: { id: string; y: number }[] = [];
  let steps: { e: HTMLElement; y: number; end: number; at?: number }[] = [];
  let timer = 0;
  let queued = 0;
  function measure() {
    if (!view || !body) return;
    fit(body);
    const o = view.scrollTop - view.getBoundingClientRect().top;
    top = body.getBoundingClientRect().top + o - 24;
    heads = [...body.querySelectorAll<HTMLElement>("h2[id], h3[id]")].map((h) => ({
      id: h.id,
      y: h.getBoundingClientRect().top + o,
    }));
    steps = [...body.querySelectorAll<HTMLElement>(".step")].map((e) => {
      const r = e.getBoundingClientRect();
      return { e, y: r.top + o, end: r.bottom + o };
    });
    scrolled();
  }
  function scrolled() {
    cancelAnimationFrame(queued);
    queued = requestAnimationFrame(() => {
      if (!view) return;
      const y = view.scrollTop;
      // How far one is: in the whole page, or in the stretch of it that belongs to the route.
      const place = (id?: string) => heads.find((h) => h.id === id)?.y;
      const from = Math.max(0, (place(step?.from) ?? 0) - 200);
      const room = (place(step?.until) ?? view.scrollHeight) - view.clientHeight - from;
      share = room > 40 ? Math.max(0, Math.min(1, (y - from) / room)) : 1;
      past = y > top;
      let at = "";
      for (const h of heads) if (h.y <= y + 200) at = h.id;
      now = at || heads[0]?.id || "";
      for (const s of steps) {
        const at = Math.max(0, Math.min(1, (y + 200 - s.y) / (s.end - s.y)));
        if (s.at === at) continue;
        s.at = at;
        s.e.classList.toggle("here", at > 0 && at < 1);
        s.e.classList.toggle("past", at === 1);
        s.e.style.setProperty("--in", at.toFixed(4));
      }
    });
    clearTimeout(timer);
    timer = window.setTimeout(keep, 350);
  }
  const keep = () => {
    if (view && body && view.clientHeight && desk.sources.some((s) => s.id === source.id))
      desk.mark(source.id, { ...placeOf(view, body), done: undefined });
  };
  $effect(() => on("leaving", keep));
  onMount(() => {
    const seen = new ResizeObserver(() => measure());
    if (page) seen.observe(page);
    // The letters of formulas are fetched with the first formula, and have other widths than those that stood in for them.
    const lettered = () => {
      if (!view || !body?.querySelector(".katex")) return;
      const at = placeOf(view, body);
      if (fit(body, true) && view.scrollTop > 4) goTo(view, body, at);
    };
    document.fonts.addEventListener("loadingdone", lettered);
    return () => {
      document.fonts.removeEventListener("loadingdone", lettered);
      seen.disconnect();
      clearTimeout(timer);
      cancelAnimationFrame(queued);
    };
  });
  // Another width or text size: stay on the same line.
  let last = 0;
  $effect(() => {
    const w = width;
    const s = prefs.readSize;
    void s;
    if (w && body) fit(body);
    if (w && last && w !== last && view && body) {
      const at = untrack(() => desk.sources.find((x) => x.id === source.id)?.at);
      if (at) goTo(view, body, at);
    }
    last = w;
  });
  const jump = (id: string) => {
    if (!view || !body) return;
    keep();
    goTo(view, body, { a: id }, true);
    if (!wide) wants = null;
  };
  $effect(() => {
    const at = source.at;
    if (at?.flash && d && view && body)
      untrack(() => {
        flash(goTo(view!, body!, at));
        desk.mark(source.id, { flash: undefined });
      });
  });

  /* ── Going somewhere ───────────────────────────────────────────────────── */
  const go = (to: string, apart = false) => {
    if (to.split("#")[0] === ref) {
      const id = to.split("#")[1];
      if (id) {
        jump(id);
        flash(body?.querySelector(`[id="${CSS.escape(id)}"]`) ?? null);
      } else view?.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    keep();
    peek = null;
    void turnTo(source, to, { apart }).catch(fail);
  };
  const back = () => {
    keep();
    void turnBack(source).catch(fail);
  };
  /** The same notebook where its author put it, for what only that page has: its issues, its versions. */
  const pageOf = (d: Doc) => {
    const url = d.notebook!.page;
    return { kind: "site" as const, title: d.title, by: new URL(url).hostname.replace(/^www\./, ""), url };
  };
  const where = (d: Doc) => {
    const host = new URL(d.notebook!.page).hostname.replace(/^www\./, "");
    const name = /(^|\.)github\.com$/.test(host)
      ? "GitHub"
      : { "colab.research.google.com": "Colab", "kaggle.com": "Kaggle", "huggingface.co": "Hugging Face" }[host];
    return `on ${name ?? host}`;
  };
  /** One of today's steps: then the day goes on with this, and not the course. */
  const planned = $derived(today.running && today.here?.ref === ref);
  const on_ = () => {
    if (planned) return void today.on();
    if (d && !done) mark(ref, d.kind === "lesson" ? { read: true } : { done: true });
    if (place) void goOn(place);
    else if (d?.next) go(d.next.ref);
  };
  let zoom = $state<{ src: string; alt: string; caption: string }>();
  async function clicked(e: MouseEvent) {
    const t = e.target as HTMLElement;
    const a = t.closest<HTMLElement>("a");
    const apart = e.ctrlKey || e.metaKey || e.button === 1;
    if (a) {
      e.preventDefault();
      if (a.dataset.ref) return go(a.dataset.ref, apart);
      if (a.dataset.file) return file(a.dataset.file);
      const url = (a as HTMLAnchorElement).href;
      if (/^https?:/.test(url)) return void openLink(url).catch(fail);
      return;
    }
    if (e.button) return;
    const img = t.closest<HTMLImageElement>(".fig img");
    if (img) {
      const f = img.closest(".fig")!;
      zoom = {
        src: img.currentSrc || img.src,
        alt: img.alt,
        caption: f.querySelector("figcaption")?.textContent ?? "",
      };
      return;
    }
    const cite = t.closest<HTMLElement>('.cites [data-kind="book"]:not(:has(a))');
    if (cite) {
      const { openBook } = await import("../pdf");
      return void openBook(cite.dataset.book!, cite.dataset.at).catch(fail);
    }
    if (getSelection()?.isCollapsed) marks.picked = marks.at(e.clientX, e.clientY);
  }
  async function file(path: string) {
    try {
      const f = await api.get<string | { files: { name: string; dir: boolean }[] }>("/course-file/" + enc(path));
      const name = path.split("/").pop()!;
      await ide.openVirtual("course:" + path, {
        title: name,
        text: typeof f === "string" ? f : f.files.map((x) => x.name + (x.dir ? "/" : "")).join("\n"),
      });
    } catch (e) {
      fail(e);
    }
  }

  /* ── A look at a link or a word ────────────────────────────────────────── */
  let peek = $state.raw<Look | null>(null);
  let rest = 0;
  let hold = false;
  function hover(e: PointerEvent) {
    if (e.pointerType === "touch" || e.buttons) return;
    const a = (e.target as HTMLElement).closest<HTMLElement>("a.ref");
    clearTimeout(rest);
    if (a) {
      const to = a.dataset.ref!;
      if (to.split("#")[0] === ref) return;
      void fetchDoc(to.split("#")[0]).catch(() => {});
      const box = a.getClientRects()[0];
      rest = window.setTimeout(() => (peek = { box, ref: to }), 320);
      return;
    }
    const x = e.clientX;
    const y = e.clientY;
    rest = window.setTimeout(() => {
      const w = words.under(x, y);
      if (w) peek = { box: w.box, word: w.w };
      else if (!hold) peek = null;
    }, 260);
  }
  const leave = () => {
    clearTimeout(rest);
    rest = window.setTimeout(() => {
      if (!hold) peek = null;
    }, 160);
  };

  /* ── What is selected ──────────────────────────────────────────────────── */
  let chosen = $state.raw<Range | null>(null);
  let pick = $state<{ write: () => Promise<void> }>();
  function choose() {
    const s = getSelection();
    const r = s?.rangeCount && !s.isCollapsed ? s.getRangeAt(0) : null;
    chosen =
      r &&
      body?.contains(r.commonAncestorContainer) &&
      r.toString().trim() &&
      !(r.commonAncestorContainer as Element).closest?.("textarea")
        ? r.cloneRange()
        : null;
    if (chosen) marks.picked = "";
  }
  const under = (r: Range) => {
    let id = "";
    for (const h of body!.querySelectorAll("h2[id], h3[id]"))
      if (h.compareDocumentPosition(r.startContainer) & Node.DOCUMENT_POSITION_FOLLOWING) id = h.id;
    return id;
  };
  async function put(kind: "mark" | "question") {
    if (!chosen || !marks.letters) return;
    const m = await marks.add(chosen, kind, under(chosen));
    getSelection()?.removeAllRanges();
    chosen = null;
    return m;
  }
  const note = (text: string, more?: string) => {
    const m = marks.list.find((x) => x.id === marks.picked);
    const a = m?.a ?? (chosen ? under(chosen) : now);
    emit("capture", {
      kind: source.kind,
      ref: a ? `${ref}#${a}` : ref,
      title: (d!.no ? d!.no + " " : "") + d!.title,
      section: d!.toc.find((t) => t.id === a)?.title,
      text: text.trim(),
      note: more,
    });
  };

  /** A section as text, or all of it. */
  function reading(id = now) {
    const all = [...body!.querySelectorAll<HTMLElement>("h1, h2, h3")];
    const from = id ? all.find((h) => h.id === id) : undefined;
    const until = from && all.slice(all.indexOf(from) + 1).find((h) => h.tagName <= from.tagName);
    const r = document.createRange();
    r.selectNodeContents(body!);
    if (from) r.setStartBefore(from);
    if (until) r.setEndBefore(until);
    // Laid out as it is on the page, a table or a program keeps its shape.
    const box = document.createElement("div");
    box.append(r.cloneContents());
    box.style.cssText = "position:absolute;left:-9999px;width:800px";
    body!.append(box);
    const text = box.innerText;
    box.remove();
    return text;
  }
  $effect(() => {
    if (!active || !d || !body) return;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      title: () =>
        d && [`${d.no ?? ""} ${d.title}`.trim(), d.toc.find((t) => t.id === now)?.title].filter(Boolean).join(" › "),
      get: () => reading(),
      offers: () => (d?.kind === "lesson" ? ["Explain this section"] : ["Give me a hint"]),
      none: () => "This is an exercise already.",
      scopes: () => {
        if (!d || d.kind !== "lesson") return [];
        const parts = d.toc.filter((t) => t.depth === 1);
        const stretch = (t: { id: string; title: string }): Scope => ({
          id: `${ref}#${t.id}`,
          title: t.title,
          text: () => reading(t.id),
          at: { a: t.id, n: 0, f: 0, flash: true },
        });
        const all: Scope = {
          id: ref,
          title: d.title,
          note: "the whole lesson",
          text: () => reading(""),
          at: { a: "", n: 0, f: 0 },
        };
        // A lesson is one thought from its beginning to its end, so all of it comes first.
        return [all, ...(section ? [stretch(section)] : []), ...parts.filter((t) => t !== section).map(stretch)];
      },
    });
  });

  const here = () => active && !!d;
  $effect(() => {
    if (!active) return;
    return untrack(() =>
      command(
        {
          id: "read.back",
          title: "Back to where you were",
          group: "Lesson",
          keys: "Alt+ArrowLeft",
          when: () => here() && !!source.trail?.length,
          run: back,
        },
        {
          id: "read.outline",
          title: "Outline of this lesson",
          group: "Lesson",
          keys: "Alt+O",
          icon: ListTree,
          when: here,
          run: () => (wants = !outline),
        },
        {
          id: "read.on",
          title: "Go on to the next one",
          group: "Lesson",
          also: "done next lesson problem exercise",
          keys: "Alt+G",
          // On a route it is the route that goes on.
          when: () => here() && !route.route && !!onto,
          run: () => (d!.kind === "lesson" ? on_() : go(onto!.ref)),
        },
        {
          id: "read.next",
          title: "Next lesson",
          group: "Lesson",
          keys: "]",
          when: () => here() && !!d?.next,
          run: () => go(d!.next!.ref),
        },
        {
          id: "read.previous",
          title: "Previous lesson",
          group: "Lesson",
          keys: "[",
          when: () => here() && !!d?.prev,
          run: () => go(d!.prev!.ref),
        },
        {
          id: "read.done",
          title: "Mark as read, or not",
          group: "Lesson",
          when: here,
          run: () => mark(ref, d!.kind === "lesson" ? { read: !done } : { done: !done }),
        },
        {
          id: "read.part",
          title: "Open the part this belongs to",
          group: "Lesson",
          when: () => here() && !!d?.part && kindOf(d.part) !== "problem",
          run: () => go(d!.part!),
        },
        {
          id: "read.mark",
          title: "Highlight the selection",
          group: "Lesson",
          keys: "H",
          when: () => here() && !!chosen,
          run: () => put("mark"),
        },
        {
          id: "read.question",
          title: "Mark the selection as a question",
          group: "Lesson",
          keys: "Q",
          when: () => here() && !!chosen,
          run: () => put("question"),
        },
        {
          id: "read.note",
          title: "Write a note on the selection",
          group: "Lesson",
          keys: "N",
          when: () => here() && !!chosen,
          run: () => pick?.write(),
        },
        {
          id: "read.over",
          title: "Start this exercise over",
          group: "Lesson",
          also: "reset restart again empty starter",
          when: () => here() && d!.kind !== "lesson" && d!.kind !== "lab" && !!begun(d!),
          run: () => startOver(d!).catch(fail),
        },
        {
          id: "read.aloud",
          title: "Read this page aloud",
          group: "Lesson",
          also: "listen voice speak text to speech",
          keys: "Alt+Shift+L",
          when: () => here() && aloud.can,
          run: () => (aloud.page === ref ? aloud.toggle() : aloud.start(ref, body!, view!)),
        },
        {
          id: "read.begin",
          title: "Start this exercise",
          group: "Lesson",
          when: () => here() && d!.kind !== "lesson",
          run: () => begin(d!),
        },
      ),
    );
  });
  function key(e: KeyboardEvent) {
    if (e.key === "Escape") {
      if (marks.picked) marks.picked = "";
      else if (peek) peek = null;
      else if (outline && !wide) wants = null;
      else return;
      e.preventDefault();
      e.stopPropagation();
    }
    const q = (e.target as HTMLElement).closest?.(".q[id]");
    if (q && /^[1-4]$/.test(e.key) && !e.ctrlKey && !e.altKey)
      q.querySelectorAll<HTMLButtonElement>(".grade button")[+e.key - 1]?.click();
  }
  // The voice stops with its page.
  $effect(() => {
    const of = ref;
    return () => {
      if (aloud.page === of) aloud.stop();
    };
  });
  // Whoever begins to write beside it writes in its language.
  $effect(() => {
    if (!active || !d) return;
    ide.suits = tongue(d);
    return () => {
      ide.suits = "";
    };
  });
  $effect(() => {
    if (active && view && desk.takes(id)) view.focus({ preventScroll: true });
  });
</script>

<svelte:document onselectionchange={choose} />
<div class="reader" bind:clientWidth={width}>
  <div class="tools">
    {#if source.trail?.length}<Button
        look="quiet"
        size="s"
        icon={ArrowLeft}
        label="Back to where you were"
        keys="Alt+ArrowLeft"
        onclick={back}
      />{/if}
    {#if course}<button
        class={["where", "whole", { past }]}
        onclick={() => void openRoute(course)}
        {@attach tip("The whole course")}
      >
        <span class="cut name">{course.title}</span>
      </button>{/if}
    <button class="where" aria-expanded={outline} onclick={() => (wants = !outline)}>
      {#if d && !past}{#if !course}<span class="cut name">
            {d.courseTitle}
          </span>{/if}{#if d.partTitle && d.partTitle !== d.title}<span
            class={["cut", { over: !course, after: course }]}
          >
            {d.partTitle}
          </span>{/if}{:else if d}{#if d.no}<b class="num">{d.no}</b>{/if}<span class="cut name">
          {d.title}
        </span>{#if section}<span class="over cut">{section.title}</span>{/if}{:else}<span class="cut name">
          {source.title}
        </span>{/if}
    </button>
    {#if done}<span class="done">
        <Check size={13} strokeWidth={2.25} />{d?.kind === "lesson" ? "Read" : "Done"}
      </span>{/if}
    {#if d?.prev || d?.next}<Button
        look="quiet"
        size="s"
        icon={ChevronLeft}
        label={d.prev ? title(d.prev) : "Previous"}
        keys="["
        disabled={!d.prev}
        onclick={() => go(d!.prev!.ref)}
      /><Button
        look="quiet"
        size="s"
        icon={ChevronRight}
        label={d.next ? title(d.next) : "Next"}
        keys="]"
        disabled={!d.next}
        onclick={() => go(d!.next!.ref)}
      />{/if}
    {#if d && aloud.can && aloud.page !== ref}<Button
        look="quiet"
        size="s"
        icon={Volume2}
        label="Read aloud from here"
        keys="Alt+Shift+L"
        onclick={() => aloud.start(ref, body!, view!)}
      />{/if}
    {#if d?.toc.length}<Button
        look="quiet"
        size="s"
        icon={ListTree}
        label="Outline"
        keys="Alt+O"
        pressed={outline || undefined}
        onclick={() => (wants = !outline)}
      />{/if}
    <i class="line" style:scale="{share} 1"></i>
  </div>
  <div class="stage">
    {#if aloud.page === ref}<Aloud />{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
    <div
      bind:this={view}
      class={["view", { gutter, wide: wide && outline }]}
      style:--read="{prefs.readSize}px"
      tabindex="0"
      role="document"
      aria-label={d?.title ?? source.title}
      onscroll={() => {
        scrolled();
        if (peek) peek = null;
      }}
      onkeydown={key}
    >
      <div bind:this={page} class="page">
        {#if d}
          <header>
            <p class="eyebrow">
              <Station state={done ? "known" : "underway"} size={14} ground="var(--surface)" />{#if number}<b>
                  {number}
                </b>{/if}{#if d.level}{#if number}<i></i>{/if}<span>
                  {d.level}
                </span>{/if}{#if d.lab}<i></i><span>{KINDS[d.lab.kind]}</span>{#if d.lab.gpu}<i></i><span class="cut">
                    Needs the graphics card
                  </span>{/if}{/if}{#if d.made}<span>Made for you</span>{/if}{#if taught}<i></i><button
                  class="cut"
                  onclick={() => desk.add({ kind: "lesson", ref: taught!.ref, title: taught!.title })}
                  {@attach tip(`Lesson ${taught.no}: ${taught.title}`)}
                >
                  Taught in {taught.no}
                  {taught.title}
                </button>{/if}{#if d.kind !== "problem"}{#if number}<i></i>{/if}{#if d.part && d.part !== d.ref}<button
                    class="cut"
                    onclick={() => go(d!.part!)}
                  >
                    {d.partTitle}
                  </button>{:else}<span class="cut">{d.courseTitle}</span>{/if}{/if}
            </p>
            <h1>{d.title}</h1>
            {#if copy}<div class="do">
                <Button
                  look="path"
                  size="l"
                  icon={copy.path ? ArrowRight : PencilLine}
                  busy={copy.busy === ""}
                  onclick={() => copy!.open()}
                >
                  {copy.path ? "Open your copy" : "Open in the editor"}
                </Button><Button look="quiet" size="l" onclick={() => desk.add(pageOf(d!))}>
                  See it {where(d)}
                </Button>
              </div>{/if}
            {#if d.kind === "lab"}<LabHead {d} />{:else if d.kind !== "lesson" && !(d.kind === "exercise" && !d.no)}<div
                class="do"
              >
                {#if own}<Button look="path" size="l" icon={ArrowRight} onclick={() => begin(d!)}>
                    Open your file
                  </Button>{:else if d.kind === "problem"}<Button
                    look="path"
                    size="l"
                    icon={Play}
                    onclick={() => begin(d!).catch(fail)}
                  >
                    Start
                  </Button>{:else}{const langs = $derived(langsOf(d!))}<Button
                    look="path"
                    size="l"
                    icon={Play}
                    onclick={() => begin(d!).catch(fail)}
                  >
                    Start in {langName[langs[0]]}
                  </Button>{#if langs.length > 1}<Menu
                      items={langs
                        .slice(1)
                        .map((l) => ({ label: langName[l], run: () => void begin(d!, l).catch(fail) }))}
                      width={180}
                    >
                      {#snippet button({ toggle })}<Button look="quiet" size="l" onclick={toggle}>
                          Another language
                        </Button>{/snippet}
                    </Menu>{/if}{/if}
                {#if !own && other}<Button
                    size="l"
                    about="It is copied here, and stays where it is as well."
                    onclick={() => takeOver(d!, other!).catch(fail)}
                  >
                    <span class="cut">Go on with yours from {other.name}</span>
                  </Button>{/if}
                {#if own && can("check")}<Button
                    size="l"
                    icon={Check}
                    onclick={async () => {
                      await begin(d!);
                      await run("check");
                    }}
                  >
                    Check
                  </Button><Button
                    look="quiet"
                    size="l"
                    icon={RotateCcw}
                    label="Start over from the empty file"
                    onclick={() => startOver(d!).catch(fail)}
                  />{/if}
              </div>{/if}
          </header>
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <article
            bind:this={body}
            class="lesson"
            onclick={clicked}
            onauxclick={(e) => e.button === 1 && clicked(e)}
            onpointermove={hover}
            onpointerleave={leave}
            oncopy={copied}
          >
            {@html html}
          </article>
          {#if d.kind === "lesson"}<Practice lesson={ref} />{/if}
          <footer>
            {#if d.kind === "lesson"}<div class="end">
                <Button look={done ? "line" : "path"} size="l" icon={done ? undefined : Check} onclick={on_}>
                  {place || d.next ? (done ? "Go on" : "Done, go on") : done ? "Read" : "Done"}{#if place || d.next}<kbd
                      aria-hidden="true"
                    >
                      {pretty("Alt+G")}
                    </kbd>{/if}
                </Button><Button look="quiet" size="l" onclick={() => mark(ref, { read: !done })}>
                  {done ? "Mark as not read" : "Only mark as read"}
                </Button>
              </div>{:else if !(d.kind === "exercise" && !d.no)}<div class="end">
                <Button
                  look={done ? "line" : d.kind === "lab" ? "quiet" : "path"}
                  size="l"
                  icon={done ? undefined : Check}
                  onclick={() => mark(ref, { done: !done })}
                >
                  {done ? "Mark as not done" : "Mark as done"}
                </Button>
              </div>{/if}
            <nav aria-label="Before and after">
              {#if planned && today.after}<button class="next" onclick={() => void today.on()}>
                  <small>Next today</small><span>
                    {today.after.name}{today.after.kind === "questions" ? "" : `: ${today.after.title}`}
                  </span>
                </button>{:else if place}<button
                  class="next"
                  onclick={() => (ahead ? openStep(ahead) : openRoute(place.route))}
                >
                  <small>{trip ? (ahead ? "Next on your route" : "Your route") : ahead ? "Next" : "The course"}</small>
                  <span>
                    {ahead
                      ? (trip ? "" : `${ahead.at.no} `) + ahead.at.title
                      : isDone(place.at)
                        ? trip
                          ? "You have been all the way"
                          : "You have read all of it"
                        : trip
                          ? "This is its last step"
                          : "This is its last lesson"}
                  </span>
                </button>{:else if onto}<button class="next" onclick={() => go(onto!.ref)}>
                  <small>Next</small><span>{onto === d.next ? title(d.next!) : onto.title}</span>
                </button>{/if}{#if d.prev}<button onclick={() => go(d!.prev!.ref)}>
                  <small>Before this</small><span>{title(d.prev)}</span>
                </button>{/if}
            </nav>
            {#if d.made}<From doc={d} />{/if}
            {#if d.credit}<p class="credit">
                From <button onclick={() => void openLink(d!.credit!.url).catch(fail)}>{d.credit.text}</button>
              </p>{/if}
          </footer>
          <Pick
            bind:this={pick}
            {marks}
            range={chosen}
            box={page!}
            view={view!}
            onmark={put}
            onnote={note}
            oncard={() => {
              const a = chosen ? under(chosen) : now;
              return a ? `${ref}#${a}` : ref;
            }}
            ondone={() => {
              getSelection()?.removeAllRanges();
              chosen = null;
            }}
          />
        {:else if failed}<Blank page alert title="This page did not load">
            {failed}{#snippet action()}<Button onclick={load}>Try again</Button>{/snippet}
          </Blank>{/if}
      </div>
    </div>
    {#if d && outline}<aside class={["contents", { sheet: !wide, beside: wide }]}>
        <Outline
          toc={d.toc}
          {now}
          marks={marks.sorted()}
          onpick={jump}
          onmark={(m) => {
            marks.picked = m.id;
            const r = marks.range(m.id);
            r?.startContainer.parentElement?.scrollIntoView({ block: "center" });
            if (!wide) wants = null;
            void tick();
          }}
        />
      </aside>{/if}
  </div>
</div>
<Peek
  look={peek}
  onenter={() => {
    hold = true;
    clearTimeout(rest);
  }}
  onleave={() => {
    hold = false;
    leave();
  }}
/>
{#if zoom}<Zoom {...zoom} dark={look.dark && zoom.src.includes("theme=dark")} onclose={() => (zoom = undefined)} />{/if}

<style>
  .reader {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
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
    min-width: 0;
  }
  .line {
    position: absolute;
    left: 0;
    right: 0;
    bottom: -1px;
    height: 2px;
    background: var(--path);
    transform-origin: left;
    pointer-events: none;
  }
  .where {
    display: flex;
    align-items: baseline;
    gap: 8px;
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
  .whole {
    flex: 0 1 auto;
    margin-right: -8px;
  }
  /* Further down the bar says where one is in the lesson. Whoever has gone to this button with the keys keeps it. */
  .whole.past:not(:focus) {
    display: none;
  }
  .num {
    font-weight: 500;
    color: var(--path);
  }
  .name {
    flex: 0 1 auto;
  }
  .over {
    flex: 0 2 auto;
    color: var(--ink-4);
  }
  .after {
    color: var(--ink-3);
  }
  .over::before,
  .after::before {
    content: "/";
    margin-right: 8px;
    color: var(--line-3);
  }
  .done {
    display: flex;
    align-items: center;
    gap: 5px;
    margin: 0 6px;
    color: var(--ink-4);
    font: 500 11px/1 var(--mono);
  }
  .done :global(svg) {
    color: var(--path);
  }
  .stage {
    position: relative;
    display: flex;
    flex: 1;
    min-height: 0;
  }
  .view {
    flex: 1;
    min-width: 0;
    overflow: hidden auto;
    overflow-anchor: none;
    outline: none;
    container-type: inline-size;
    font-size: var(--read);
  }
  /* The contents lie over the room beside the text, so that the scrollbar stands at the edge and not between the two. */
  .view.wide {
    padding-right: 268px;
  }
  .page {
    position: relative;
    max-width: calc(43em + 108px);
    margin: 0 auto;
    padding: 38px 40px 90px;
  }
  .gutter .page {
    padding-left: 58px;
    padding-right: 50px;
  }
  h1 {
    margin: 0.36em 0 0.62em;
    font: 660 1.94em/1.15 var(--sans);
    letter-spacing: -0.028em;
  }
  .eyebrow b {
    color: var(--ink);
    font-weight: 550;
    white-space: nowrap;
  }
  /* What is short stays in one line; what can be cut gives way. */
  .eyebrow > span:not(.cut) {
    flex: none;
    white-space: nowrap;
  }
  .eyebrow button:hover {
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 4px;
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin: 0 0 2em;
  }
  .lesson {
    min-height: 40vh;
  }
  footer {
    max-width: 36.5em;
    margin-top: 3.6em;
  }
  .end {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding-bottom: 1.7em;
  }
  nav {
    display: grid;
    border-top: 1px solid var(--line-2);
  }
  nav button {
    display: grid;
    gap: 2px;
    padding: 13px 0 14px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-2);
    font: 500 1em/1.4 var(--sans);
  }
  nav button:hover span {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 0.24em;
  }
  nav .next {
    color: var(--ink);
    font-weight: 600;
  }
  small {
    color: var(--ink-4);
    font: var(--t-label);
    letter-spacing: 0.07em;
    text-transform: uppercase;
  }
  .credit {
    margin-top: 1.4em;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .credit button {
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  .credit button:hover {
    color: var(--ink-2);
  }
  .contents {
    overflow: auto;
    scrollbar-width: none;
  }
  .contents.sheet {
    position: absolute;
    z-index: 6;
    top: 6px;
    right: 6px;
    width: min(304px, calc(100% - 12px));
    max-height: calc(100% - 40px);
    padding: 8px;
  }
  .contents.beside {
    --ground: var(--surface);
    position: absolute;
    top: 0;
    right: 10px;
    width: 268px;
    max-height: 100%;
    padding: 34px 14px 40px 0;
  }

  @container (width < 620px) {
    .page {
      padding: 26px 20px 70px;
    }
    h1 {
      font-size: 1.62em;
    }
  }
</style>
