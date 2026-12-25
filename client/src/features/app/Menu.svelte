<script lang="ts">
  // The menu of the right button, in a site and wherever the desk has none of its own. The app says what there is and does it.
  import type { FromHelper } from "../../../../shared/helper";
  import { on } from "../../core/events.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { shell, site } from "../site/helper.svelte";
  let menu: Menu;
  let now = $state.raw<Extract<FromHelper, { on: "menu" }> | null>(null);
  const items = (): Item[] =>
    (now?.lines ?? []).map((l) =>
      l === "line"
        ? l
        : {
            label: l.label,
            keys: l.keys,
            disabled: l.off,
            // Once the focus is back where the menu was asked for: that is where it cuts and pastes.
            run: () => setTimeout(() => shell({ app: "pick", n: l.n }), 60),
          },
    );
  $effect(() =>
    on("app-menu", (m) => {
      now = m;
      menu.openAt(m.x, m.y);
    }),
  );
</script>

<div
  ontogglecapture={(e) => {
    if (e.newState === "closed" && now?.site) site.focus(now.site);
  }}
>
  <Menu bind:this={menu} {items} width={250} />
</div>
