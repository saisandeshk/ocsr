<script lang="ts">
  // Loads a component the first time it is needed and says so if that fails.
  import { untrack, type Component } from "svelte";
  import { prepare, prepared } from "../core/registry";
  let { load, props = {} }: { load: () => Promise<{ default: Component<any> }>; props?: Record<string, any> } =
    $props();
  let View = $state.raw<Component<any> | undefined>(untrack(() => prepared(load)));
  let error = $state("");
  $effect(() => {
    let live = true;
    prepare(load).then(
      (c) => live && (View = c),
      (e) => {
        console.error(e);
        live && (error = "This part did not load. Reload the window to try again.");
      },
    );
    return () => {
      live = false;
    };
  });
</script>

{#if View}<View {...props} />{:else if error}<p class="faint" style="padding:16px">{error}</p>{/if}
