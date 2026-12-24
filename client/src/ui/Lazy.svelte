<script lang="ts">
  // Loads a component the first time it is needed and says so if that fails.
  import type { Component } from "svelte";
  let { load, props = {} }: { load: () => Promise<{ default: Component<any> }>; props?: Record<string, any> } = $props();
  let View = $state.raw<Component<any>>(), error = $state("");
  $effect(() => { let live = true; load().then((m) => live && (View = m.default), (e) => { console.error(e); live && (error = "This part did not load. Reload the window to try again."); }); return () => { live = false; }; });
</script>
{#if View}<View {...props} />{:else if error}<p class="faint" style="padding:16px">{error}</p>{/if}
