<script lang="ts">
  // The desk is open, but its machine is out of reach, and it will not come back by itself. One button for what there is to do.
  import Button from "../../ui/Button.svelte";
  import { helper, shell } from "../site/helper.svelte";
  const lost = $derived(helper.state?.lost);
</script>

<Button size="s" about={lost?.text} onclick={() => shell({ app: "retry" })}>
  {{ start: "Start your desk", renew: "Bring your desk up to date", again: "Sign in again" }[lost?.offer ?? "again"]}
</Button>
