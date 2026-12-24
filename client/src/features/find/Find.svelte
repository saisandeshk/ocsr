<script lang="ts">
  // Find in all files, while you type. Arrows walk through the results and show each in the editor; Enter goes there.
  import { CaseSensitive, ChevronDown, ChevronRight, Regex, Replace, ReplaceAll, WholeWord, X } from "@lucide/svelte";
  import { tick } from "svelte";
  import { langOf, langSign } from "../../../../shared/syntax";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { find, keyOf, type Row } from "./find.svelte";
  let { active }: { active: boolean } = $props();
  const ROW = 24;
  let box = $state<HTMLInputElement>();
  let list = $state<HTMLElement>();
  let top = $state(0);
  let high = $state(200);
  let seen = -1;
  const first = $derived(Math.max(0, Math.floor(top / ROW) - 8));
  const rows = $derived(find.rows);
  const last = $derived(Math.min(rows.length, first + Math.ceil(high / ROW) + 16));
  const at = $derived(rows.findIndex((r) => keyOf(r) === find.at));
  $effect(() => {
    const n = find.asked;
    if (active && n !== seen) {
      seen = n;
      void tick().then(() => box?.select());
    }
  });
  const again = () => find.soon();
  function see(i: number) {
    if (!list) return;
    const y = i * ROW;
    if (y < list.scrollTop) list.scrollTop = y;
    else if (y + ROW > list.scrollTop + list.clientHeight) list.scrollTop = y + ROW - list.clientHeight;
  }
  function key(e: KeyboardEvent) {
    const go = (i: number) => {
      const r = rows[Math.max(0, Math.min(rows.length - 1, i))];
      if (!r) return;
      if (r.line) find.show(r, false);
      else find.at = keyOf(r);
      see(rows.indexOf(r));
    };
    const r = rows[at];
    if (e.key === "ArrowDown") go(at + 1);
    else if (e.key === "ArrowUp") {
      if (at <= 0) box?.focus();
      else go(at - 1);
    } else if (e.key === "Home") go(0);
    else if (e.key === "End") go(rows.length - 1);
    else if (e.key === "PageDown") go(at + 10);
    else if (e.key === "PageUp") go(at - 10);
    else if (e.key === "Enter" && r) find.show(r, true, e.ctrlKey);
    else if (e.key === "ArrowLeft" && r) {
      if (!find.shut.has(r.path)) find.fold(r.path);
      find.at = r.path;
    } else if (e.key === "ArrowRight" && r && !r.line && find.shut.has(r.path)) find.fold(r.path);
    else if (e.key === "Delete" && r) {
      const next = rows[at + 1] ?? rows[at - 1];
      find.leave(r);
      if (next) find.at = keyOf(next);
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }
  const enter = (e: KeyboardEvent) => {
    if (e.key === "ArrowDown" && rows.length) {
      e.preventDefault();
      list?.focus();
      if (at < 0) {
        find.at = keyOf(rows[0]);
      }
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (find.busy) return;
      find.step(e.shiftKey ? -1 : 1);
    }
  };
  // The line in pieces: plain text, what matched, and what would stand there instead.
  const pieces = (r: Row) => {
    const l = r.line!;
    const out: { text: string; hit?: boolean; to?: string }[] = [];
    let at = 0;
    for (const s of l.spans) {
      const a = s.start - l.from;
      const b = s.end - l.from;
      if (a >= l.text.length || b < 0) continue;
      if (a > at) out.push({ text: l.text.slice(at, a) });
      out.push({ text: l.text.slice(Math.max(a, at), b), hit: true, to: find.replacing ? (s.to ?? "") : undefined });
      at = b;
    }
    if (at < l.text.length) out.push({ text: l.text.slice(at) });
    return out;
  };
  const n = (x: number, one: string, many: string) => `${x.toLocaleString("en")} ${x === 1 ? one : many}`;
</script>

{#snippet flag(name: "case" | "word" | "regex", Icon: typeof Regex, label: string)}<Button
    look="quiet"
    size="s"
    icon={Icon}
    {label}
    pressed={find[name]}
    onclick={() => {
      find[name] = !find[name];
      find.soon(0);
      box?.focus();
    }}
  />{/snippet}
<div class="find">
  <div class="ask">
    <Button
      look="quiet"
      size="s"
      icon={find.replacing ? ChevronDown : ChevronRight}
      label="Replace"
      keys="Mod+Shift+H"
      pressed={find.replacing}
      onclick={() => {
        find.replacing = !find.replacing;
        find.soon(0);
      }}
    />
    <div class="fields">
      <div class={["field", "what", { wrong: find.wrong }]}>
        <input
          bind:this={box}
          bind:value={find.text}
          oninput={again}
          onkeydown={enter}
          placeholder="Find in all files"
          aria-label="Find"
          aria-invalid={!!find.wrong}
          spellcheck="false"
          autocomplete="off"
        />{@render flag("case", CaseSensitive, "Match upper and lower case")}{@render flag(
          "word",
          WholeWord,
          "Whole words",
        )}{@render flag("regex", Regex, "Regular expression")}
      </div>
      {#if find.replacing}<div class="field">
          <input
            bind:value={find.to}
            oninput={again}
            placeholder="Replace with"
            aria-label="Replace with"
            spellcheck="false"
            autocomplete="off"
          />{#if find.count && !find.wrong}<Button
              look="quiet"
              size="s"
              icon={ReplaceAll}
              label={`Replace all ${find.count.toLocaleString("en")}`}
              onclick={() => find.replace().catch(fail)}
            />{/if}
        </div>{/if}
      <div class="field in">
        <input
          bind:value={find.files}
          oninput={again}
          placeholder="In: src, *.c, !build"
          aria-label="Files to look in"
          spellcheck="false"
          autocomplete="off"
        />
      </div>
    </div>
  </div>
  <p class={["sum", { busy: find.busy }]} role="status">
    {#if find.wrong}<span class="bad">{find.wrong}</span>{:else if find.out && find.text}{#if rows.length}{n(
          find.count,
          "result",
          "results",
        )} in {n(find.places, "file", "files")}{find.out.cut
          ? ". There are more: make the search narrower to see them."
          : ""}{:else if !find.busy}Nothing found.{/if}{:else if !find.text}<span class="hint">
        Type to search every file. What git ignores is left out.
      </span>{/if}
  </p>
  <!-- svelte-ignore a11y_interactive_supports_focus (one of its rows is current; the arrows move it) -->
  <div
    class={["list", { old: find.wrong }]}
    role="tree"
    tabindex={rows.length ? 0 : -1}
    aria-label="Results"
    bind:this={list}
    bind:clientHeight={high}
    onscroll={(e) => (top = e.currentTarget.scrollTop)}
    onkeydown={key}
  >
    <div style:height={rows.length * ROW + "px"}>
      {#each rows.slice(first, last) as r, k (keyOf(r))}{const i = $derived(
          first + k,
        )}<!-- svelte-ignore a11y_click_events_have_key_events (the list itself takes the keys) -->
        <div
          class={["row", { file: !r.line, on: i === at }]}
          role="treeitem"
          tabindex="-1"
          aria-selected={i === at}
          aria-level={r.line ? 2 : 1}
          aria-expanded={r.line ? undefined : !find.shut.has(r.path)}
          style:top={i * ROW + "px"}
          onclick={(e) => {
            list?.focus({ preventScroll: true });
            find.show(r, false, e.ctrlKey);
          }}
          ondblclick={() => r.line && find.show(r, true)}
        >
          {#if r.line}<span class="num">{r.line.line}</span><code>
              {#if r.line.from > 0 && r.line.text && r.line.spans[0]?.start > 100}…{/if}{#each pieces(r) as p}{#if p.hit}{#if p.to !== undefined}<del>
                      {p.text}
                    </del>{#if p.to}<ins>{p.to}</ins>{/if}{:else}<mark>{p.text}</mark>{/if}{:else}{p.text}{/if}{/each}
            </code>
          {:else}<span class={["chev", { down: !find.shut.has(r.path) }]}><ChevronRight size={13} /></span><span
              class="mark"
            >
              {langSign[langOf(r.path)] || "·"}
            </span><b class="cut">{r.path.split("/").pop()}</b><span class="cut where">
              {r.path.split("/").slice(0, -1).join("/")}
            </span><span class="n">{r.count}</span>{/if}
          <span class="do">
            {#if find.replacing}<button
                aria-label={r.line ? "Replace here" : "Replace in this file"}
                title={r.line ? "Replace here" : "Replace in this file"}
                onclick={(e) => {
                  e.stopPropagation();
                  find.replace(r).catch(fail);
                }}
              >
                <Replace size={13} />
              </button>{/if}<button
              aria-label="Leave out"
              title="Leave out"
              onclick={(e) => {
                e.stopPropagation();
                find.leave(r);
              }}
            >
              <X size={13} />
            </button>
          </span>
        </div>{/each}
    </div>
  </div>
</div>

<style>
  .find {
    display: flex;
    flex-direction: column;
    height: 100%;
    container-type: inline-size;
  }
  .ask {
    display: flex;
    gap: 5px;
    padding: 8px 8px 0 5px;
  }
  .ask > :global(.b) {
    margin-top: 2px;
    background: none !important;
  }
  .fields {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .field {
    display: flex;
    align-items: center;
    flex: 1 1 150px;
    min-width: 0;
    height: 30px;
    padding: 0 2px 0 0;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    transition: border-color var(--fast);
  }
  .field:focus-within {
    border-color: var(--path);
  }
  .field.wrong {
    border-color: var(--bad);
  }
  .what {
    flex: 2 1 230px;
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    padding: 0 9px;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 12.5px var(--mono);
  }
  input::placeholder {
    color: var(--ink-4);
    font-family: var(--sans);
  }
  .field :global(.b) {
    height: 24px;
    width: 24px;
  }
  .field :global(.b[aria-pressed="true"]) {
    color: var(--path);
    background: var(--path-soft);
  }
  .sum {
    flex: none;
    padding: 7px 12px 6px 37px;
    color: var(--ink-3);
    font: 400 12px/1.4 var(--sans);
    min-height: 30px;
    transition: opacity var(--move) 150ms;
  }
  .sum.busy {
    opacity: 0.55;
  }
  .bad {
    color: var(--bad);
  }
  .hint {
    color: var(--ink-4);
  }
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline: none;
    padding-bottom: 8px;
  }
  /* What the last good pattern found, while this one is being written. */
  .old {
    opacity: 0.35;
    pointer-events: none;
  }
  .list > div {
    position: relative;
  }
  .row {
    position: absolute;
    left: 0;
    right: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 24px;
    padding: 0 10px 0 8px;
    cursor: default;
    color: var(--ink-3);
  }
  .row:hover {
    background: var(--hover);
  }
  .on {
    background: var(--press);
  }
  .list:focus .on {
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  .num {
    flex: none;
    width: 42px;
    text-align: right;
    font: 400 11.5px/1 var(--mono);
    color: var(--ink-4);
  }
  code {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: pre;
    font: 400 12.5px/24px var(--mono);
    font-variant-ligatures: none;
    color: var(--ink-3);
  }
  mark {
    padding: 1px 0;
    border-radius: 2px;
    background: var(--line-2);
    color: var(--ink);
  }
  .on mark {
    background: var(--line-3);
  }
  del {
    color: var(--bad);
    text-decoration-thickness: 1px;
  }
  ins {
    margin-left: 1px;
    padding: 1px 0;
    border-radius: 2px;
    background: color-mix(in srgb, var(--ok) 16%, transparent);
    color: var(--ink);
    text-decoration: none;
  }
  .file {
    gap: 7px;
    font: 400 12.5px/1.4 var(--sans);
  }
  b {
    flex: 0 1 auto;
    color: var(--ink);
    font-weight: 500;
  }
  .where {
    flex: 0 1 auto;
    color: var(--ink-4);
    font-size: 12px;
  }
  .n {
    margin-left: auto;
    padding: 2px 5px;
    border-radius: 8px;
    background: var(--hover);
    color: var(--ink-3);
    font: 500 10.5px/1.1 var(--mono);
  }
  .row:hover .n {
    display: none;
  }
  .chev {
    display: grid;
    place-items: center;
    width: 16px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .down {
    rotate: 90deg;
  }
  .mark {
    width: 14px;
    text-align: center;
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
    letter-spacing: -0.03em;
  }
  .do {
    display: none;
    flex: none;
    margin-left: auto;
  }
  .row:hover .do {
    display: flex;
  }
  .do button {
    display: grid;
    place-items: center;
    width: 22px;
    height: 20px;
    border-radius: 4px;
    color: var(--ink-3);
  }
  .do button:hover {
    background: var(--press);
    color: var(--ink);
  }
</style>
