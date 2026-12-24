<script lang="ts">
  // A station as it is drawn everywhere outside the map: a ring, a ring with a dot (underway), a full disc (known), a fading one.
  import type { State } from "../../../../shared/progress";
  let {
    state = "new",
    size = 14,
    path,
    ground = "var(--bg)",
  }: {
    state?: State;
    size?: number;
    path?: string;
    /** What lies behind it, so a line passing under it stops at its edge. */ ground?: string;
  } = $props();
</script>

<svg data-path={path} width={size} height={size} viewBox="0 0 16 16" aria-hidden="true">
  {#if state === "known"}<circle cx="8" cy="8" r="7" fill="var(--path)" />{#if size >= 13}<path
        d="M5 8.300 7.200 10.500 11.200 6"
        fill="none"
        stroke={ground}
        stroke-width="1.900"
        stroke-linecap="round"
        stroke-linejoin="round"
      />{/if}
  {:else}<circle
      cx="8"
      cy="8"
      r="5.900"
      fill={ground}
      stroke="var(--path)"
      stroke-width="2.200"
      stroke-dasharray={state === "fading" ? "2.600 2.030" : undefined}
    />{#if state === "underway"}<circle
        cx="8"
        cy="8"
        r="2.700"
        fill="var(--path)"
      />{:else if state === "fading"}<circle cx="8" cy="8" r="5" fill="var(--path)" opacity=".34" />{/if}{/if}
</svg>

<style>
  svg {
    flex: none;
    display: block;
    overflow: visible;
  }
</style>
