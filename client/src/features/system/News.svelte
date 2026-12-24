<script lang="ts">
  // One word in the bar, away from any work, when there is a newer version.
  import { run } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
</script>

<Button size="s" onclick={() => run("settings.open", "system")}>Update</Button>
