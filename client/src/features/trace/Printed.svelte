<script lang="ts">
  // What the program prints, all of it: what is still to come is faint, what this moment printed stands out. A click on
  // any of it goes to the line that printed it.
  import { machine } from "./machine.svelte";
  let box = $state<HTMLElement>();
  let pre = $state<HTMLElement>();
  const tidy = (s: string) => s.replace(/\x1b\[[\d;?]*[a-zA-Z]|\x1b\][^\x07]*\x07/g, "").replace(/\r\n?/g, "\n");
  const pieces = $derived.by(() => {
    void machine.version;
    let at = 0;
    return (machine.timeline?.printedBefore(Infinity) ?? []).map((o) => {
      const text = tidy(o.text);
      const p = { ...o, text, from: at, to: at + text.length };
      at = p.to;
      return p;
    });
  });
  const whole = $derived(
    pieces
      .map((p) => p.text)
      .join("")
      .slice(0, 300_000),
  );
  const step = $derived(machine.now?.step ?? 0);
  const earlier = $derived(machine.timeline && machine.at > 0 ? machine.timeline.stops[machine.at - 1] : -1);
  const until = $derived(machine.last ? whole.length : (pieces.findLast((p) => p.step <= step)?.to ?? 0));
  const before = $derived(Math.min(until, pieces.findLast((p) => p.step <= earlier)?.to ?? 0));
  $effect(() => {
    void until;
    const mark = pre?.querySelector(".now, .later");
    if (!box || !mark) return;
    const y = (mark as HTMLElement).offsetTop;
    if (y < box.scrollTop + 10 || y > box.scrollTop + box.clientHeight - 30) box.scrollTop = y - box.clientHeight * 0.6;
  });
  function go(e: MouseEvent) {
    if (getSelection()?.toString()) return;
    const at = document.caretPositionFromPoint?.(e.clientX, e.clientY);
    if (!at || !pre) return;
    const r = document.createRange();
    r.setStart(pre, 0);
    r.setEnd(at.offsetNode, at.offset);
    const n = r.toString().length;
    const p = pieces.find((x) => n >= x.from && n < x.to) ?? pieces.at(-1);
    if (p) {
      machine.pause();
      machine.goStep(Math.max(0, p.step - 1));
    }
  }
</script>

<div class="printed" bind:this={box}>
  <h3>Output</h3>
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
  <pre bind:this={pre} onclick={go}><span>{whole.slice(0, before)}</span><span class="now"
      >{whole.slice(before, until)}</span
    ><span class="later">{whole.slice(until)}</span></pre>
</div>

<style>
  .printed {
    position: relative;
    height: 100%;
    overflow: auto;
  }
  h3 {
    position: sticky;
    top: 0;
    height: 28px;
    padding: 0 13px;
    background: var(--bg);
    color: var(--ink-3);
    font: var(--t-label);
    line-height: 28px;
    letter-spacing: 0.04em;
  }
  pre {
    min-height: calc(100% - 40px);
    padding: 1px 13px 12px;
    color: var(--ink-2);
    font: 400 12px/1.55 var(--mono);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    cursor: pointer;
  }
  .now {
    border-radius: 2px;
    background: var(--path-mid);
    color: var(--ink);
  }
  .later {
    color: var(--ink-4);
    opacity: 0.55;
  }
</style>
