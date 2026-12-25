<script lang="ts">
  // A color, a day, a time. The browser has what is needed to choose one.
  import type { View } from "./Control.svelte";
  import { color, hex, named, text } from "./face";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  type Parts = Record<"year" | "month" | "date" | "hours" | "minutes" | "seconds" | "milliseconds", number>;
  const how = $derived(kind === "DatePicker" ? "date" : kind === "Time" ? "time" : "datetime-local");
  const two = (n = 0, long = 2) => String(n).padStart(long, "0");
  /** ipywidgets counts months from 0, and tells a moment by the clock of Greenwich. */
  function shown(v: unknown): string {
    if (!v || typeof v !== "object") return "";
    let p = v as Parts;
    if (kind === "Datetime") {
      const d = new Date(Date.UTC(p.year, p.month, p.date, p.hours, p.minutes, p.seconds));
      p = { ...parts(d), seconds: d.getSeconds() };
    }
    const day = `${two(p.year, 4)}-${two((p.month ?? 0) + 1)}-${two(p.date)}`;
    const time = `${two(p.hours)}:${two(p.minutes)}${p.seconds ? ":" + two(p.seconds) : ""}`;
    return how === "date" ? day : how === "time" ? time : `${day}T${time}`;
  }
  const parts = (d: Date): Parts => ({
    year: d.getFullYear(),
    month: d.getMonth(),
    date: d.getDate(),
    hours: d.getHours(),
    minutes: d.getMinutes(),
    seconds: d.getSeconds(),
    milliseconds: 0,
  });
  function told(t: string): Partial<Parts> | null {
    if (!t) return null;
    const { year, month, date, ...time } = parts(new Date(how === "time" ? `2000-01-01T${t}` : how === "date" ? `${t}T00:00` : t)); // prettier-ignore
    if (how === "time") return time;
    if (how === "date") return { year, month, date };
    if (kind !== "Datetime") return { year, month, date, ...time };
    const u = new Date(year, month, date, time.hours, time.minutes, time.seconds);
    return {
      year: u.getUTCFullYear(),
      month: u.getUTCMonth(),
      date: u.getUTCDate(),
      hours: u.getUTCHours(),
      minutes: u.getUTCMinutes(),
      seconds: u.getUTCSeconds(),
      milliseconds: 0,
    };
  }
  const move = (value: unknown) => host.controls!.move(id, { value });
  const name = $derived(named(c, kind === "ColorPicker" ? "Color" : how === "time" ? "Time" : "Date"));
</script>

{#if kind === "ColorPicker"}<span class="color">
    <input
      type="color"
      value={hex(c.value)}
      disabled={off}
      aria-label={name}
      oninput={(e) => move(e.currentTarget.value)}
    />{#if !c.concise}<input
        class="field"
        value={text(c.value)}
        disabled={off}
        aria-label="{name}, its name or number"
        autocomplete="off"
        spellcheck="false"
        onkeydown={(e) => e.stopPropagation()}
        onchange={(e) => {
          const v = e.currentTarget.value.trim();
          if (color(v)) move(v);
          else e.currentTarget.value = text(c.value);
        }}
      />{/if}
  </span>
{:else}<input
    class="field when"
    type={how}
    value={shown(c.value)}
    min={shown(c.min) || undefined}
    max={shown(c.max) || undefined}
    step={how === "date" ? undefined : c.step === undefined ? 60 : Number(c.step) || "any"}
    disabled={off}
    aria-label={name}
    onchange={(e) => move(told(e.currentTarget.value))}
  />{/if}

<style>
  .color {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  [type="color"] {
    flex: none;
    width: 38px;
    height: 30px;
    padding: 3px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: none;
    transition: border-color var(--fast);
  }
  [type="color"]:hover:not(:disabled) {
    border-color: var(--line-3);
  }
  ::-webkit-color-swatch-wrapper {
    padding: 0;
  }
  ::-webkit-color-swatch {
    border: 0;
    border-radius: 3px;
  }
  .color .field {
    max-width: 130px;
    font: 400 12.5px/1.45 var(--mono);
  }
  .when {
    width: auto;
    min-width: 150px;
    font: 400 12.5px/1.45 var(--mono);
  }
</style>
