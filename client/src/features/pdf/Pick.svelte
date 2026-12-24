<script lang="ts">
  // What you can do with the text you selected, or with a mark you clicked. It floats beside the text and scrolls with it.
  import { can } from "../../core/commands.svelte";
  import {
    Check,
    CodeXml,
    Copy,
    Hand,
    Highlighter,
    MessageCircleQuestionMark,
    MessageSquareText,
    NotebookPen,
    Trash2,
  } from "@lucide/svelte";
  import { tick, untrack } from "svelte";
  import Button from "../../ui/Button.svelte";
  import type { Reading } from "./reading.svelte";
  let {
    r,
    code,
    oncopy,
    onnotes,
    onask,
    oncode,
  }: {
    r: Reading;
    /** The selection looks like code. */ code: boolean;
    oncopy: () => Promise<void>;
    onnotes: () => void;
    onask: () => void;
    oncode: () => void;
  } = $props();
  const m = $derived(r.marks.find((x) => x.id === r.picked));
  const at = $derived(m ? ([m.from, m.to] as const) : r.range);
  let el = $state<HTMLElement>();
  let copied = $state(false);
  let spot = $state({ x: 0, y: 0 });
  let note = $state("");
  // Above the first line; under the last when there is no room; in sight in any case, by the end that was dragged.
  $effect(() => {
    if (!at || !el) return;
    void r.layout;
    const [a, b] = at;
    const first = r.rects(a[0], a, b)[0];
    const last = r.rects(b[0], a, b).at(-1);
    const p = r.box(a[0]);
    const q = r.box(b[0]);
    if (!p || !q) return;
    untrack(() => {
      const w = el!.offsetWidth;
      const h = el!.offsetHeight;
      const up = first ? p.y + first.y * p.h - h - 8 : -1;
      const low = last ? q.y + (last.y + last.h) * q.h + 8 : -1;
      const top = r.top + 6;
      const end = r.top + r.h - h - 6;
      const near = q.y + (last?.y ?? 1) * q.h < r.top + r.h || r.sel?.b === b; // the last line is in sight, or the hand is at it
      const under = !(up >= top && up <= end) && low >= top && near;
      const [line, page] = under ? [last, q] : [first, p];
      const x = line ? page.x + (line.x + line.w / 2) * page.w - w / 2 : r.left + r.w / 2 - w / 2;
      spot = {
        x: Math.max(r.left + 6, Math.min(r.left + r.w - w - 6, x)),
        y: Math.max(top, Math.min(end, under ? low : up)),
      };
    });
  });
  let from = "";
  $effect(() => {
    if (m?.id !== from) {
      from = m?.id || "";
      note = m?.note || "";
    }
  });
  const keep = () => {
    const x = r.marks.find((x) => x.id === from);
    const text = note.trim() || undefined;
    if (x && x.note !== text) r.save({ ...x, note: text });
  };
  export async function write() {
    await r.mark("mark", true);
    await tick();
    el?.querySelector("textarea")?.focus();
  }
  const grow = (t: HTMLTextAreaElement) => {
    t.style.height = "0";
    t.style.height = Math.min(180, t.scrollHeight + 1) + "px";
  };
</script>

{#if at}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    bind:this={el}
    class={["sheet pick", { wide: m }]}
    style:left={spot.x + "px"}
    style:top={spot.y + "px"}
    onmousedown={(e) => e.stopPropagation()}
    oncontextmenu={(e) => e.stopPropagation()}
    role="toolbar"
    tabindex="-1"
    aria-label={m ? "Your mark" : "Selected text"}
  >
    <div class="row">
      {#if m}
        <Button
          look="quiet"
          size="s"
          icon={Highlighter}
          label="Highlight"
          pressed={m.kind === "mark"}
          onclick={() => r.save({ ...m, kind: "mark" })}
        /><Button
          look="quiet"
          size="s"
          icon={MessageCircleQuestionMark}
          label="Question"
          pressed={m.kind === "question"}
          onclick={() => r.save({ ...m, kind: "question" })}
        />
      {:else}
        <Button
          look="quiet"
          size="s"
          icon={Highlighter}
          label="Highlight"
          keys="H"
          onclick={() => r.mark("mark")}
        /><Button
          look="quiet"
          size="s"
          icon={MessageCircleQuestionMark}
          label="Mark as a question"
          keys="Q"
          onclick={() => r.mark("question")}
        /><Button look="quiet" size="s" icon={MessageSquareText} label="Write a note" keys="N" onclick={write} />
      {/if}
      <span class="line"></span><Button
        look="quiet"
        size="s"
        icon={copied ? Check : Copy}
        label="Copy"
        keys={m ? "" : "Mod+C"}
        onclick={async () => {
          await oncopy();
          copied = true;
          setTimeout(() => (copied = false), 1200);
        }}
      />{#if can("ask.open")}<Button
          look="quiet"
          size="s"
          icon={Hand}
          label="Ask about it"
          keys="Alt+Q"
          onclick={onask}
        />{/if}<Button look="quiet" size="s" icon={NotebookPen} label="Add to notes" onclick={onnotes} />
      {#if code}<span class="line"></span><Button look="quiet" size="s" icon={CodeXml} onclick={oncode}>
          Open in the editor
        </Button>{/if}
      {#if m}<span class="push"></span><Button
          look="quiet"
          size="s"
          icon={Trash2}
          label="Remove"
          onclick={() => r.unmark(m)}
        />{/if}
    </div>
    {#if m}<textarea
        rows="1"
        placeholder="Write a note"
        aria-label="Note"
        bind:value={note}
        {@attach (t: HTMLTextAreaElement) => {
          void note;
          grow(t);
        }}
        onblur={keep}
        onkeydown={(e) => {
          if (e.key === "Escape" || (e.key === "Enter" && (e.ctrlKey || e.metaKey))) {
            e.preventDefault();
            e.stopPropagation();
            keep();
            r.picked = "";
            r.el?.focus({ preventScroll: true });
          }
        }}></textarea>{/if}
  </div>
{/if}

<style>
  .pick {
    position: absolute;
    z-index: 4;
    padding: 4px;
    border-radius: var(--r-3);
  }
  .wide {
    width: 268px;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 1px;
  }
  .line {
    width: 1px;
    height: 16px;
    margin: 0 4px;
    background: var(--line-2);
  }
  .push {
    flex: 1;
  }
  textarea {
    display: block;
    width: 100%;
    min-height: 34px;
    margin-top: 4px;
    padding: 7px 8px;
    border: 0;
    border-top: 1px solid var(--line-2);
    background: none;
    color: var(--ink);
    font: 400 13px/1.5 var(--sans);
    resize: none;
    outline: none;
    scrollbar-width: none;
  }
  textarea::placeholder {
    color: var(--ink-4);
  }
</style>
