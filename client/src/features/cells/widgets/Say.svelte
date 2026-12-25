<script lang="ts">
  // A few words of a control. What stands between dollar signs is a formula, as in every notebook.
  import { esc } from "../../notes/icons";
  import { onMath, tex } from "../../notes/math";
  let { text }: { text: string } = $props();
  const FORMULA = /\$\$([^$]+)\$\$|\$([^$\n]+)\$|\\\((.+?)\\\)/g;
  let again = $state(0);
  const math = $derived(/\$[^$]+\$|\\\(.+\\\)/.test(text));
  $effect(() => {
    if (math) return onMath(() => again++);
  });
  const shown = $derived.by(() => {
    again;
    let at = 0;
    let out = "";
    for (const m of text.matchAll(FORMULA)) {
      out += esc(text.slice(at, m.index)) + tex(m[1] ?? m[2] ?? m[3], false);
      at = m.index + m[0].length;
    }
    return out + esc(text.slice(at));
  });
</script>

{#if math}{@html shown}{:else}{text}{/if}
