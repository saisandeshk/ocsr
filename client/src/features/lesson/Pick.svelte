<script lang="ts">
  // What you can do with the words you selected, or with a mark you clicked. The same tools as in a book.
  import { emit } from "../../core/events.svelte";
  import {
    Check,
    Copy,
    GalleryVerticalEnd,
    Hand,
    Highlighter,
    MessageCircleQuestionMark,
    MessageSquareText,
    NotebookPen,
    Search,
    Trash2,
  } from "@lucide/svelte";
  import { can, run } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
  import type { LessonMark, Marks } from "./marks.svelte";
  let {
    marks,
    range,
    box,
    view,
    onmark,
    onnote,
    oncard,
    ondone,
  }: {
    marks: Marks;
    range: Range | null;
    /** The page the marks scroll with. */ box: HTMLElement;
    view: HTMLElement;
    onmark: (k: "mark" | "question") => Promise<LessonMark | undefined>;
    onnote: (text: string, note?: string) => void;
    /** The place a card is made at. */ oncard: () => string;
    ondone: () => void;
  } = $props();
  const m = $derived(marks.list.find((x) => x.id === marks.picked));
  let el = $state<HTMLElement>();
  let copied = $state(false);
  let note = $state("");
  let spot = $state({ x: 0, y: -999 });
  $effect(() => {
    const r = m ? marks.range(m.id) : range;
    if (!r || !el) return;
    const all = r.getClientRects();
    const a = all[0];
    const z = all[all.length - 1];
    const b = box.getBoundingClientRect();
    const v = view.getBoundingClientRect();
    if (!a) return;
    const w = el.offsetWidth;
    const h = el.offsetHeight;
    const up = a.top - h - 8;
    const low = z.bottom + 8;
    const y = up > v.top + 40 ? up : low + h < v.bottom ? low : v.top + 48;
    spot = {
      x: Math.max(8, Math.min(b.width - w - 8, a.left + Math.min(a.width, 320) / 2 - w / 2 - b.left)),
      y: y - b.top,
    };
  });
  let from = "";
  $effect(() => {
    if (m?.id !== from) {
      from = m?.id ?? "";
      note = m?.note ?? "";
    }
  });
  const keep = () => {
    const x = marks.list.find((y) => y.id === from);
    const t = note.trim() || undefined;
    if (x && x.note !== t) void marks.save({ ...x, note: t });
  };
  const text = () => m?.text ?? range?.toString() ?? "";
  const grow = (t: HTMLTextAreaElement) => {
    t.style.height = "0";
    t.style.height = Math.min(180, t.scrollHeight + 1) + "px";
  };
  export async function write() {
    const made = m ?? (await onmark("mark"));
    if (made) {
      marks.picked = made.id;
      requestAnimationFrame(() => el?.querySelector("textarea")?.focus());
    }
  }
</script>

{#if m || range}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    bind:this={el}
    class={["sheet pick", { wide: m }]}
    style:left={spot.x + "px"}
    style:top={spot.y + "px"}
    onmousedown={(e) => {
      if (!(e.target as HTMLElement).closest("textarea")) e.preventDefault();
      e.stopPropagation();
    }}
    role="toolbar"
    tabindex="-1"
    aria-label={m ? "Your mark" : "Selected text"}
  >
    <div class="row">
      {#if m}<Button
          look="quiet"
          size="s"
          icon={Highlighter}
          label="Highlight"
          pressed={m.kind === "mark"}
          onclick={() => marks.save({ ...m, kind: "mark" })}
        /><Button
          look="quiet"
          size="s"
          icon={MessageCircleQuestionMark}
          label="Question"
          pressed={m.kind === "question"}
          onclick={() => marks.save({ ...m, kind: "question" })}
        />
      {:else}<Button
          look="quiet"
          size="s"
          icon={Highlighter}
          label="Highlight"
          keys="H"
          onclick={() => onmark("mark")}
        /><Button
          look="quiet"
          size="s"
          icon={MessageCircleQuestionMark}
          label="Mark as a question"
          keys="Q"
          onclick={() => onmark("question")}
        /><Button look="quiet" size="s" icon={MessageSquareText} label="Write a note" keys="N" onclick={write} />{/if}
      <span class="line"></span><Button
        look="quiet"
        size="s"
        icon={copied ? Check : Copy}
        label="Copy"
        keys={m ? "" : "Mod+C"}
        onclick={async () => {
          if (m) await navigator.clipboard.writeText(m.text);
          else document.execCommand("copy");
          copied = true;
          setTimeout(() => (copied = false), 1200);
        }}
      />{#if can("ask.open")}<Button
          look="quiet"
          size="s"
          icon={Hand}
          label="Ask about it"
          keys="Alt+Q"
          onclick={() => {
            emit("ask", { part: { kind: "passage", title: "the selected words", text: text() } });
            ondone();
          }}
        />{/if}<Button
        look="quiet"
        size="s"
        icon={NotebookPen}
        label="Add to notes"
        keys="Mod+Shift+C"
        onclick={() => {
          onnote(text(), m?.note);
          ondone();
        }}
      />
      <Button
        look="quiet"
        size="s"
        icon={GalleryVerticalEnd}
        label="Make a card of it"
        keys="Alt+C"
        onclick={() => {
          void run("review.make", { front: "", back: text().trim(), ref: oncard() });
          ondone();
        }}
      />
      <Button
        look="quiet"
        size="s"
        icon={Search}
        label="Find this in your library"
        onclick={() => {
          void run("palette.open", text().trim().replace(/\s+/g, " ").slice(0, 80));
          ondone();
        }}
      />
      {#if m}<span class="push"></span><Button
          look="quiet"
          size="s"
          icon={Trash2}
          label="Remove"
          onclick={() => marks.remove(m)}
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
            marks.picked = "";
          }
        }}></textarea>{/if}
  </div>
{/if}

<style>
  .pick {
    position: absolute;
    z-index: 5;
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
