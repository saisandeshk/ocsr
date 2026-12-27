<script lang="ts">
  // How far one is in something with many parts: a ring that closes in the color of the line, and a full disc at its end.
  let { share, size = 18 }: { share: number; size?: number } = $props();
  const R = 6.6;
  const round = 2 * Math.PI * R;
  // The first lesson of two hundred is to be seen as well.
  const part = $derived(share <= 0 ? 0 : Math.max(0.04, Math.min(1, share)));
</script>

<svg width={size} height={size} viewBox="0 0 16 16" aria-hidden="true">
  {#if share >= 1}<circle cx="8" cy="8" r="7.500" fill="var(--path)" /><path
      d="M5 8.300 7.200 10.500 11.200 6"
      fill="none"
      stroke="var(--on-path)"
      stroke-width="1.900"
      stroke-linecap="round"
      stroke-linejoin="round"
    />{:else}<circle cx="8" cy="8" r={R} fill="none" stroke="var(--line-3)" stroke-width="2" />{#if part}<circle
        cx="8"
        cy="8"
        r={R}
        fill="none"
        stroke="var(--path)"
        stroke-width="2"
        stroke-linecap="round"
        stroke-dasharray="{part * round} {round}"
        transform="rotate(-90 8 8)"
      />{/if}{/if}
</svg>

<style>
  svg {
    flex: none;
  }
</style>
