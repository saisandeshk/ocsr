<script lang="ts">
  import type { Source } from "../../../../shared/types";
  import Paper from "./Paper.svelte";
  let { active }: { source: Source; active: boolean } = $props();
</script>

<Paper tab {active} />
