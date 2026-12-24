<script lang="ts">
  import type { Source } from "../../../../shared/types";
  let { source }: { source: Source; active: boolean } = $props();
</script>
<iframe src={source.url} title={source.title}></iframe>
<style> iframe { width: 100%; height: 100%; border: 0; background: #fff; }</style>
