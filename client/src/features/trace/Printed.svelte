<script lang="ts">
  // What the program prints, all of it: what is still to come is faint, what this moment printed stands out. Text that
  // waits in the program's buffer for the end of its line is underlined with dots. A click on any of it goes to the line
  // that printed it.
  import { tip } from "../../ui/tip";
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
  const waits = (n: number) =>
    (void machine.version, machine.timeline?.held(n) ?? []).map((p) => ({ ...p, text: tidy(p.text) }));
  const held = $derived(waits(machine.last ? Infinity : step));
  const heldText = $derived(held.map((p) => p.text).join(""));
  /** It usually is what comes next on the screen. What is never sent, or sent after something else, stands there as well. */
  const extra = $derived(whole.startsWith(heldText, until) ? 0 : heldText.length);
  const shown = $derived(whole.slice(0, until) + heldText);
  const later = $derived(whole.slice(until + heldText.length - extra));
  const parts = $derived.by(() => {
    const old = Math.min(until, pieces.findLast((p) => p.step <= earlier)?.to ?? 0);
    const was =
      whole.slice(0, old) +
      waits(earlier)
        .map((p) => p.text)
        .join("");
    const fresh = shown.startsWith(was) ? was.length : old;
    const cuts = [0, Math.min(fresh, until), Math.max(fresh, until), shown.length];
    return cuts
      .slice(1)
      .map((to, k) => ({ text: shown.slice(cuts[k], to), now: cuts[k] >= fresh, held: cuts[k] >= until }))
      .filter((p) => p.text);
  });
  const lost = $derived(machine.last && machine.timeline?.ending ? heldText.length : 0);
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
    let end = until;
    const p =
      n >= until && n < until + extra
        ? held.find((x) => n < (end += x.text.length))
        : (pieces.find((x) => (n < until ? n : n - extra) < x.to) ?? pieces.at(-1));
    if (p) {
      machine.pause();
      machine.goStep(Math.max(0, p.by - 1));
    }
  }
</script>

<div class="printed" bind:this={box}>
  <h3 class="label">Output</h3>
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
  <pre bind:this={pre} onclick={go}>{#each parts as p, k (k)}<span
        class={{ now: p.now, held: p.held }}
        {@attach tip(
          !p.held ? "" : lost ? "Never sent to the screen" : "Waits in the program's buffer for the end of the line",
        )}>{p.text}</span
      >{/each}<span class="later">{later}</span></pre>
  {#if lost}<p>
      {lost === 1 ? "The last character" : `The last ${lost} characters`} never left the program's buffer, so a terminal does
      not show them. End the line with \n, or call fflush(stdout).
    </p>{/if}
</div>

<style>
  .printed {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: auto;
  }
  h3 {
    position: sticky;
    top: 0;
    flex: none;
    height: 28px;
    padding: 0 13px;
    background: var(--bg);
    line-height: 28px;
  }
  pre {
    flex: none;
    margin: 0;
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
  .held {
    text-decoration: underline dotted var(--ink-3);
    text-underline-offset: 3px;
  }
  .later {
    color: var(--ink-4);
  }
  p {
    margin: 0;
    padding: 0 13px 12px;
    color: var(--ink-3);
    font-size: 12px;
    line-height: 1.5;
  }
</style>
