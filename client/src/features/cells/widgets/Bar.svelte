<script lang="ts" module>
  import { partOf, type Control } from "../../../../../shared/cells";
  import type { Host } from "../results";
  import { list, text } from "./face";
  /** tqdm makes its bar out of three controls in a row: words, a bar, words. */
  export function barOf(host: Host, c: Control): [string, string, string] | undefined {
    if (c._model_name !== "HBoxModel") return undefined;
    const ids = list(c.children).map((x) => partOf(x) ?? "");
    const kinds = ids
      .map((x) => text(host.controls!.get(x)?._model_name).replace(/^(Int|Float)(?=Progress)/, ""))
      .join();
    return /^(HTML|Label)Model,ProgressModel,(HTML|Label)Model$/.test(kinds)
      ? (ids as [string, string, string])
      : undefined;
  }
</script>

<script lang="ts">
  // How far something is: a bar alone, or the line that tqdm says about a loop.
  import { color, named, part, tone } from "./face";
  let { id, host, words }: { id: string; host: Host; words?: [string, string] } = $props();
  const all = $derived(host.controls!);
  const c = $derived(all.get(id) ?? {});
  const [min, max, value] = $derived([Number(c.min ?? 0), Number(c.max ?? 100), Number(c.value ?? 0)]);
  const share = $derived(max > min ? Math.max(0, Math.min(1, (value - min) / (max - min))) : 0);
  /** tqdm does not know how many there will be. */
  const open = $derived(!!words && c.bar_style === "info" && max === 1);
  const paint = $derived(color(part(host, c, "style").bar_color) ?? tone(c.bar_style === "info" ? "" : c.bar_style));
  const plain = (x: string) => {
    const v = text(all.get(x)?.value);
    return (/[<&]/.test(v) ? new DOMParser().parseFromString(v, "text/html").body.textContent! : v)
      .replace(/\s+/g, " ")
      .trim();
  };
  const before = $derived(words ? plain(words[0]) : "");
  const after = $derived(words ? plain(words[1]) : "");
  const many = (n: string) => (/^\d{4,}$/.test(n) ? Number(n).toLocaleString("en") : n);
  /** "45/100 [00:03<00:07, 9.80it/s, loss=0.3]", taken apart. Whoever has a form of their own gets it back as it is. */
  const said = $derived.by(() => {
    const m =
      /^(\S+?)\/(\S+) \[([^,<\]]+)<([^,\]]+), ?([^,\]]+)(?:, (.*))?\]$/.exec(after) ??
      /^([\d.]+[kMGT]?)()\S* \[([^,<\]]+)(), ?([^,\]]+)(?:, (.*))?\]$/.exec(after);
    if (!m) return null;
    const [, n, total, gone, left, rate, more = ""] = m;
    const runs = left && left !== "?" && share < 1;
    return {
      done: total ? `${many(n)}/${many(total)}` : many(n),
      time: runs ? `${gone}, ${left} left` : gone,
      rate: rate.includes("?") ? "" : rate.replace(/(\d)([a-zA-Z])/, "$1 $2"),
      more,
    };
  });
  const name = $derived(before.replace(/:?\s*(\d+%)?$/, ""));
  const percent = $derived(/\d+%$/.exec(before)?.[0]);
</script>

{#snippet track()}<div
    class={["track", { open, tall: c.orientation === "vertical" }]}
    role="progressbar"
    aria-label={name || named(c, "Progress")}
    aria-valuemin={min}
    aria-valuemax={max}
    aria-valuenow={open ? undefined : value}
    aria-valuetext={words ? [before, after].filter(Boolean).join(", ") : undefined}
    style:--share={open ? 0.3 : share}
    style:--paint={paint}
  >
    <i></i>
  </div>{/snippet}

{#if words}<div class="line">
    {#if name}<span class="name">{name}</span>{/if}
    <span class="way">
      {@render track()}{#if percent}<b>{percent}</b>{/if}
    </span>
    {#if said}<span class="says">
        <span>{said.done}</span><span>{said.time}</span>{#if said.rate}<span>{said.rate}</span>{/if}
        {#if said.more}<span class="extra">{said.more}</span>{/if}
      </span>{:else if after}<span class="says"><span>{after}</span></span>{/if}
  </div>
{:else}{@render track()}{/if}

<style>
  .line {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 3px 12px;
    min-height: 26px;
    font: 400 12px/1.5 var(--mono);
    font-feature-settings: "tnum";
    letter-spacing: -0.01em;
    color: var(--ink-3);
  }
  .name {
    max-width: 38%;
    color: var(--ink);
    font: 500 13px/1.4 var(--sans);
    letter-spacing: 0;
    overflow-wrap: anywhere;
  }
  .way {
    display: flex;
    flex: 0 1 360px;
    align-items: center;
    gap: 8px;
    min-width: min(180px, 100%);
  }
  b {
    min-width: 4ch;
    color: var(--ink);
    font-weight: 500;
    text-align: right;
  }
  /* The words grow and shrink while it runs. The bar does not: they have the room beside it, or a line of their own. */
  .says {
    display: flex;
    flex: 1 1 0;
    flex-wrap: wrap;
    gap: 0 14px;
    overflow-wrap: anywhere;
  }
  @container (width < 800px) {
    .says {
      flex-basis: 100%;
    }
  }
  .extra {
    color: var(--ink-2);
  }
  .track {
    position: relative;
    flex: 1 1 140px;
    max-width: 420px;
    height: 5px;
    border-radius: 3px;
    background: var(--line-2);
    overflow: hidden;
  }
  i {
    position: absolute;
    inset: 0;
    border-radius: inherit;
    background: var(--paint, var(--path));
    transform-origin: 0 50%;
    translate: calc((var(--share) - 1) * 100%) 0;
    transition:
      translate var(--fast) linear,
      background var(--move);
  }
  .tall {
    flex: none;
    width: 5px;
    height: 120px;
  }
  .tall i {
    translate: 0 calc((1 - var(--share)) * 100%);
  }
  .open i {
    animation: seek 1.1s var(--ease) infinite alternate;
    inset: 0 70% 0 0;
    translate: 0;
  }
  @keyframes seek {
    to {
      translate: 233% 0;
    }
  }
</style>
