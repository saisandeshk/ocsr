<script lang="ts">
  import { ChevronDown } from "@lucide/svelte";
  import type { How } from "../../../../shared/ask";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { asking } from "./ask.svelte";
  void asking.look();
  const who = $derived<[string, string][]>([
    ["", "Nobody"],
    ...(asking.who?.found ?? []).map((n): [string, string] => [n, n]),
    ...(asking.who?.own ? [["own", asking.who.own] as [string, string]] : []),
  ]);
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
    items={who.map(([v, l]) => ({ label: l, checked: asking.using === v, run: () => asking.choose({ using: v }) }))}
  >
    {#snippet button({ toggle, open })}<Button onclick={toggle} pressed={open} aria-haspopup="menu">
        {who.find(([v]) => v === asking.using)?.[1] ?? asking.using}<ChevronDown size={13} strokeWidth={1.75} />
      </Button>{/snippet}
  </Menu>
</div>
{#if asking.using && asking.using !== "own"}<div class="row">
    <span>How</span>
    <Choice
      label="How"
      value={asking.how}
      options={[
        { value: "quick", label: "Quick" },
        { value: "balanced", label: "Balanced" },
        { value: "thorough", label: "Thorough" },
      ]}
      onpick={(v: How) => asking.choose({ how: v })}
    />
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
