<script lang="ts">
  import { ChevronDown } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { asking, HOW } from "./ask.svelte";
  void asking.look();
  const who = $derived([{ value: "", label: "Nobody" }, ...asking.people]);
</script>

<p class="about">
  Select something, press <kbd>Alt+Q</kbd> and ask. The question goes to Claude through the command you choose, together with
  what the row above the question names, and counts toward the plan that command is signed in to. Nothing is sent before you
  ask.
</p>
<div class="row">
  <span>Who answers</span>
  <Menu
    align="end"
    width={200}
    items={who.map((p) => ({
      label: p.label,
      note: asking.spent[p.value],
      checked: asking.using === p.value,
      run: () => asking.choose({ using: p.value }),
    }))}
  >
    {#snippet button({ toggle, open })}<Button onclick={toggle} pressed={open}>
        {asking.using ? asking.name(asking.using) : "Nobody"}<ChevronDown size={13} strokeWidth={1.75} />
      </Button>{/snippet}
  </Menu>
</div>
{#if asking.using && asking.using !== "own"}<div class="row">
    <span>How</span>
    <Choice label="How" value={asking.how} options={HOW} onpick={(v) => asking.choose({ how: v })} />
  </div>{/if}
{#if asking.who && who.length === 1}<p class="about">
    There is no <code>claude</code> command on this machine. Another program can answer as well: name it as
    <code>ask.command</code> in config.json. It reads the question and writes the answer.
  </p>{/if}

<style>
  .about {
    padding: 4px 0 12px;
    color: var(--ink-3);
    font: var(--t-ui);
    line-height: 1.55;
  }
  .about code {
    font: 500 11.5px/1 var(--mono);
    color: var(--ink-2);
  }
</style>
