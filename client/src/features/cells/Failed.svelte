<script lang="ts">
  // What went wrong: the last thing first, with the way there. Calls inside libraries wait behind a line.
  import { CirclePlus, MessageCircleQuestionMark } from "@lucide/svelte";
  import type { Call, Failure, Wrong } from "../../../../shared/cells";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { former } from "../run/former";
  import { code } from "../run/words";
  import Printed from "./Printed.svelte";
  import type { Host } from "./results";
  let { o, host }: { o: Failure; host: Host } = $props();
  let open = $state<Record<string, boolean>>({});
  let adding = $state("");
  /** What became of something the library no longer has. */
  const instead = $derived(
    o.wrong[0] ? former(`${o.wrong[0].name}: ${o.wrong[0].text}`, o.wrong[0].calls.at(-1)?.text) : null,
  );
  const link = {
    cause: "It was raised because of this:",
    during: "It happened while this was being handled:",
    part: "One of them:",
  };
  type Row = Call | { hidden: Call[]; key: string };
  /** The owner's calls, and between them how many of others there were. */
  function rows(w: Wrong, i: number): Row[] {
    const out: Row[] = [];
    for (const [j, c] of w.calls.entries()) {
      if (c.own) out.push(c);
      else {
        const last = out.at(-1);
        if (last && "hidden" in last) last.hidden.push(c);
        else out.push({ hidden: [c], key: `${i}-${j}` });
      }
    }
    return out;
  }
  const where = (c: Call) => {
    const at = host.place?.(c);
    return `${c.cell === undefined ? c.path?.split("/").pop() : (at?.name ?? "a cell that is gone")} ${at?.line ?? c.line ?? ""}`;
  };
  const libraries = (calls: Call[]) => {
    const all = new Set(
      calls.map((c) => /^(?:.*site-packages\/)?([^/<]+?)(?:\.py)?(?:\/|$)/.exec(c.path ?? "")?.[1] ?? "Python"),
    );
    return all.size > 2 ? `${all.size} libraries` : [...all].join(" and ");
  };
  async function add(module: string) {
    adding = module;
    await host.add!(module).catch(fail);
    adding = "";
  }
</script>

{#snippet call(c: Call)}{const at = $derived(host.place?.(c))}
  <li>
    <button disabled={!host.open || (!at && !c.path)} onclick={() => host.open!(c)}>
      <b class="cut">{where(c)}</b>{#if c.text}<code class="cut">
          {#if c.from === undefined}{c.text.trim()}{:else}{c.text.slice(0, c.from).trimStart()}<u>
              {c.text.slice(c.from, c.to)}
            </u>{c.text.slice(c.to)}{/if}
        </code>{/if}{#if c.name && c.name !== "<module>"}<small class="cut">in {c.name}</small>{/if}
    </button>{#if c.again}<p>and {c.again.toLocaleString("en")} times more</p>{/if}{#if c.skipped}<p>
        {c.skipped.toLocaleString("en")} calls left out
      </p>{/if}
  </li>{/snippet}

<div class="wrong">
  {#each o.wrong as w, i}
    {#if w.link}<p class="link">{link[w.link]}</p>{/if}
    <p class={["what", { plain: !w.name }]}>
      {#if w.name}<b>{w.name}</b>{" "}{/if}<span>{w.text}</span>
    </p>
    {#if i === 0 && instead}<p class="now">
        {#each code(instead) as [t, isCode]}{#if isCode}<code>{t}</code>{:else}{t}{/if}{/each}
      </p>{/if}
    {#if w.missing && w.offer && host.add}<p class="act">
        <Button
          look="line"
          size="s"
          icon={CirclePlus}
          busy={adding === w.missing}
          disabled={!!adding}
          onclick={() => add(w.missing!)}
        >
          {adding === w.missing ? `Adding ${w.missing}` : `Add ${w.missing}`}
        </Button>
      </p>{:else if w.missing && host.write && !instead}<p class="act">
        <Button
          look="line"
          size="s"
          icon={CirclePlus}
          about="The desk does not know this one: see whether it is the name of its package, then run the cell"
          onclick={() => host.write!(`%pip install ${w.missing}`)}
        >
          Write %pip install {w.missing}
        </Button>
      </p>{/if}
    {#if w.calls.length}<ol>
        {#each rows(w, i) as r}{#if !("hidden" in r)}{@render call(
              r,
            )}{:else if open[r.key]}{#each r.hidden as c}{@render call(c)}{/each}{:else}<li>
              <button class="hidden" onclick={() => (open[r.key] = true)}>
                {r.hidden.length === 1 ? "1 call" : `${r.hidden.length} calls`} in {libraries(r.hidden)}
              </button>
            </li>{/if}{/each}
      </ol>{/if}
  {/each}
  {#if !o.wrong.length && o.text}<Printed o={{ t: "text", lines: o.text.split("\n") }} />{/if}
  {#if host.ask && o.wrong[0]?.name}<p class="act">
      <Button look="quiet" size="s" icon={MessageCircleQuestionMark} onclick={host.ask}>What went wrong?</Button>
    </p>{/if}
</div>

<style>
  .wrong {
    padding: 2px 0 3px;
    font: 400 13px/1.5 var(--sans);
    color: var(--ink-2);
  }
  .what {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    max-height: 320px;
    overflow-y: auto;
    color: var(--ink);
  }
  .what b {
    color: var(--bad);
    font: 600 12.5px/1.5 var(--mono);
    letter-spacing: -0.01em;
  }
  .plain {
    color: var(--ink-2);
  }
  .now {
    margin-top: 3px;
    color: var(--ink);
  }
  .now code {
    padding: 2px 5px;
    border-radius: 4px;
    background: var(--press);
    color: var(--ink);
    font: 500 12px/1 var(--mono);
    white-space: normal;
  }
  .link {
    margin: 10px 0 4px;
    color: var(--ink-4);
    font-size: 12px;
  }
  .act {
    margin: 6px 0 2px -8px;
  }
  .act:has(:global(.line)) {
    margin-left: 0;
  }
  ol {
    margin-top: 6px;
    border-left: 1px solid var(--line-2);
  }
  li button {
    display: flex;
    align-items: baseline;
    gap: 14px;
    max-width: 100%;
    min-height: 24px;
    padding: 3px 8px 3px 12px;
    border-radius: 0 var(--r-1) var(--r-1) 0;
    font: 400 12px/1.45 var(--mono);
    color: var(--ink-3);
    opacity: 1;
  }
  li button:hover:not(:disabled) {
    background: var(--hover);
  }
  li b {
    flex: none;
    max-width: 40%;
    color: var(--ink-2);
    font-weight: 500;
  }
  li button:hover:not(:disabled) b {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 3px;
  }
  code {
    flex: 0 1 auto;
    color: var(--ink-2);
    white-space: pre;
  }
  u {
    text-decoration-color: var(--bad);
    text-decoration-thickness: 1.5px;
    text-underline-offset: 3px;
  }
  small {
    flex: 0 1000 auto;
    color: var(--ink-4);
    font-size: 11.5px;
  }
  li p {
    padding: 0 0 4px 12px;
    color: var(--ink-4);
    font-size: 12px;
  }
  .hidden {
    color: var(--ink-4);
    font: 400 12px/1.45 var(--sans);
  }
  .hidden:hover {
    color: var(--ink);
  }
</style>
