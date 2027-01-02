<script lang="ts">
  // On the front page: the one of today, in one line. When it has been found, the line says what it was.
  import { Bug } from "@lucide/svelte";
  import { langName } from "../../../../shared/syntax";
  import { hunts, openHunt } from "./hunts.svelte";
  import Said from "../../ui/Said.svelte";
  const t = $derived(hunts.today);
</script>

{#if t}<button class="entry" data-quick onclick={() => openHunt(t.hunt.id)}>
    <Bug size={16} strokeWidth={1.75} /><span class="cut">
      {#if t.says}<Said text={t.says} />{:else}<b>Find the mistake:</b> {t.hunt.title}{/if}
    </span><small>{t.says ? (t.hunt.state === "found" ? "Found" : "Shown") : langName[t.hunt.lang]}</small>
  </button>{/if}
