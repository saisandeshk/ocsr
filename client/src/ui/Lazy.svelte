<script lang="ts">
  // Loads a component the first time it is needed. If that fails it says so, and tries again when the connection is back.
  import { untrack, type Component } from "svelte";
  import { link, on } from "../core/events.svelte";
  import { prepare, prepared } from "../core/registry";
  let { load, props = {} }: { load: () => Promise<{ default: Component<any> }>; props?: Record<string, any> } =
    $props();
  let View = $state.raw<Component<any> | undefined>(untrack(() => prepared(load)));
  let failed = $state(false);
  $effect(() => {
    let live = true;
    const get = () =>
      prepare(load).then(
        (c) => live && (View = c),
        (e) => {
          console.error(e);
          failed = true;
        },
      );
    void get();
    const off = on("reconnected", () => failed && get());
    return () => {
      live = false;
      off();
    };
  });
</script>

{#if View}<View {...props} />{:else if failed}<p class="faint" style="padding:16px">
    This part did not load. {link.up ? "Reload the window to try again." : "It comes when the connection is back."}
  </p>{/if}
