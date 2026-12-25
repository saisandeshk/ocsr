<script lang="ts">
  // Something to type in: words, lines, or a number.
  import type { View } from "./Control.svelte";
  import { list, named, styleOf, text } from "./face";
  import { clean, parsed } from "./format";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  const number = $derived(/^(Bounded)?(Int|Float)Text$/.test(kind));
  const whole = $derived(/Int/.test(kind));
  const min = $derived(/^Bounded/.test(kind) ? Number(c.min ?? 0) : -Infinity);
  const max = $derived(/^Bounded/.test(kind) ? Number(c.max ?? 100) : Infinity);
  // Words are told letter by letter, numbers when they are whole: ipywidgets' own ways, unless the author says otherwise.
  const soon = $derived(c.continuous_update === undefined ? !number : !!c.continuous_update);
  const value = $derived(number ? String(c.value ?? 0) : text(c.value));
  /** What stands there and was not told yet. */
  let own = $state<string | null>(null);
  let wrong = $state(false);
  const label = $derived(named(c, number ? "Number" : "Text"));
  const blank = $derived(text(c.placeholder).replace("\u200b", ""));
  const read = (t: string) => {
    const n = parsed(t);
    if (n === undefined) return undefined;
    return Math.max(min, Math.min(max, whole ? Math.round(n) : n));
  };
  function tell(t: string, done: boolean) {
    const v = number ? read(t) : t;
    wrong = number && v === undefined && done && !!t.trim();
    if (v === undefined) return void (done && !wrong && (own = null));
    if (done) own = null;
    if (v !== c.value) host.controls!.move(id, { value: v });
  }
  const type = (t: string) => {
    own = t;
    wrong = false;
    if (soon) tell(t, false);
  };
  function key(e: KeyboardEvent) {
    e.stopPropagation();
    const way = { ArrowUp: 1, ArrowDown: -1 }[e.key];
    if (number && way && !off) {
      e.preventDefault();
      const n = read(own ?? value) ?? 0;
      tell(String(clean(n + way * (Number(c.step ?? 1) || 1))), true);
    } else if (e.key === "Enter" && kind !== "Textarea" && !off) {
      if (own !== null) tell(own, true);
      if (!number) host.controls!.press(id, { event: "submit" });
    } else if (e.key === "Escape" && own !== null) {
      own = null;
      wrong = false;
    }
  }
</script>

{#if kind === "Textarea"}<textarea
    class="field"
    rows={Number(c.rows ?? 3)}
    value={own ?? value}
    disabled={off}
    placeholder={blank}
    aria-label={label}
    spellcheck="false"
    style={styleOf(host, c)}
    oninput={(e) => type(e.currentTarget.value)}
    onchange={(e) => tell(e.currentTarget.value, true)}
    onkeydown={key}></textarea>
{:else}<input
    class={["field", { number, wrong }]}
    type={kind === "Password" ? "password" : "text"}
    inputmode={number ? "decimal" : undefined}
    value={own ?? value}
    disabled={off}
    placeholder={blank}
    aria-label={label}
    aria-invalid={wrong || undefined}
    autocomplete="off"
    spellcheck="false"
    list={kind === "Combobox" ? `for-${id}` : undefined}
    style={styleOf(host, c)}
    oninput={(e) => type(e.currentTarget.value)}
    onchange={(e) => tell(e.currentTarget.value, true)}
    onkeydown={key}
  />{#if kind === "Combobox"}<datalist id="for-{id}">
      {#each list(c.options) as o}<option value={text(o)}></option>{/each}
    </datalist>{/if}{/if}

<style>
  .field {
    display: block;
    max-width: 320px;
  }
  .number {
    max-width: 160px;
    font: 400 12.5px/1.45 var(--mono);
    letter-spacing: -0.01em;
  }
  .wrong {
    border-color: var(--bad);
  }
  textarea.field {
    max-width: 520px;
    height: auto;
    min-height: 30px;
    padding: 6px 10px;
    resize: vertical;
  }
</style>
