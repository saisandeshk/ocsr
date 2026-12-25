<script lang="ts">
  // The panel: the whole in a few facts, what there is to say about the line with the cursor, and the functions with their cost.
  import { ArrowDown, Gauge, Pin, PinOff } from "@lucide/svelte";
  import { plain, type Fn } from "../../../../shared/cost";
  import { desk } from "../../core/desk.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import { tip } from "../../ui/tip";
  import { ide } from "../../ide/ide.svelte";
  import { runner } from "../run/run.svelte";
  import { costs } from "./costs.svelte";
  import { change, long, of, parts, share, shown, whole } from "./say";
  let { active }: { active: boolean } = $props();
  const c = $derived(costs.now);
  const m = $derived(costs.metric);
  const total = $derived(c ? of(c.total, m) : 0);
  const facts = $derived(c ? whole(c) : []);
  const file = $derived(c?.path.split("/").pop() ?? "");
  const said = $derived(c && costs.at && c.files[costs.at.path] ? costs.say(costs.at.path, costs.at.line) : []);
  const versus = $derived(costs.before && c ? change(total, of(costs.before.total, m)) : null);

  /* ── The functions ── */
  let by = $state<"self" | "all" | "calls" | "name">("self");
  let picked = $state("");
  const key = (f: Fn) => `${f.path ?? ""}\0${f.name}`;
  const olds = $derived(new Map((costs.before?.fns ?? []).map((f) => [key(f), f])));
  const own = $derived.by(() => {
    if (!c) return [];
    const list = c.fns.map((f, i) => ({ f, i })).filter(({ f }) => f.path && of(f.all, m));
    const order: Record<string, (x: Fn) => number> = {
      self: (x: Fn) => -of(x.self, m),
      all: (x: Fn) => -of(x.all, m),
      calls: (x: Fn) => -x.calls,
    };
    return by === "name"
      ? list.sort((a, b) => plain(a.f.name).localeCompare(plain(b.f.name)))
      : list.sort((a, b) => order[by](a.f) - order[by](b.f));
  });
  const others = $derived(
    c
      ? c.fns
          .map((f, i) => ({ f, i }))
          .filter(({ f }) => !f.path && of(f.self, m) * 200 > total)
          .sort((a, b) => of(b.f.self, m) - of(a.f.self, m))
          .slice(0, 12)
      : [],
  );
  const outside = $derived(c ? of(c.outside, m) : 0);
  let far = $state(false);
  const links = $derived.by(() => {
    const i = c ? c.fns.findIndex((f) => key(f) === picked) : -1;
    if (!c || i < 0) return null;
    const list = (up: boolean) => {
      const all = new Map<number, { count: number; cost: number }>();
      for (const k of c.calls)
        if ((up ? k.to : k.from) === i) {
          const at = up ? k.from : k.to;
          const x = all.get(at) ?? { count: 0, cost: 0 };
          x.count += k.count;
          x.cost += of(k.all, m);
          all.set(at, x);
        }
      return [...all].sort((a, b) => b[1].cost - a[1].cost).slice(0, 8);
    };
    return { up: list(true), down: list(false) };
  });
  const head = (what: typeof by) => (by = what);
</script>

{#snippet row(f: Fn)}{const was = $derived(olds.get(key(f))),
    d = $derived(was ? change(of(f.self, m), of(was.self, m)) : null)}<tr
    class={{ on: picked === key(f), far: !f.path }}
    onclick={() => {
      picked = picked === key(f) ? "" : key(f);
      costs.go(f, false);
    }}
  >
    <th scope="row">
      <button
        class="cut"
        {@attach tip(plain(f.name) === f.name ? "" : f.name.slice(0, 160))}
        ondblclick={() => costs.go(f)}
        aria-expanded={picked === key(f)}
      >
        {plain(f.name)}
      </button><span>{f.path ? `${f.path.split("/").pop()}:${f.line ?? "?"}` : "library"}</span>
    </th>
    <td>
      {#if f.calls}{long(f.calls)}{:else if f.into}<em
          {@attach tip("The compiler has put its code in there, so that nothing has to call it")}
        >
          in {f.into.slice(0, 2).join(", ")}{f.into.length > 2 ? " …" : ""}
        </em>{/if}
    </td>
    <td class="n">
      {#if d}<i data-better={d.better}>{d.text}</i>{/if}{shown(of(f.self, m), m)}
    </td>
    <td class="p">
      <span style:width="{Math.min(100, (100 * of(f.self, m)) / (total || 1))}%"></span>{share(of(f.self, m), total)}
    </td>
    <td class="n">{shown(of(f.all, m), m)}</td>
    <td class="p">{share(of(f.all, m), total)}</td>
  </tr>{/snippet}

<div class="cost">
  <div class="tool">
    <Choice
      size="s"
      label="What is counted"
      options={costs.metrics}
      value={m}
      onpick={(metric) => costs.set({ metric })}
    />{#if c?.kind !== "times"}<Choice
        size="s"
        label="Which cache"
        options={[
          { value: "real" as const, label: "This machine", about: "The caches this processor has" },
          {
            value: "book" as const,
            label: "Textbook",
            about: "32 KB in 8 ways, and 1 MB behind it: small data shows here what large data shows on a real machine",
          },
        ]}
        value={costs.cache}
        onpick={(cache) => {
          costs.set({ cache });
          if (c) void costs.count(c.path);
        }}
      />{/if}
    <i></i>
    {#if c}<Button
        look="quiet"
        size="s"
        icon={costs.pinned ? PinOff : Pin}
        label={costs.pinned ? "Compare with the time before again" : "Keep this one, to compare the next with it"}
        pressed={costs.pinned || undefined}
        onclick={() => costs.pin()}
      />{/if}<Button
      size="s"
      icon={Gauge}
      busy={costs.counting}
      disabled={runner.busy}
      keys="Mod+Alt+Enter"
      onclick={() => costs.count()}
    >
      {c ? "Count again" : "Count"}
    </Button>
  </div>
  {#if !c}<Blank title={costs.counting ? "Counting" : "What does each line cost?"}>
      {costs.counting
        ? "The program runs about forty times slower while its instructions are counted."
        : "Count a program, and every line says how many instructions it took, how often it missed the cache and how often the processor guessed wrongly."}
    </Blank>
  {:else}<div class="room">
      <p class="facts">
        <b>{file}</b>{#if c.opt}<span class="opt">{c.opt}</span>{/if}{#each facts as f, i (i)}<span
            {@attach tip(f.about ?? "")}
          >
            {f.text}
          </span>{/each}{#if versus}<span class="versus" data-better={versus.better}>
            {versus.text}
            {costs.pinned ? "against the one you kept" : "against the last time"}{costs.before?.opt &&
            costs.before.opt !== c.opt
              ? ` (${costs.before.opt})`
              : ""}
          </span>{/if}
      </p>
      {#if said.length}<div class="line" role="status">
          <span class="no">{costs.at!.line}</span>
          <div>
            {#each said as s, i (i)}<p>
                {#each parts(s) as x, n (n)}{#if x.code}<code>{x.text}</code>{:else}{x.text}{/if}{/each}
              </p>{/each}
          </div>
        </div>{/if}
      <table>
        <thead>
          <tr>
            {#snippet col(what: typeof by, text: string, about: string, span = 1)}<th
                scope="col"
                colspan={span}
                aria-sort={by === what ? (what === "name" ? "ascending" : "descending") : undefined}
              >
                <button onclick={() => head(what)} {@attach tip(about)}>
                  {text}{#if by === what}<ArrowDown size={11} />{/if}
                </button>
              </th>{/snippet}
            {@render col("name", "Function", "")}{@render col("calls", "Calls", "How often it was called")}{@render col(
              "self",
              "By itself",
              "Its own lines, without what they call",
              2,
            )}{@render col("all", "With what it calls", "Everything between its call and its return", 2)}
          </tr>
        </thead>
        <tbody>
          {#each own as { f, i } (i)}{@render row(
              f,
            )}{#if picked === key(f) && links && (links.up.length || links.down.length)}<tr class="links">
                <td colspan="6">
                  {#each [["Called by", links.up], ["Calls", links.down]] as const as [title, list] (title)}{#if list.length}<div>
                        <span>{title}</span>{#each list as [at, x] (at)}<button
                            onclick={() => costs.go(c.fns[at])}
                            disabled={!c.fns[at].path}
                          >
                            {plain(c.fns[at].name)}
                            <small>{x.count ? `${long(x.count)}×` : "built in"} · {shown(x.cost, m)}</small>
                          </button>{/each}
                      </div>{/if}{/each}
                </td>
              </tr>{/if}{/each}
          {#if outside * 200 > total}<tr class="fold" onclick={() => (far = !far)}>
              <th scope="row"><button aria-expanded={far}>Libraries and the start of the program</button></th>
              <td></td>
              <td class="n">{shown(outside, m)}</td>
              <td class="p">{share(outside, total)}</td>
              <td colspan="2"></td>
            </tr>
            {#if far}{#each others as { f, i } (i)}{@render row(f)}{/each}{/if}{/if}
        </tbody>
      </table>
    </div>{/if}
</div>

<style>
  .cost {
    display: flex;
    flex-direction: column;
    height: 100%;
    container-type: inline-size;
  }
  .tool {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    padding: 7px 8px 6px 12px;
  }
  .tool i {
    flex: 1;
  }
  .room {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding: 4px 12px 14px 14px;
  }
  .facts {
    display: flex;
    flex-wrap: wrap;
    gap: 3px 0;
    color: var(--ink-3);
    font: 400 12.5px/1.6 var(--sans);
  }
  .facts b {
    margin-right: 7px;
    color: var(--ink);
    font-weight: 600;
  }
  .opt {
    margin-right: 10px;
    color: var(--ink-4);
    font: 400 12px/20px var(--mono);
  }
  .facts span:not(.opt) + span::before {
    content: "·";
    margin: 0 7px;
    color: var(--ink-4);
  }
  .versus {
    color: var(--warn);
  }
  .versus[data-better="true"] {
    color: var(--ok);
  }
  .line {
    display: flex;
    gap: 12px;
    margin: 9px 0 4px;
    padding: 9px 13px 10px;
    border-radius: var(--r-3);
    background: var(--raised);
    color: var(--ink-2);
    font: 400 13px/1.55 var(--sans);
  }
  .line .no {
    flex: none;
    min-width: 2ch;
    color: var(--path);
    font: 500 12px/20px var(--mono);
  }
  .line p {
    display: inline;
    text-wrap: pretty;
  }
  .line p:first-child {
    color: var(--ink);
  }
  .line code {
    font: 400 12px/1 var(--mono);
  }
  .line p + p::before {
    content: " ";
  }
  table {
    width: 100%;
    margin-top: 8px;
    border-collapse: collapse;
    font: 400 12.5px/1.4 var(--sans);
  }
  thead th {
    padding: 4px 0 5px 14px;
    border-bottom: 1px solid var(--line);
    text-align: right;
    color: var(--ink-4);
    font: 500 11.5px/1.4 var(--sans);
  }
  thead th:first-child {
    padding-left: 0;
    text-align: left;
  }
  thead button {
    display: inline-flex;
    align-items: center;
    gap: 3px;
  }
  thead button:hover {
    color: var(--ink-2);
  }
  tbody tr {
    cursor: default;
  }
  tbody tr:not(.links):hover {
    background: var(--hover);
  }
  tbody .on {
    background: var(--raised);
  }
  tbody th {
    max-width: 0;
    width: 46%;
    padding: 4px 0;
    text-align: left;
    font-weight: 400;
    white-space: nowrap;
  }
  tbody th button {
    max-width: calc(100% - 90px);
    vertical-align: bottom;
    color: var(--ink);
    font: 400 12.5px/1.5 var(--mono);
  }
  tbody th span {
    margin-left: 9px;
    color: var(--ink-4);
    font-size: 12px;
  }
  .far th button,
  .fold th button {
    color: var(--ink-3);
  }
  .fold th button {
    font-family: var(--sans);
  }
  td {
    padding: 4px 0 4px 14px;
    text-align: right;
    color: var(--ink-3);
    font: 400 12px/1.5 var(--mono);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  td em {
    color: var(--ink-4);
    font-style: normal;
  }
  .n {
    color: var(--ink-2);
  }
  .n i {
    margin-right: 8px;
    font-style: normal;
    color: var(--warn);
  }
  .n [data-better="true"] {
    color: var(--ok);
  }
  .p {
    position: relative;
    width: 52px;
    padding-left: 8px;
    color: var(--ink-4);
  }
  .p span {
    position: absolute;
    left: 8px;
    right: 0;
    bottom: 1px;
    height: 2px;
    border-radius: 1px;
    background: var(--path);
    opacity: 0.6;
  }
  .links td {
    padding: 0 0 8px 14px;
    text-align: left;
    background: var(--raised);
    white-space: normal;
  }
  .links div {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 2px 12px;
  }
  .links span {
    min-width: 62px;
    color: var(--ink-4);
    font: 400 12px/1.7 var(--sans);
  }
  .links button {
    color: var(--ink-2);
    font: 400 12px/1.7 var(--mono);
  }
  .links button:not(:disabled):hover {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .links small {
    color: var(--ink-4);
    font-size: 11.5px;
  }
  @container (width < 520px) {
    .tool {
      flex-wrap: wrap;
    }
    tbody th span {
      display: none;
    }
  }
</style>
