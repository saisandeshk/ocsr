<script lang="ts">
  import { untrack } from "svelte";
  // One page: its picture, and over it the links, the highlights, what find has found and what is selected.
  import { MessageSquareText } from "@lucide/svelte";
  import type { Place } from "../../../../shared/pdf";
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { pictureOf } from "./dark";
  import { draw, inTurn, type Area } from "./engine";
  import { Pointing } from "./pointing.svelte";
  import type { Box, Reading } from "./reading.svelte";
  import type { Rect } from "./text";
  let { r, box }: { r: Reading; box: Box } = $props();
  type Link = Rect & { url?: string; dest?: any };
  const MOST = 14e6;
  const n = $derived(box.n);
  const w = $derived(box.w);
  const h = $derived(box.h);
  const scale = $derived(box.scale);
  let canvas: HTMLCanvasElement;
  let sharp = $state<HTMLCanvasElement>();
  let drawn = $state(false);
  let early = $state(false);
  let failed = $state(false);
  let words = $state(0);
  let links = $state.raw<Link[]>([]);
  let area = $state.raw<Area | null>(null);
  let again = $state(0);
  const put = (c: HTMLCanvasElement, b: ImageBitmap) => {
    c.width = b.width;
    c.height = b.height;
    c.getContext("bitmaprenderer")!.transferFromImageBitmap(b);
  };
  /** Device pixels of the whole page, and the part of them one canvas can carry. */
  const W = $derived(Math.max(1, Math.round(w * r.dpr)));
  const H = $derived(Math.max(1, Math.round(h * r.dpr)));
  const share = $derived(W * H > MOST ? Math.sqrt(4e6 / (W * H)) : 1);

  // While the book is still opening, or its pieces take long to come, the server's own drawing of the page can be read already.
  const seen = $derived(r.inSight(n));
  $effect(() => {
    if (drawn || early || !seen || r.turn) return;
    const stop = new AbortController();
    const ask = () =>
      pictureOf(r.id, n, r.dark, stop.signal, Math.round(w * r.dpr)).then(
        (b) => {
          if (drawn) return b.close();
          put(canvas, b);
          early = true;
        },
        () => {},
      );
    // A moment later in any case: at first the book lies open at its beginning, and then goes to where it was left.
    const start = setTimeout(
      ask,
      untrack(() => (r.file ? 250 : 20)),
    );
    return () => {
      clearTimeout(start);
      stop.abort();
    };
  });
  $effect(() => {
    if (!r.file) return;
    const o = {
      scale: scale * r.dpr * share,
      w: Math.round(W * share),
      h: Math.round(H * share),
      turn: r.turn,
      dark: r.dark,
    };
    const stop = new AbortController();
    const num = n;
    void again;
    const start = setTimeout(
      async () => {
        try {
          const page = await r.page(num);
          if (stop.signal.aborted) return;
          const b = await inTurn(
            () => r.away(num),
            stop.signal,
            () => draw(page, o, stop.signal),
          );
          if (stop.signal.aborted) return b.close();
          put(canvas, b);
          const first = !drawn;
          drawn = true;
          failed = false;
          const t = await r.words(num);
          if (first) t.measure();
          words++;
          if (!links.length) links = await linksOf(num);
        } catch (e: any) {
          if (!stop.signal.aborted && e?.name !== "RenderingCancelledException") {
            console.warn(e);
            failed = !drawn;
            r.trouble = true;
          }
        }
      },
      drawn ? 130 : r.hurry ? 70 : 0,
    ); // while zooming, the old picture is stretched until the hand rests
    return () => {
      clearTimeout(start);
      stop.abort();
    };
  });
  // Far in, a whole page would take hundreds of megabytes. Then only what is in sight is drawn sharp, on top.
  $effect(() => {
    if (share === 1 || !drawn || !r.file) {
      area = null;
      return;
    }
    const d = r.dpr;
    const x0 = Math.max(0, Math.floor((r.left - box.x - 80) * d));
    const y0 = Math.max(0, Math.floor((r.top - box.y - 120) * d));
    const x1 = Math.min(W, Math.ceil((r.left - box.x + r.w + 80) * d));
    const y1 = Math.min(H, Math.ceil((r.top - box.y + r.h + 120) * d));
    if (x1 <= x0 || y1 <= y0) {
      area = null;
      return;
    }
    const a = { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    const stop = new AbortController();
    const num = n;
    const o = { scale: scale * d, turn: r.turn, dark: r.dark, w: W, h: H, area: a };
    const start = setTimeout(async () => {
      try {
        const page = await r.page(num);
        const b = await inTurn(
          () => r.away(num) - 1,
          stop.signal,
          () => draw(page, o, stop.signal),
        );
        if (stop.signal.aborted || !sharp) return b.close();
        put(sharp, b);
        area = a;
      } catch {}
    }, 110);
    return () => {
      clearTimeout(start);
      stop.abort();
    };
  });
  $effect(() => {
    const num = n;
    return () => r.leave(num);
  });

  async function linksOf(num: number): Promise<Link[]> {
    const page = await r.page(num);
    const t = await r.words(num);
    const v = r.shape(num)!;
    const out: Link[] = [];
    for (const a of (await page.getAnnotations({ intent: "display" })) as any[]) {
      if (a.subtype !== "Link" || !(a.url || a.unsafeUrl || a.dest)) continue;
      const [x0, y0, x1, y1] = [
        ...v.convertToViewportPoint(a.rect[0], a.rect[1]),
        ...v.convertToViewportPoint(a.rect[2], a.rect[3]),
      ];
      out.push({
        x: Math.min(x0, x1) / v.width,
        y: Math.min(y0, y1) / v.height,
        w: Math.abs(x1 - x0) / v.width,
        h: Math.abs(y1 - y0) / v.height,
        url: a.url || a.unsafeUrl,
        dest: a.dest,
      });
    }
    // Addresses printed as plain words are links too.
    for (const m of t.text.matchAll(/\bhttps?:\/\/[^\s<>"”’)\]}]+/g)) {
      const url = m[0].replace(/[.,;:!?]+$/, "");
      const [q] = t.rects(m.index, m.index + url.length, v);
      if (
        q &&
        !out.some(
          (l) =>
            q.x + q.w / 2 > l.x - 0.01 &&
            q.x + q.w / 2 < l.x + l.w + 0.01 &&
            q.y + q.h / 2 > l.y - 0.005 &&
            q.y + q.h / 2 < l.y + l.h + 0.005,
        )
      )
        out.push({ ...q, url });
    }
    return out;
  }
  $effect(() => {
    void r.turn;
    if (words && links.length) {
      const num = n;
      void linksOf(num).then(
        (l) => {
          if (num === n) links = l;
        },
        () => {},
      );
    }
  });
  async function follow(e: MouseEvent, l: Link) {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
    e.preventDefault();
    if (r.range) return;
    if (l.url) return void openLink(l.url).catch(fail);
    const p: Place | null = await r.resolve(l.dest).catch(() => null);
    if (p) r.jump({ ...p, mark: true });
  }

  // What the words themselves point to is shown beside them. A link of the file that lies there would only lead away.
  const spots = $derived(
    words
      ? r.pointing.spots(n).map((s) => ({ s, key: Pointing.key(n, s), rects: r.rects(n, [n, s.at], [n, s.end]) }))
      : [],
  );
  const over = (l: Rect, q: Rect) =>
    Math.min(l.x + l.w, q.x + q.w) - Math.max(l.x, q.x) > Math.min(l.w, q.w) * 0.5 &&
    Math.min(l.y + l.h, q.y + q.h) - Math.max(l.y, q.y) > Math.min(l.h, q.h) * 0.4;
  const plain = $derived(links.filter((l) => l.url || !spots.some((x) => x.rects.some((q) => over(l, q)))));

  const inside = (a: [number, number], b: [number, number]) =>
    words && a[0] <= n && b[0] >= n ? r.rects(n, a, b) : [];
  const marks = $derived(
    r.marks
      .filter((m) => m.from[0] <= n && m.to[0] >= n)
      .map((m) => ({ m, rects: inside(m.from, m.to) }))
      .filter((x) => x.rects.length),
  );
  const chosen = $derived(r.range ? inside(...r.range) : []);
  const hits = $derived(
    r.find.open && words
      ? r.find.hits
          .filter((x) => x.page === n)
          .slice(0, 400)
          .map((x) => ({ now: x === r.hit, rects: inside([n, x.at], [n, x.end]) }))
      : [],
  );
  const lit = $derived(r.flash?.page === n ? r.flash : null);
  const litRects = $derived(
    !lit
      ? []
      : lit.to > lit.from
        ? inside([n, lit.from], [n, lit.to])
        : [{ x: 0, y: Math.max(0, lit.y - 0.004), w: 1, h: Math.min(0.04, 34 / h) }],
  );
  const pct = (q: Rect) => `left:${q.x * 100}%;top:${q.y * 100}%;width:${q.w * 100}%;height:${q.h * 100}%`;
</script>

<div
  class={["page", { dark: r.dark, drawn, early }]}
  data-page={n}
  style:left={box.x + "px"}
  style:top={box.y + "px"}
  style:width={w + "px"}
  style:height={h + "px"}
  role="img"
  aria-label={`Page ${r.label(n)}`}
>
  {#if !drawn && !early}<div class="wait">
      {#if failed}<p>This page did not arrive.</p>
        <Button
          size="s"
          onclick={() => {
            failed = false;
            again++;
            r.retry();
          }}
        >
          Try again
        </Button>{:else}<span class="num">{r.label(n)}</span>{/if}
    </div>{/if}
  <canvas bind:this={canvas}></canvas>
  <canvas
    bind:this={sharp}
    hidden={!area}
    style:left={(area?.x ?? 0) / r.dpr + "px"}
    style:top={(area?.y ?? 0) / r.dpr + "px"}
    style:width={(area?.w ?? 0) / r.dpr + "px"}
    style:height={(area?.h ?? 0) / r.dpr + "px"}
  ></canvas>
  <div class="ink">
    {#each marks as { m, rects } (m.id)}{#each rects as q}<i
          class={["mark", m.kind, { on: r.picked === m.id }]}
          style={pct(q)}
        ></i>{/each}{/each}
    {#each hits as x}{#each x.rects as q}<i class={["hit", { now: x.now }]} style={pct(q)}></i>{/each}{/each}
    {#key lit?.key}{#each litRects as q}<i class="flash" style={pct(q)}></i>{/each}{/key}
    {#each chosen as q}<i class="chosen" style={pct(q)}></i>{/each}
  </div>
  {#each plain as l}<a
      href={l.url || "#page"}
      style={pct(l)}
      draggable="false"
      tabindex="-1"
      aria-label={l.url || "Go to this place in the book"}
      {@attach tip(l.url && !l.url.startsWith("mailto") ? l.url.replace(/^https?:\/\/(www\.)?/, "").slice(0, 90) : "")}
      onclick={(e) => follow(e, l)}
    ></a>{/each}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  {#each spots as { s, key, rects } (key)}<a
      href="#page"
      class={["spot", { on: r.pointing.is(n, s) }]}
      data-spot={key}
      draggable="false"
      tabindex="-1"
      role="button"
      aria-haspopup="dialog"
      aria-label={r.ready.get(n)?.text.slice(s.at, s.end).replace(/\s+/g, " ")}
      onpointerenter={(e) => r.pointing.enter(n, s, e)}
      onpointermove={(e) => r.pointing.move(e)}
      onpointerleave={() => r.pointing.leave()}
      onclick={(e) => {
        e.preventDefault();
        if (r.range) return;
        if (r.pointing.is(n, s) && r.pointing.open!.held) r.pointing.shut();
        else void r.pointing.show(n, s, true);
      }}
    >
      {#each rects as q}<i style={pct(q)}></i>{/each}
    </a>{/each}
  {#each marks.filter((x) => x.m.note && x.m.from[0] === n) as { m, rects } (m.id)}<button
      class={["pin", m.kind]}
      style:top={rects[0].y * 100 + "%"}
      style:left={`min(${(rects[0].x + rects[0].w) * 100}% + 4px, 100% - 20px)`}
      aria-label="Read the note"
      {@attach tip(m.note!.length > 160 ? m.note!.slice(0, 160) + "…" : m.note!)}
      onclick={() => (r.picked = m.id)}
    >
      <MessageSquareText size={12} strokeWidth={2} />
    </button>{/each}
</div>

<style>
  .page {
    position: absolute;
    background: #fff;
    box-shadow: 0 0 0 1px var(--line-2);
    isolation: isolate;
    contain: layout style;
  }
  .page.dark {
    background: var(--surface);
    box-shadow: 0 0 0 1px var(--line);
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  .page:not(.drawn, .early) canvas {
    visibility: hidden;
  }
  .wait {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 10px;
    color: var(--ink-3);
  }
  .wait .num {
    font-size: 22px;
    color: #0002;
  }
  .dark .wait .num {
    color: var(--line-3);
  }
  .page:not(.dark) .wait p {
    color: #555;
  }
  /* Color goes into the paper, not over the words: multiplied into white, screened onto black, letters keep their edges. */
  .ink {
    position: absolute;
    inset: 0;
    pointer-events: none;
    mix-blend-mode: multiply;
    --paper: #fff;
    --on: #0a0a0c;
  }
  .dark .ink {
    mix-blend-mode: screen;
    --paper: #000;
    --on: var(--ink);
  }
  i {
    position: absolute;
    border-radius: 2px;
  }
  .mark {
    background: color-mix(in srgb, var(--path) 26%, var(--paper));
  }
  .question {
    background: color-mix(in srgb, var(--warn) 24%, var(--paper));
    box-shadow: inset 0 -1.5px color-mix(in srgb, var(--warn) 80%, var(--paper));
  }
  .mark.on {
    background: color-mix(in srgb, var(--path) 42%, var(--paper));
  }
  .question.on {
    background: color-mix(in srgb, var(--warn) 38%, var(--paper));
  }
  .hit {
    background: color-mix(in srgb, var(--on) 17%, var(--paper));
  }
  .now {
    background: color-mix(in srgb, var(--path) 52%, var(--paper));
    box-shadow: 0 0 0 1.5px color-mix(in srgb, var(--path) 80%, var(--paper));
  }
  .chosen {
    border-radius: 0;
    background: color-mix(in srgb, var(--path) 34%, var(--paper));
  }
  .flash {
    background: color-mix(in srgb, var(--path) 48%, var(--paper));
    animation: fade 1.8s 250ms ease-out both;
  }
  @keyframes fade {
    to {
      opacity: 0;
    }
  }
  a {
    position: absolute;
    border-radius: 3px;
    cursor: pointer;
  }
  a:not(.spot):hover,
  .spot:hover i,
  .spot:focus i,
  .on i {
    background: color-mix(in srgb, var(--path) 14%, transparent);
    box-shadow: 0 1.5px var(--path);
  }
  /* Its words may stand on two lines, so it is only what holds them together. */
  .spot {
    position: static;
    outline: none;
  }
  .spot i {
    border-radius: 3px;
  }
  .pin {
    position: absolute;
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
    margin-top: -9px;
    border-radius: 5px 5px 5px 1px;
    background: var(--path);
    color: var(--on-path);
  }
  .pin.question {
    background: var(--warn);
    box-shadow: none;
  }
</style>
