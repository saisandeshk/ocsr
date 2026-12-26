<script lang="ts">
  // Loads a component the first time it is needed. If that fails it says so, and tries again when the connection is back.
  import { untrack, type Component } from "svelte";
  import { link, on } from "../core/events.svelte";
  import { prepare, prepared } from "../core/registry";
  import Button from "./Button.svelte";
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

{#if View}<View {...props} />{:else if failed}<p class="faint" role="alert">
    This part did not load. {#if link.up}<Button size="s" onclick={() => location.reload()}>
        Reload the window
      </Button>{:else}It comes when the connection is back.{/if}
  </p>{/if}

<style>
  p {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 12px;
    padding: 16px;
  }
</style>
