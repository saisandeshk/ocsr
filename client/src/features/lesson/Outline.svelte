<script lang="ts">
  // The lesson as a line of its own: its sections are the stations, the color runs to where you are, and your marks stand under their section.
  import { Highlighter, MessageCircleQuestionMark } from "@lucide/svelte";
  import type { TocItem } from "../../../../shared/types";
  import type { LessonMark } from "./marks.svelte";
  let {
    toc,
    now,
    marks,
    onpick,
    onmark,
  }: {
    toc: TocItem[];
    /** The heading you are under. */ now: string;
    marks: LessonMark[];
    onpick: (id: string) => void;
    onmark: (m: LessonMark) => void;
  } = $props();
  type Stop = TocItem & { subs: TocItem[] };
  const stops = $derived.by(() => {
    const l: Stop[] = [];
    for (const t of toc)
      if (t.depth === 1 || !l.length) l.push({ ...t, subs: [] });
      else l[l.length - 1].subs.push(t);
    return l;
  });
  const at = $derived(stops.findIndex((s) => s.id === now || s.subs.some((x) => x.id === now)));
  const under = (s: Stop) =>
    marks.filter((m) => m.a === s.id || s.subs.some((x) => x.id === m.a) || (!m.a && s === stops[0]));
  let el: HTMLElement;
  $effect(() => {
    void now;
    el?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" });
  });
</script>

<nav bind:this={el} aria-label="In this document">
  <ol>
    {#each stops as s, i (s.id)}<li class={{ past: i < at, here: i === at }}>
        <button
          class="stop"
          aria-current={i === at && (now === s.id || !s.subs.length) ? "true" : undefined}
          onclick={() => onpick(s.id)}
        >
          <i></i><span>{s.title}</span>
        </button>
        {#if s.subs.length && (i === at || toc.length < 16)}{#each s.subs as t (t.id)}<button
              class="sub"
              aria-current={now === t.id ? "true" : undefined}
              onclick={() => onpick(t.id)}
            >
              {t.title}
            </button>{/each}{/if}
        {#each under(s) as m (m.id)}<button class="mark" onclick={() => onmark(m)}>
            {#if m.kind === "question"}<MessageCircleQuestionMark size={12} strokeWidth={1.75} />{:else}<Highlighter
                size={12}
                strokeWidth={1.75}
              />{/if}<span>{m.note || m.text}</span>
          </button>{/each}
      </li>{/each}
  </ol>
</nav>

<style>
  li {
    position: relative;
  }
  li:not(:last-child)::before {
    content: "";
    position: absolute;
    left: 9.5px;
    top: 14px;
    bottom: -14px;
    width: 2px;
    background: var(--line-2);
    transition: background var(--move);
  }
  li.past:not(:last-child)::before {
    background: var(--path);
  }
  button {
    display: flex;
    width: 100%;
    padding: 4px 8px 4px 26px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 400 12.5px/1.45 var(--sans);
    text-align: left;
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .stop {
    position: relative;
  }
  i {
    position: absolute;
    left: 6px;
    top: 9px;
    width: 9px;
    height: 9px;
    border: 2px solid var(--line-3);
    border-radius: 50%;
    background: var(--ground, var(--raised));
    transition:
      border-color var(--move),
      background var(--move);
  }
  .past i,
  .here i {
    border-color: var(--path);
  }
  .here i {
    background: var(--path);
  }
  .here .stop {
    color: var(--ink);
    font-weight: 550;
  }
  .sub {
    padding-left: 38px;
    color: var(--ink-4);
  }
  .sub[aria-current="true"] {
    color: var(--ink);
  }
  .mark {
    align-items: baseline;
    gap: 7px;
    padding-left: 38px;
    color: var(--ink-3);
    font-size: 12px;
  }
  .mark :global(svg) {
    flex: none;
    translate: 0 2px;
    color: var(--path);
  }
  .mark span {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
  }
</style>
