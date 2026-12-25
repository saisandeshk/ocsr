<script lang="ts">
  // One word in the bar when a new version of the app lies ready. It comes by itself with the next start; this is for now.
  import Button from "../../ui/Button.svelte";
  import { shell } from "../site/helper.svelte";
</script>

<Button
  size="s"
  about="The new version of the app is here. It opens again where you are."
  onclick={() => shell({ app: "renew" })}
>
  Restart the app
</Button>
