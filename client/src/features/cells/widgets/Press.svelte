<script lang="ts">
  // What is pressed or switched: a button, one that stays down, a switch, and the sign that says whether something is right.
  import { Check, X } from "@lucide/svelte";
  import Button from "../../../ui/Button.svelte";
  import type { View } from "./Control.svelte";
  import { color, named, onto, part, styleOf, text, tone } from "./face";
  import { iconOf } from "./icons";
  import Say from "./Say.svelte";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  const says = $derived(text(c.description));
  const icon = $derived(iconOf(text(c.icon)));
  const move = (value: boolean) => host.controls!.move(id, { value });
  const paint = $derived(kind === "Button" ? color(part(host, c, "style").button_color) : undefined);
  const looks = $derived(
    [
      paint ? `background:${paint};border-color:transparent;color:${onto(paint)}` : "",
      tone(c.button_style) ? `--tone:${tone(c.button_style)}` : "",
      styleOf(host, c),
    ]
      .filter(Boolean)
      .join(";"),
  );
</script>

{#if kind === "Checkbox"}<label class={["check", { off }]}>
    <input
      type="checkbox"
      class="switch"
      checked={!!c.value}
      disabled={off}
      aria-label={says ? undefined : named(c, "Switch")}
      onchange={(e) => move(e.currentTarget.checked)}
    />{#if says}<span style={styleOf(host, c)}><Say text={says} /></span>{/if}
  </label>
{:else if kind === "Valid"}<span class={["valid", { good: c.value }]}>
    {#if c.value}<Check size={16} aria-label="Valid" />{:else}<X size={16} aria-hidden="true" />{text(c.readout) ||
        "Invalid"}{/if}
  </span>
{:else}{const only = $derived(!says && !!icon)}<span class={["press", { toned: tone(c.button_style) }]}>
    <Button
      look={c.button_style === "primary" ? "solid" : "line"}
      {icon}
      label={only ? text(c.tooltip) || text(c.icon) : undefined}
      about={text(c.tooltip) || undefined}
      disabled={off}
      pressed={kind === "ToggleButton" ? !!c.value : undefined}
      style={looks}
      onclick={() => (kind === "ToggleButton" ? move(!c.value) : host.controls!.press(id))}
      children={only ? undefined : words}
    />
  </span>{/if}
{#snippet words()}<span class="cut"><Say text={says || text(c.icon) || "Button"} /></span>{/snippet}

<style>
  .check {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    min-height: 30px;
    color: var(--ink);
    font: 400 13px/1.4 var(--sans);
    overflow-wrap: anywhere;
  }
  .check input:disabled {
    opacity: 0.6;
  }
  .valid {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 30px;
    color: var(--bad);
  }
  .good {
    color: var(--ok);
  }
  .press {
    display: flex;
    width: fit-content;
    min-width: 0;
    max-width: 100%;
  }
  .press > :global(.b) {
    flex: 1 1 auto;
    min-width: 64px;
  }
  .press > :global(.b.only) {
    min-width: 0;
  }
  .toned > :global(.b) {
    border-color: color-mix(in srgb, var(--tone) 55%, transparent);
    background: color-mix(in srgb, var(--tone) 12%, transparent);
    color: color-mix(in srgb, var(--tone) 82%, var(--ink));
  }
  .toned > :global(.b:hover:not(:disabled)) {
    border-color: var(--tone);
    background: color-mix(in srgb, var(--tone) 20%, transparent);
  }
</style>
