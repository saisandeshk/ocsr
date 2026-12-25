<script lang="ts">
  // Everything that compilers, runs and language servers found, by file. The file in front comes first.
  import { CircleAlert, Info, TriangleAlert, Wrench } from "@lucide/svelte";
  import { langOf, langSign } from "../../../../shared/syntax";
  import type { Problem } from "../../../../shared/types";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { listed, problems } from "./problems.svelte";
  import { runner } from "./run.svelte";
  import { said } from "./words";
  let { active: _ }: { active: boolean } = $props();
  let box: HTMLElement;
  const files = $derived.by(() => {
    const by = new Map<string, Problem[]>();
    for (const p of problems.list) {
      const l = by.get(p.path);
      if (l) l.push(p);
      else by.set(p.path, [p]);
    }
    return [...by];
  });
  const icon = { error: CircleAlert, warning: TriangleAlert, info: Info, hint: Info };
  const pick = (p: Problem) => {
    problems.at = p;
    void ide.open(p.path, { line: p.line, column: p.column, focus: false });
  };
  $effect(() => {
    if (problems.at) box.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" });
  });
  function key(e: KeyboardEvent) {
    const d = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (!d) return;
    e.preventDefault();
    const all = [...box.querySelectorAll<HTMLElement>(".pick")];
    const i = all.indexOf(document.activeElement as HTMLElement);
    all[Math.max(0, Math.min(all.length - 1, i + d))]?.focus();
  }
</script>

{#snippet words(line: string)}{#each said(line) as [t, isCode]}{#if isCode}<code>
        {t}
      </code>{:else}{t}{/if}{/each}{/snippet}

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="problems" bind:this={box} onkeydown={key}>
  {#each files as [path, list] (path)}
    <h3>
      <span class="mark">{langSign[langOf(path)] || "·"}</span><span class="cut">
        {path.split("/").pop()}
      </span>{#if path.includes("/")}<small class="cut">{path.split("/").slice(0, -1).join("/")}</small>{/if}<span
        class="num"
      >
        {list.length}
      </span>
    </h3>
    {#each list as p}{const Icon = $derived(icon[p.severity])}{const [first, ...rest] = $derived(p.message.split("\n"))}
      <div class={["item", p.severity, { now: problems.at && listed(problems.at, p) }]}>
        <button class="pick" aria-current={!!problems.at && listed(problems.at, p)} onclick={() => pick(p)}>
          <Icon size={14} strokeWidth={1.9} aria-label={p.severity} /><span class="say">
            {@render words(first)}{#each rest as l}<small>{@render words(l.trim())}</small>{/each}
          </span><span class="from num">{p.code && /^[^_]{1,25}$/.test(p.code) ? p.code : p.source}</span><span
            class="num pos"
          >
            {p.line}:{p.column}
          </span>
        </button>
        {#each (p.notes || []).slice(0, 4) as n}{#if n.path && n.line}<button
              class="note"
              onclick={() => void ide.open(n.path!, { line: n.line, column: n.column, focus: false })}
            >
              <span class="why">{@render words(n.message)}</span><span class="num pos">
                {n.path === p.path ? "" : n.path.split("/").pop() + ":"}{n.line}
              </span>
            </button>{:else}<p class="note"><span>{@render words(n.message)}</span></p>{/if}{/each}
        {#each (p.fixes || []).slice(0, 2) as f}<div class="fix">
            <Button size="s" icon={Wrench} onclick={() => runner.fix(f).catch(fail)}>{f.title}</Button>
          </div>{/each}
      </div>
    {/each}
  {:else}<Blank>No problems. What compilers and language servers find is listed here.</Blank>{/each}
</div>

<style>
  .problems {
    height: 100%;
    overflow: auto;
    padding-bottom: 12px;
    container-type: inline-size;
  }
  h3 {
    position: sticky;
    top: 0;
    z-index: 1;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 30px;
    padding: 0 13px;
    background: var(--bg);
    font: var(--t-strong);
    letter-spacing: 0;
  }
  h3 small {
    font: 400 11.5px/1 var(--mono);
    color: var(--ink-4);
  }
  .mark {
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
  }
  h3 .num {
    margin-left: auto;
  }
  .item {
    position: relative;
  }
  .now::before {
    content: "";
    position: absolute;
    left: 0;
    top: 2px;
    bottom: 2px;
    width: 2px;
    background: var(--path);
  }
  .pick {
    display: grid;
    grid-template-columns: 14px minmax(0, 1fr) auto 52px;
    align-items: baseline;
    gap: 10px;
    width: 100%;
    padding: 4px 13px 4px 10px;
    line-height: 1.5;
    color: var(--ink-2);
  }
  .pick:hover,
  .now .pick {
    background: var(--hover);
    color: var(--ink);
  }
  .pick:focus-visible {
    outline-offset: -2px;
  }
  .pick :global(svg) {
    align-self: start;
    margin: 3px -5px 0 0;
    color: var(--ink-4);
  }
  .error .pick :global(svg) {
    color: var(--bad);
  }
  .warning .pick :global(svg) {
    color: var(--warn);
  }
  .info .pick :global(svg) {
    color: var(--info);
  }
  .say {
    overflow-wrap: anywhere;
  }
  .say small {
    display: block;
    color: var(--ink-3);
    font-size: 12px;
  }
  code {
    font: 500 0.93em/1.4 var(--mono);
    color: var(--ink);
  }
  :is(small, .note) code {
    font-weight: 400;
    color: var(--ink-2);
  }
  .pos {
    text-align: right;
  }
  .from {
    color: var(--ink-4);
  }
  .note {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    width: 100%;
    gap: 10px;
    padding: 2px 13px 2px 34px;
    color: var(--ink-3);
    font-size: 12.5px;
  }
  button.note:hover {
    background: var(--hover);
    color: var(--ink-2);
  }
  /* A compiler's reason may name a type as long as a page. */
  .why {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 5;
    line-clamp: 5;
    overflow: hidden;
    overflow-wrap: anywhere;
  }
  p.note {
    display: block;
  }
  .fix {
    padding: 3px 13px 7px 34px;
  }
  .fix :global(.b) {
    max-width: 100%;
    font-family: var(--sans);
    letter-spacing: 0;
    overflow: hidden;
  }

  @container (max-width: 460px) {
    .pick {
      grid-template-columns: 14px minmax(0, 1fr) 44px;
    }
    .from {
      display: none;
    }
  }
</style>
