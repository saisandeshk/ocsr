<script lang="ts">
  // On the front page, in one line. Whoever has never been here before knows nothing older, so for them there is nothing new.
  import { PackageOpen } from "@lucide/svelte";
  import { api } from "../../core/api";
  import { go } from "../../core/router.svelte";
  import { editions, news } from "./news.svelte";
  let old = $state(false);
  api.get<unknown[]>("/workspaces").then(
    (l) => (l.length ? (old = true) : news.seen()),
    () => {},
  );
  const { day, line } = editions[0];
</script>

{#if old}<button class="entry" data-quick onclick={() => go("/new")}>
    <PackageOpen size={16} strokeWidth={1.75} /><span class="cut">
      <b>New here:</b>
      {line}
    </span><small>{new Date(day).toLocaleDateString("en-GB", { day: "numeric", month: "long" })}</small>
  </button>{/if}
