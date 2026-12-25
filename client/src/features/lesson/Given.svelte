<script lang="ts">
  // What a cell gave when its author ran it.
  import type { Doc, NotebookCell } from "../../../../shared/types";
  import Output from "../cells/Output.svelte";
  import type { Host } from "../cells/results";
  let { cell, doc }: { cell: NotebookCell; doc: Doc } = $props();
  const number = (id: string) => doc.notebook!.cells.find((c) => c.id === id)?.n;
  const host = $derived<Host>({
    from: { title: doc.title, ref: doc.ref, url: doc.notebook!.page },
    place: (c) =>
      c.cell === undefined
        ? null
        : { name: c.cell === cell.id ? "line" : `cell [${number(c.cell) ?? "…"}], line`, line: c.line ?? 1 },
  });
</script>

{#each cell.outputs ?? [] as o, i (i)}<Output {o} {host} />{/each}
