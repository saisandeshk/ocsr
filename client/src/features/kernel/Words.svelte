<script lang="ts">
  // A sentence about a call: words, names, and the bytes that went through.
  import type { Part } from "./say";
  let { parts }: { parts: Part[] } = $props();
</script>

{#each parts as p, i (i)}{#if typeof p === "string"}{p}{:else if "code" in p}<code>
      {p.code}
    </code>{:else if "pid" in p}<i>{p.pid}</i>{:else if "err" in p}<small>{p.err}</small>{:else}<q>
      {p.data}
    </q>{#if p.more}…{/if}{/if}{/each}

<style>
  code,
  q {
    font: 400 0.92em/1 var(--mono);
    letter-spacing: -0.01em;
    white-space: pre;
  }
  code {
    color: var(--ink);
    font-weight: 500;
  }
  q {
    color: var(--s-string);
    quotes: none;
  }
  i {
    color: var(--ink-4);
    font: 400 0.88em/1 var(--mono);
    letter-spacing: -0.02em;
  }
  small {
    margin-left: 7px;
    font: 400 0.8em/1 var(--mono);
    opacity: 0.8;
  }
</style>
