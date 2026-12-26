<script lang="ts">
  // What one can do with a route of one's own: see the page it comes from, look there for what is new, change it, delete it.
  import { ArrowUpRight, Ellipsis, PenLine, RotateCw, SquarePlay, Trash2 } from "@lucide/svelte";
  import type { Route } from "../../../../shared/types";
  import { openLink } from "../../core/desk.svelte";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { again, listOf, remove } from "./course.svelte";
  import { addRecordings } from "./Recordings.svelte";
  let { route: r }: { route: Route } = $props();
  const url = $derived(r.own!.url);
  let sure = $state(false);
  const items = (): Item[] => [
    { label: "Change the route", icon: PenLine, run: () => go("/follow/" + r.id) },
    ...(listOf(url ?? "") ? [] : [{ label: "Add recordings", icon: SquarePlay, run: () => addRecordings(r) }]),
    ...(url
      ? ([
          { label: "Look again for what is new", icon: RotateCw, run: () => void again(r) },
          { label: "Open the page of the course", icon: ArrowUpRight, run: () => void openLink(url).catch(fail) },
        ] as Item[])
      : []),
    "line",
    { label: "Delete the route", icon: Trash2, danger: true, run: () => (sure = true) },
  ];
</script>

<Menu {items} width={236}>
  {#snippet button({ toggle })}<Button look="quiet" size="l" icon={Ellipsis} label="More" onclick={toggle} />{/snippet}
</Menu>
<Dialog bind:open={sure} title="Delete {r.title}">
  <p>The route goes to the trash. Its workspace stays, with your files and notes, and what you have done stays done.</p>
  {#snippet footer()}<Button look="quiet" onclick={() => (sure = false)}>Keep it</Button><Button
      look="solid"
      onclick={() => {
        sure = false;
        void remove(r).catch(fail);
      }}
    >
      Delete the route
    </Button>{/snippet}
</Dialog>

<style>
  p {
    color: var(--ink-2);
    font: 400 14px/1.6 var(--sans);
  }
</style>
