<script lang="ts">
  // What a cell printed again and again with other numbers, as a curve under it: "step 10 loss 2.31".
  import { charts, Lines } from "../../../../shared/curves";
  import Plot from "../run/Plot.svelte";
  let { lines, program }: { lines: string[]; program?: () => string } = $props();
  const all = $derived.by(() => {
    if (lines.length < 4) return [];
    const read = new Lines(program?.() ?? "");
    for (const l of lines) read.line(l);
    return charts(read.tables);
  });
</script>

{#each all.slice(0, 3) as c (c.title)}<div><Plot chart={c} /></div>{/each}

<style>
  div {
    max-width: 560px;
    margin: 10px 0 4px;
  }
</style>
