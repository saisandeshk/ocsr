<script lang="ts">
  // The desk is open, but its machine is out of reach, and it will not come back by itself. One button for what there is to do.
  import Button from "../../ui/Button.svelte";
  import { helper, shell } from "../site/helper.svelte";
  const lost = $derived(helper.state?.lost);
</script>

<Button size="s" about={lost?.text} onclick={() => shell({ app: "retry" })}>
  {lost?.offer === "start" ? "Start your desk" : "Sign in again"}
</Button>
