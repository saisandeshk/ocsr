<script lang="ts">
  import { NotebookPen } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { route } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import { notes } from "./notes.svelte";
</script>

{#if desk.ws}<Button
    look="quiet"
    icon={NotebookPen}
    label="Notes"
    keys="Mod+Shift+N"
    pressed={notes.showing}
    onclick={() => (notes.showing ? notes.leave() : run("notes.open"))}
  />
{:else}<Button
    look="quiet"
    icon={NotebookPen}
    label="All notes"
    keys="Alt+Shift+N"
    pressed={route.view === "notes"}
    onclick={() => run("notes.all")}
  />{/if}
