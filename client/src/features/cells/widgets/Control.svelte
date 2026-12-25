<script lang="ts" module>
  import type { Component } from "svelte";
  import type { Control } from "../../../../../shared/cells";
  import type { Host } from "../results";
  import Boxes from "./Boxes.svelte";
  import Entry from "./Entry.svelte";
  import Folds from "./Folds.svelte";
  import Media from "./Media.svelte";
  import Pick from "./Pick.svelte";
  import Player from "./Player.svelte";
  import Press from "./Press.svelte";
  import Sheet from "./Sheet.svelte";
  import Slider from "./Slider.svelte";
  import When from "./When.svelte";
  import Words from "./Words.svelte";
  /** What each kind of control is drawn with. `off`: it cannot be moved now. */
  export type View = { id: string; c: Control; host: Host; off: boolean };
  const whole: Record<string, Component<View>> = {
    Box: Boxes,
    VBox: Boxes,
    HBox: Boxes,
    GridBox: Boxes,
    Accordion: Folds,
    Tab: Folds,
    Stack: Folds,
    Output: Sheet,
    Image: Media,
    Audio: Media,
    Video: Media,
  };
  const rows: [RegExp, Component<View>][] = [
    [/Slider$/, Slider],
    [/^(Dropdown|RadioButtons|ToggleButtons|Select|SelectMultiple)$/, Pick],
    [/^(Text|Textarea|Password|Combobox|(Bounded)?(Int|Float)Text)$/, Entry],
    [/^(ColorPicker|DatePicker|Time|(Naive)?Datetime)$/, When],
    [/^(Button|ToggleButton|Checkbox|Valid)$/, Press],
    [/^(Label|HTML|HTMLMath)$/, Words],
    [/^Play$/, Player],
  ];
  /** They say their own name. */
  const alone = new Set(["Button", "ToggleButton", "Checkbox"]);
  const long = /Slider$|Progress$|Text|^(Dropdown|Select|Combobox|Password)/;
</script>

<script lang="ts">
  // One control of ipywidgets, by what it says it is.
  import Bar, { barOf } from "./Bar.svelte";
  import { layoutOf, sized, text } from "./face";
  import Say from "./Say.svelte";
  let { id, host }: { id: string; host: Host } = $props();
  const all = $derived(host.controls!);
  const c = $derived(all.get(id));
  const kind = $derived(text(c?._model_name).replace(/Model$/, ""));
  const ours = $derived(/^@jupyter-widgets\/|^$/.test(text(c?._model_module)));
  const off = $derived(!all.live || all.dead(id) || !!c?.disabled);
  const line = $derived(c && barOf(host, c));
  const Whole = $derived(ours ? whole[kind] : undefined);
  const Row = $derived(ours ? rows.find(([k]) => k.test(kind))?.[1] : undefined);
  const name = $derived(alone.has(kind) ? "" : text(c?.description));
  // The names their packages have in Python.
  const packages: Record<string, string> = { "jupyter-matplotlib": "ipympl", "jupyter-leaflet": "ipyleaflet" };
  const from = $derived(text(c?._model_module).replace(/^@[^/]+\//, ""));
</script>

{#if !c}<!-- It was closed, or was not kept with the notebook. -->
{:else if line}<div class="row bar" style={layoutOf(host, c).replace(/(display|flex-flow|width):[^;]*;?/g, "")}>
    <Bar id={line[1]} {host} words={[line[0], line[2]]} />
  </div>
{:else if Whole}<Whole {id} {c} {host} {off} />
{:else if Row || (ours && /Progress$/.test(kind))}<div
    class={[
      "row",
      {
        named: name,
        long: long.test(kind) && c.orientation !== "vertical",
        high: /^(Textarea|RadioButtons|ToggleButtons|Select|SelectMultiple)$/.test(kind),
        tall: c.orientation === "vertical" && /Slider|Progress/.test(kind),
        sized: sized(host, c),
        inset: kind === "Checkbox" && c.indent !== false,
        waits: all.waits.includes(id),
      },
    ]}
    style={layoutOf(host, c)}
  >
    {#if name}<span class="name"><Say text={name} /></span>{/if}
    <div class="body">
      {#if Row}<Row {id} {c} {host} {off} />{:else}<Bar {id} {host} />{/if}
    </div>
  </div>
{:else}<p>
    {kind === "Any" ? "A control" : text(c._view_name).replace(/View$/, "") || kind || "A control"}{from && !ours
      ? ` comes from ${packages[from] ?? from}`
      : " is a rare control"}. It cannot be drawn here.
  </p>{/if}

<style>
  .row {
    display: grid;
    grid-template-columns: fit-content(38%) minmax(0, 1fr);
    align-items: center;
    min-width: 0;
    min-height: 30px;
    max-width: 100%;
  }
  .bar {
    container-type: inline-size;
    grid-template-columns: minmax(0, 1fr);
    min-height: 26px;
  }
  .name {
    padding-right: 12px;
    color: var(--ink-2);
    font: 400 13px/1.35 var(--sans);
    overflow-wrap: anywhere;
  }
  .body {
    grid-column: 1 / -1;
    min-width: 0;
  }
  .named > .body {
    grid-column: 2;
  }
  .high {
    align-items: start;
  }
  .high > .name {
    padding-top: 6px;
  }
  /* Names stand in the column that the box has for them. */
  :global(.V:not(.free)) > .row:not(.sized) {
    grid-template-columns: subgrid;
  }
  :global(.V:not(.free)) > .inset > .body {
    grid-column: 2;
  }
  .sized {
    --rail: none;
    grid-template-columns: auto minmax(0, 1fr);
  }
  .sized > .body > :global(:is(.field, .menu)),
  .sized > .body > :global(.menu > .field),
  .sized > .body > :global(.press) {
    width: 100%;
    max-width: none;
  }
  .row.tall {
    display: flex;
    flex-direction: column;
    justify-self: start;
    align-self: start;
    gap: 4px;
  }
  .tall > .name {
    padding: 0;
  }
  /* It was moved while something else runs: its turn comes. */
  .waits {
    --path: var(--ink-4);
  }
  p {
    padding: 4px 0;
    color: var(--ink-4);
    font: 400 13px/1.45 var(--sans);
  }
</style>
