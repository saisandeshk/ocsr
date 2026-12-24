<script lang="ts">
  import { Hand } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import Button from "../../ui/Button.svelte";
  import { asking } from "./ask.svelte";
</script>

{#if asking.using && desk.ws}<Button
    look="quiet"
    icon={Hand}
    label="Ask"
    keys="Alt+Q"
    pressed={asking.open}
    onclick={() => (asking.open ? asking.hide() : run("ask.open"))}
  />{/if}
