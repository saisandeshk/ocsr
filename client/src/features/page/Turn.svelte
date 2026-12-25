<script lang="ts">
  // Beside Run, while the text of a file is shown that is also a page, a table or a picture: the way there.
  import { BookOpen } from "@lucide/svelte";
  import { ide } from "../../ide/ide.svelte";
  import { viewOf } from "../../ide/views";
  import Button from "../../ui/Button.svelte";
  import { turn } from "./index";
  const view = $derived(ide.active ? viewOf(ide.active) : null);
</script>

<Button
  look="quiet"
  icon={BookOpen}
  label="As it reads. With Ctrl, beside the text"
  keys="Mod+Shift+V"
  onclick={(e: MouseEvent) => turn(e.ctrlKey || e.metaKey)}
>
  {view?.name ?? "Show"}
</Button>
