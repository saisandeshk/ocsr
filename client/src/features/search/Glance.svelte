<script lang="ts">
  // A document as it looks in the reader, without its tools: to see whether this is the one.
  import "katex/dist/katex.min.css";
  import "../lesson/lesson.css";
  import type { Doc } from "../../../../shared/types";
  import { look, prefs } from "../../core/prefs.svelte";
  import { fetchDoc, have } from "../lesson/docs";
  import { Letters, share } from "../lesson/marks.svelte";
  import { goTo } from "../lesson/place";
  let { ref, anchor, words }: { ref: string; anchor: string; words: string[] } = $props();
  const own = {};
  let d = $state.raw<Doc | null>(null);
  let view = $state<HTMLElement>();
  let body = $state<HTMLElement>();
  $effect(() => {
    const r = ref;
    d = have(r) ?? d;
    if (d?.ref !== r)
      void fetchDoc(r).then(
        (x) => {
          if (ref === r) d = x;
        },
        () => {},
      );
  });
  const html = $derived(
    d
      ? look.dark
        ? d.html.replace(/(<figure class="fig"[^>]*data-themes[^>]*>\s*<img src="[^"?]+)"/g, '$1?theme=dark"')
        : d.html
      : "",
  );
  $effect(() => {
    if (!d || !body || !view || d.ref !== ref) return;
    void html;
    const letters = new Letters(body);
    const list = words
      .filter((w) => w.length > 1)
      .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/s$/i, ""));
    const ranges = list.length
      ? [...letters.text.matchAll(new RegExp(`(?<![\\p{L}\\d])(?:${list.join("|")})\\p{L}{0,3}`, "giu"))]
          .slice(0, 600)
          .map((m) => letters.range(m.index, m.index + m[0].length))
      : [];
    share("lesson-found", own, ranges);
    if (anchor) goTo(view, body, { a: anchor });
    else view.scrollTo({ top: 0 });
    // The section is right; the first match in it may still be further down.
    const top = view.getBoundingClientRect();
    const from = anchor ? (body.querySelector(`[id="${CSS.escape(anchor)}"]`)?.getBoundingClientRect().top ?? 0) : 0;
    const hit = ranges.find((r) => r.getBoundingClientRect().top >= from);
    if (hit) {
      const b = hit.getBoundingClientRect();
      if (b.top > top.bottom - 60) view.scrollBy({ top: b.top - top.top - 140 });
    }
    return () => share("lesson-found", own, []);
  });
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  bind:this={view}
  class="view"
  style:--read="{prefs.readSize - 0.5}px"
  tabindex="0"
  role="document"
  aria-label={d?.title}
>
  {#if d}<div class="page">
      <p class="from">
        {[
          d.no && d.kind === "lesson" ? `Lesson ${d.no}` : "",
          d.courseTitle,
          d.partTitle !== d.courseTitle ? d.partTitle : "",
        ]
          .filter(Boolean)
          .join("  ·  ")}
      </p>
      <h1>{d.title}</h1>
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
      <article
        bind:this={body}
        class="lesson"
        onclick={(e) => {
          if ((e.target as HTMLElement).closest("a")) e.preventDefault();
        }}
      >
        {@html html}
      </article>
    </div>{/if}
</div>

<style>
  .view {
    height: 100%;
    overflow: hidden auto;
    outline: none;
    container-type: inline-size;
    font-size: var(--read);
    background: var(--surface);
  }
  .page {
    max-width: calc(40em + 72px);
    margin: 0 auto;
    padding: 30px 36px 60px;
  }
  h1 {
    margin: 0.3em 0 0.7em;
    font: 660 1.7em/1.18 var(--sans);
    letter-spacing: -0.026em;
  }
  .from {
    overflow: hidden;
    color: var(--ink-4);
    font: 500 11.5px/1.4 var(--mono);
    text-overflow: ellipsis;
    white-space: pre;
  }
</style>
