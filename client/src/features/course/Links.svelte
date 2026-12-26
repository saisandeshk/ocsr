<script lang="ts">
  // What there is for a step of one's own: each link by its kind, those that are done with a check, and the one in front marked.
  import { Check, Circle } from "@lucide/svelte";
  import type { RouteLink } from "../../../../shared/types";
  import { mark } from "../../core/atlas.svelte";
  import { tip } from "../../ui/tip";
  import { isSeen, openStep, type Place } from "../route/route.svelte";
  import { siteOf } from "./course.svelte";
  import { long, looks } from "./kinds";
  let { place, front, most = 40 }: { place: Place; front?: RouteLink; most?: number } = $props();
  const links = $derived(place.at.links ?? []);
  let all = $state(false);
  const shown = $derived(all || links.length <= most + 1 ? links : links.slice(0, most));
  /** Two of a kind without a name of their own are told apart by where they lead. */
  const name = (l: RouteLink) => {
    if (l.title) return l.title;
    const same = links.filter((x) => x.kind === l.kind && !x.title);
    return same.length < 2 && l.kind !== "page"
      ? looks[l.kind].one
      : `${looks[l.kind].one} ${same.length > 1 ? same.indexOf(l) + 1 : ""}`.trim();
  };
  const about = (l: RouteLink) => `${looks[l.kind].one}${l.url ? `, ${siteOf(l.url)}` : ""}`;
</script>

<ul>
  {#each shown as l (l.key)}{const K = $derived(looks[l.kind]),
      seen = $derived(isSeen(l)),
      at = $derived(front?.key === l.key)}
    <li class={{ seen, at }}>
      <button
        class="open"
        aria-current={at || undefined}
        onclick={() => void openStep(place, l)}
        {@attach tip(about(l))}
      >
        <K.icon size={14} strokeWidth={1.75} aria-label={K.one} /><span class="cut">
          {name(l)}
        </span>{#if l.seconds}<small>
            {long(l.seconds)}
          </small>{/if}{#if seen && !at}<Check size={12} strokeWidth={2.25} aria-label="Done" />{/if}
      </button>{#if at && links.length > 1}<button
          class="did"
          aria-pressed={seen}
          aria-label={seen ? `Not done: ${name(l)}` : `Done: ${name(l)}`}
          onclick={() => mark(l.key, { read: !seen, ...(seen ? { done: false } : {}) })}
          {@attach tip(seen ? "Not done yet" : "Done with this")}
        >
          {#if seen}<Check size={12} strokeWidth={2.25} />{:else}<Circle size={12} strokeWidth={1.75} />{/if}
        </button>{/if}
    </li>{/each}
  {#if shown.length < links.length}<li>
      <button class="open" onclick={() => (all = true)}>{links.length - shown.length} more</button>
    </li>{/if}
</ul>

<style>
  ul {
    position: relative;
    display: flex;
    flex-wrap: wrap;
    gap: 2px 4px;
    min-width: 0;
  }
  li {
    display: flex;
    min-width: 0;
    max-width: min(100%, 340px);
    border-radius: var(--r-2);
  }
  button {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 26px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 450 12.5px/1.4 var(--sans);
  }
  .open {
    min-width: 0;
    padding: 0 8px;
  }
  .open :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  button:hover {
    background: var(--press);
    color: var(--ink);
  }
  small {
    flex: none;
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }
  .seen {
    color: var(--ink-4);
  }
  .seen .open > :global(svg:last-child),
  .did[aria-pressed="true"] {
    color: var(--path);
  }
  .at {
    background: var(--path-soft);
  }
  .at button {
    color: var(--ink);
  }
  .at .open :global(svg) {
    color: var(--path);
  }
  .did {
    flex: none;
    padding: 0 8px 0 4px;
  }
  .at .did:not([aria-pressed="true"]) {
    color: var(--ink-3);
  }
</style>
