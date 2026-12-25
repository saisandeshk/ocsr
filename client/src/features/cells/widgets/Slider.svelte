<script lang="ts">
  // Sliders of every kind: whole numbers and fractions, powers, one of a few names; from here to there, too.
  import type { View } from "./Control.svelte";
  import { color, list, named, part, text } from "./face";
  import { clean, format, parsed } from "./format";
  import Rail from "./Rail.svelte";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name));
  const names = $derived(list(c._options_labels) as string[]);
  const pick = $derived(kind.startsWith("Selection"));
  const log = $derived(kind.startsWith("FloatLog"));
  const whole = $derived(kind.startsWith("Int"));
  const base = $derived(Number(c.base ?? 10));
  // What ipywidgets leaves out of a saved notebook is what it begins with.
  const min = $derived(pick ? 0 : Number(c.min ?? 0));
  const max = $derived(pick ? Math.max(0, names.length - 1) : Number(c.max ?? (log ? 4 : 100)));
  const step = $derived(pick ? 1 : Number(c.step ?? (whole ? 1 : 0.1)) || 0);
  const tall = $derived(c.orientation === "vertical");
  const how = $derived(text(c.readout_format) || (whole ? "d" : log ? ".3g" : ".2f"));
  /** Where the handles stand: a power stands where its exponent is. */
  const place = (v: unknown) => (log ? Math.log(Number(v)) / Math.log(base) : Number(v));
  const value = (x: number) => (log ? clean(base ** x) : whole ? Math.round(x) : x);
  const said = $derived([c[pick ? "index" : "value"] ?? (log ? 1 : 0)].flat().map(place));
  let held = $state.raw<number[] | null>(null);
  const at = $derived(held ?? said);
  const says = (x: number) => (pick ? (names[x] ?? "") : format(value(x), how));
  function move(to: number[], done: boolean) {
    // Some want to hear only where it ends.
    if (c.continuous_update === false && !done) return void (held = to);
    held = null;
    const out = pick ? to : to.map(value);
    host.controls!.move(id, { [pick ? "index" : "value"]: out.length > 1 ? out : out[0] });
  }
  function typed(i: number, box: HTMLInputElement) {
    const n = parsed(box.value, how);
    if (n !== undefined && box.value !== says(at[i])) {
      const [lo, hi] = [i ? at[0] : min, i || at.length < 2 ? max : at[1]];
      const x = Math.max(lo, Math.min(hi, place(n)));
      if (!Number.isNaN(x)) move(at.with(i, x), true); // prettier-ignore
    }
    box.value = says(at[i]);
  }
  const wide = $derived(
    pick
      ? Math.min(24, Math.max(...names.map((n) => n.length), 1))
      : Math.max(3, ...[min, max, ...said].map((x) => says(x).length)),
  );
  const about = $derived(named(c, "Slider"));
</script>

<div class={["slider", { tall }]}>
  <Rail
    {at}
    {min}
    {max}
    {step}
    {tall}
    {off}
    {says}
    color={color(part(host, c, "style").handle_color)}
    names={at.length > 1 ? [`${about}, from`, `${about}, to`] : [about]}
    onmove={move}
  />
  {#if c.readout !== false}<span class={["says", { pair: at.length > 1 }]} style:--wide={wide}>
      {#each at as x, i}{#if i}<i>–</i>{/if}{#if pick}<b class="cut">{says(x)}</b>{:else}<input
            value={says(x)}
            disabled={off}
            aria-label={at.length > 1 ? `${about}, ${i ? "to" : "from"}` : `${about}, the number`}
            autocomplete="off"
            spellcheck="false"
            inputmode="decimal"
            onfocus={(e) => e.currentTarget.select()}
            onchange={(e) => typed(i, e.currentTarget)}
            onkeydown={(e) => {
              e.stopPropagation();
              if (e.key === "Escape") e.currentTarget.value = says(x);
              if (e.key === "Enter" || e.key === "Escape") e.currentTarget.select();
              if (e.key === "Enter") typed(i, e.currentTarget);
            }}
          />{/if}{/each}
    </span>{/if}
</div>

<style>
  .slider {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
  }
  .tall {
    flex-direction: column;
    width: max-content;
  }
  .says {
    display: flex;
    flex: none;
    align-items: center;
    max-width: 50%;
    font: 400 12.5px/1 var(--mono);
    font-feature-settings: "tnum";
    letter-spacing: -0.01em;
    color: var(--ink);
  }
  .tall .says {
    max-width: none;
  }
  input {
    width: calc(var(--wide) * 1ch + 12px);
    height: 24px;
    padding: 0 5px;
    border: 1px solid transparent;
    border-radius: var(--r-1);
    background: none;
  }
  .pair {
    min-width: calc(var(--wide) * 2ch + 32px);
  }
  .pair input {
    width: auto;
    field-sizing: content;
  }
  .tall input {
    text-align: center;
  }
  input:hover:not(:disabled) {
    border-color: var(--line-2);
  }
  input:focus {
    border-color: var(--path-line);
    outline: none;
  }
  .says b {
    color: inherit;
    min-width: calc(var(--wide) * 1ch);
    padding: 0 5px;
    font-weight: inherit;
    line-height: 1.5;
  }
  i {
    color: var(--ink-4);
    font-style: normal;
  }
</style>
