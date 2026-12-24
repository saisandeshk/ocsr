<script lang="ts">
  // A PDF in the workspace, in the browser's own reader. (Books and papers to study belong on the reading side.)
  import { enc } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  let { path, at }: { path: string; at: number } = $props();
</script>

<iframe src={`/api/workspaces/${desk.ws!.id}/file/${enc(path)}?raw=1&at=${at}`} title={path}></iframe>

<style>
  iframe {
    flex: 1;
    width: 100%;
    border: 0;
    background: var(--surface);
  }
</style>
