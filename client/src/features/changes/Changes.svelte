<script lang="ts">
  // What changed since the last commit, what the next one takes, and the commits so far. Everything here can also be done in
  // the terminal, and shows up here when it is.
  import { ArrowDown, ArrowUp, ChevronDown, GitBranch, Minus, Plus, Undo2 } from "@lucide/svelte";
  import { tick } from "svelte";
  import type { Change } from "../../../../shared/git";
  import { langOf, langSign } from "../../../../shared/syntax";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { git } from "../../ide/git.svelte";
  import { ago } from "../../ui/ago";
  import Button from "../../ui/Button.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { changes as s, type Side } from "./changes.svelte";
  let { active }: { active: boolean } = $props();

  type Row = { key: string; side: Side; c?: Change; n?: number };
  const FEW = 400;
  const r = $derived(s.repo);
  const rows = $derived(
    (["staged", "open"] as Side[]).flatMap((side): Row[] => {
      const l = r?.[side] ?? [];
      return l.length
        ? [{ key: side, side, n: l.length }, ...l.slice(0, FEW).map((c) => ({ key: `${side}:${c.path}`, side, c }))]
        : [];
    }),
  );
  const hidden = $derived(r ? r.more + Math.max(0, r.staged.length - FEW) + Math.max(0, r.open.length - FEW) : 0);
  const said = { M: "Changed", A: "New", U: "New", D: "Deleted", R: "Renamed", C: "In conflict" };
  let box = $state<HTMLTextAreaElement>();
  let list = $state<HTMLElement>();
  let at = $state("");
  let seen = 0;

  // Every look at the files is a reason to look again here, while someone is looking.
  $effect(() => {
    void git.changes;
    void s.root;
    if (active) void s.load();
  });
  $effect(() => {
    const n = s.asked;
    if (active && box && n !== seen) {
      seen = n;
      void tick().then(() => box?.focus());
    }
  });

  const stage = (x: Row) => {
    const next = after(x);
    void (x.side === "open" ? s.stage(x.c && [x.c.path]) : s.unstage(x.c && [x.c.path]));
    at = next;
  };
  const back = (x: Row) => {
    const next = after(x);
    void s.discard(x.c ? [x.c.path] : r!.open.filter((c) => c.state !== "C").map((c) => c.path));
    at = next;
  };
  /** Where the selection goes when this row leaves. */
  const after = (x: Row) => {
    const i = rows.indexOf(x);
    return (rows[i + 1]?.c ? rows[i + 1] : rows[i - 1])?.key ?? "";
  };
  function key(e: KeyboardEvent) {
    const i = rows.findIndex((x) => x.key === at);
    const x = rows[i];
    const go = (n: number) => {
      const to = rows[Math.max(0, Math.min(rows.length - 1, n))];
      if (!to) return;
      at = to.key;
      if (to.c && to.c.state !== "U") void s.show(to.c, to.side);
      list?.querySelector(`[data-key="${CSS.escape(to.key)}"]`)?.scrollIntoView({ block: "nearest" });
    };
    if (e.key === "ArrowDown") go(i + 1);
    else if (e.key === "ArrowUp") go(i < 0 ? 0 : i - 1);
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(rows.length - 1);
    else if (e.key === "Enter" && x?.c) void s.show(x.c, x.side, true);
    else if (e.key === " " && x) stage(x);
    else if ((e.key === "Delete" || e.key === "Backspace") && x?.side === "open" && x.c?.state !== "C") back(x);
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
  const folder = (p: string) => p.split("/").slice(0, -1).join("/");
  const files = (n: number) => `${n.toLocaleString("en")} ${n === 1 ? "file" : "files"}`;
  const what = $derived(
    r?.under && !s.taking
      ? "Commit"
      : s.all && s.taking > 1
        ? `Commit all ${files(s.taking)}`
        : `Commit ${files(s.taking)}`,
  );
  const step = $derived(
    !r
      ? ""
      : !r.remote
        ? "Only on this machine"
        : !r.upstream
          ? `Not on ${r.remote} yet`
          : r.ahead && r.behind
            ? `${r.ahead} to push, ${r.behind} to pull`
            : r.ahead
              ? `${r.ahead} to push`
              : r.behind
                ? `${r.behind} to pull`
                : `Same as ${r.upstream}`,
  );
  const slug = $derived((desk.ws?.id ?? "work").replace(/[^\w.-]+/g, "-"));
</script>

{#snippet acts(x: Row)}<span class="do">
    {#if x.side === "open" && x.c?.state !== "C"}<button
        aria-label={x.c ? "Put it back as it was" : "Put all of them back as they were"}
        {@attach tip(x.c ? "Put it back as it was" : "Put all of them back")}
        onclick={(e) => {
          e.stopPropagation();
          back(x);
        }}
      >
        <Undo2 size={13} />
      </button>{/if}<button
      aria-label={x.side === "open" ? (x.c ? "Stage" : "Stage all") : x.c ? "Take out again" : "Take all out again"}
      {@attach tip(x.side === "open" ? (x.c ? "Stage" : "Stage all") : x.c ? "Take out again" : "Take all out again")}
      onclick={(e) => {
        e.stopPropagation();
        stage(x);
      }}
    >
      {#if x.side === "open"}<Plus size={14} />{:else}<Minus size={14} />{/if}
    </button>
  </span>{/snippet}

<div class="changes">
  <div class="top">
    {#if git.repos.length > 1}<Menu
        width={220}
        items={git.repos.map((x) => ({
          label: x.root || desk.ws!.name,
          note: x.branch,
          checked: x.root === s.root,
          run: () => s.choose(x.root),
        }))}
      >
        {#snippet button({ toggle })}<button class="pick" onclick={toggle}>
            <span class="cut">{s.root || desk.ws!.name}</span><ChevronDown size={12} />
          </button>{/snippet}
      </Menu>{/if}<button
      class="pick"
      onclick={() => run("git.branch")}
      {@attach tip("Change to another branch, or make one")}
    >
      <GitBranch size={13} strokeWidth={1.75} /><b class="cut">{r ? r.branch || "No branch" : ""}</b>
    </button><span class="cut step">{step}</span>
    <span class="end">
      {#if r && !r.remote && r.commits.length}<Button
          size="s"
          about="Types the command into a terminal. You look at it and press Enter."
          onclick={() => s.type(`gh repo create ${slug} --private --source . --push`)}
        >
          Put it on GitHub
        </Button>{:else if r?.remote}{#if r.upstream}<Button
            size="s"
            look={r.behind ? "line" : "quiet"}
            icon={ArrowDown}
            busy={s.doing === "pull"}
            onclick={() => s.pull()}
          >
            Pull{r.behind ? ` ${r.behind}` : ""}
          </Button>{/if}<Button
          size="s"
          look={r.ahead || !r.upstream ? "line" : "quiet"}
          icon={ArrowUp}
          busy={s.doing === "push"}
          disabled={!r.commits.length || (!!r.upstream && !r.ahead)}
          onclick={() => s.push()}
        >
          Push{r.ahead ? ` ${r.ahead}` : ""}
        </Button>{/if}
    </span>
  </div>
  {#if r?.under}<div class="under">
      <p>
        {r.under.what === "rebase"
          ? "In the middle of a rebase. Settle what is in conflict, stage it, and go on."
          : `In the middle of a ${r.under.what}. Settle what is in conflict, stage it, and commit.`}
      </p>
      {#if r.under.what === "rebase"}<Button size="s" onclick={() => s.type("git rebase --continue")}>
          Go on
        </Button>{/if}<Button size="s" look="quiet" onclick={() => s.type(`git ${r.under!.what} --abort`)}>
        Give it up
      </Button>
    </div>{/if}
  <div class="body">
    <form
      class="say"
      onsubmit={(e) => {
        e.preventDefault();
        void s.commit();
      }}
    >
      <textarea
        bind:this={box}
        bind:value={s.message}
        rows="2"
        placeholder="What did you change, and why?"
        aria-label="Message of the commit"
        onkeydown={(e) => {
          if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
            e.preventDefault();
            void s.commit();
          }
        }}></textarea>
      <Button
        look="path"
        type="submit"
        keys="Mod+Enter"
        busy={s.doing === "commit"}
        disabled={!r || (!s.taking && !r.under)}
      >
        {s.taking || r?.under ? what : "Commit"}
      </Button>
    </form>
    <!-- svelte-ignore a11y_interactive_supports_focus (one of its rows is current; the arrows move it) -->
    <div
      class="list"
      role="tree"
      tabindex={rows.length ? 0 : -1}
      aria-label="Changed files"
      bind:this={list}
      onkeydown={key}
      onfocus={() => rows.some((x) => x.key === at) || (at = (rows.find((x) => x.c) ?? rows[0])?.key ?? "")}
    >
      {#each rows as x (x.key)}<!-- svelte-ignore a11y_click_events_have_key_events (the list itself takes the keys) -->
        <div
          class={["row", { head: !x.c, on: at === x.key, bad: x.c?.state === "C" }]}
          data-key={x.key}
          role="treeitem"
          tabindex="-1"
          aria-level={x.c ? 2 : 1}
          aria-expanded={x.c ? undefined : true}
          aria-selected={at === x.key}
          onclick={() => {
            at = x.key;
            list?.focus({ preventScroll: true });
            if (x.c) void s.show(x.c, x.side);
          }}
          ondblclick={() => x.c && s.show(x.c, x.side, true)}
        >
          {#if x.c}{const c = $derived(x.c)}<span class="mark">{langSign[langOf(c.path)] || "·"}</span><span
              class={["cut name", { gone: c.state === "D" }]}
            >
              {c.path.split("/").pop()}
            </span><span class="cut where">{c.from ? `was ${c.from}` : folder(c.path)}</span>
            {#if c.added || c.removed}<span class="n">
                {#if c.added}<i class="plus">+{c.added}</i>{/if}{#if c.removed}<i class="minus">−{c.removed}</i>{/if}
              </span>{/if}{@render acts(x)}<span class="letter" aria-label={said[c.state]} {@attach tip(said[c.state])}>
              {c.state}
            </span>
          {:else}<span class="label">{x.side === "staged" ? "Staged" : s.all ? "Changed" : "Not staged"}</span><span
              class="many"
            >
              {x.n!.toLocaleString("en")}
            </span>{@render acts(x)}{/if}
        </div>{/each}
      {#if hidden}<p class="note">And {files(hidden)} more. Is there a folder that belongs into .gitignore?</p>{/if}
      {#if r && !rows.length}<p class="note">
          {r.commits.length
            ? "Nothing changed since the last commit."
            : "Nothing here yet. Write something, and it shows up."}
        </p>{/if}
    </div>
    <div class="log">
      {#if r?.commits.length}<p class="label">Commits</p>
        {#each r.commits as c (c.hash)}<button
            class={["commit", { unsent: c.unsent }]}
            onclick={() => s.showCommit(c.hash)}
            {@attach tip(`${c.hash.slice(0, 7)} by ${c.who}${c.unsent ? ", not pushed yet" : ""}`)}
          >
            <span class="cut">{c.title}</span><time>{ago(c.at)}</time>
          </button>{/each}{:else if r}<p class="note">No commit yet. The first one says what this is.</p>{/if}
    </div>
  </div>
</div>

<style>
  .changes {
    display: flex;
    flex-direction: column;
    height: 100%;
    container-type: inline-size;
  }
  .top,
  .under {
    display: flex;
    align-items: center;
    gap: 4px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px;
    border-bottom: 1px solid var(--line);
    min-width: 0;
  }
  .under {
    height: auto;
    min-height: var(--h-tool);
    padding: 4px 5px 4px 13px;
    background: color-mix(in srgb, var(--warn) 7%, transparent);
  }
  .under p {
    flex: 1;
    color: var(--ink-2);
    font: 400 12.5px/1.45 var(--sans);
  }
  .pick {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex: 0 1 auto;
    min-width: 0;
    height: 26px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: var(--t-control);
  }
  .pick :global(svg) {
    flex: none;
  }
  .pick:hover {
    background: var(--hover);
    color: var(--ink);
  }
  b {
    color: var(--ink);
    font: var(--t-strong);
  }
  .step {
    flex: 0 1 auto;
    padding-left: 4px;
    color: var(--ink-3);
    font: 400 12px/1.4 var(--sans);
  }
  .end {
    display: flex;
    align-items: center;
    gap: 5px;
    margin-left: auto;
  }
  .body {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template: auto minmax(0, 1fr) / minmax(0, 1fr) minmax(240px, 40%);
    grid-template-areas: "list say" "list log";
  }
  .say {
    grid-area: say;
    display: grid;
    gap: 8px;
    padding: 10px 12px 12px 13px;
    border-left: 1px solid var(--line);
  }
  textarea {
    width: 100%;
    max-height: 120px;
    padding: 8px 10px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    font: 400 13px/1.5 var(--sans);
    field-sizing: content;
    resize: none;
    outline: none;
    transition: border-color var(--fast);
  }
  textarea:focus {
    border-color: var(--path-line);
  }
  .list {
    grid-area: list;
    min-height: 0;
    overflow: auto;
    padding: 4px 0 8px;
    outline: none;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 24px;
    padding: 0 12px 0 13px;
    color: var(--ink-3);
    font: 400 12.5px/1.4 var(--sans);
    cursor: default;
  }
  .head {
    height: 28px;
  }
  .row:hover {
    background: var(--hover);
  }
  .on {
    background: var(--press);
  }
  .list:focus-visible .on {
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  .list:not(:focus) .head.on {
    background: none;
  }
  .mark {
    flex: none;
    width: 16px;
    text-align: center;
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
    letter-spacing: -0.03em;
  }
  .name {
    flex: 0 1 auto;
    color: var(--ink);
  }
  .gone {
    color: var(--ink-3);
    text-decoration: line-through;
  }
  .where {
    flex: 1 1 0;
    color: var(--ink-4);
    font-size: 12px;
  }
  .n {
    display: flex;
    gap: 6px;
    flex: none;
    font: 400 11px/1 var(--mono);
    font-feature-settings: "tnum";
  }
  i {
    font-style: normal;
  }
  .plus {
    color: var(--ok);
  }
  .minus {
    color: var(--bad);
  }
  .letter {
    flex: none;
    width: 10px;
    text-align: center;
    font: 600 10px/1 var(--mono);
    color: var(--ink-4);
  }
  .bad .letter,
  .bad .name {
    color: var(--bad);
  }
  .many {
    color: var(--ink-4);
    font: 500 11px/1 var(--mono);
  }
  .do {
    display: none;
    flex: none;
  }
  .head .do {
    margin-left: auto;
    margin-right: 14px;
  }
  .row:hover .do,
  .list:focus-visible .on .do {
    display: flex;
  }
  .row:hover .n,
  .list:focus-visible .on .n {
    display: none;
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
  .log {
    grid-area: log;
    min-height: 0;
    overflow: auto;
    padding: 0 0 8px;
    border-left: 1px solid var(--line);
  }
  .log .label {
    padding: 4px 12px 5px 13px;
  }
  .commit {
    display: flex;
    align-items: center;
    gap: 9px;
    width: 100%;
    height: 24px;
    padding: 0 12px 0 13px;
    color: var(--ink-2);
    font: 400 12.5px/1.4 var(--sans);
    text-align: left;
  }
  .commit::before {
    content: "";
    flex: none;
    width: 7px;
    height: 7px;
    border: 1.5px solid var(--ink-4);
    border-radius: 50%;
  }
  .unsent::before {
    border-color: var(--path);
    background: var(--path);
  }
  .commit:hover {
    background: var(--hover);
    color: var(--ink);
  }
  time {
    flex: none;
    margin-left: auto;
    color: var(--ink-4);
    font-size: 11.5px;
  }
  .note {
    padding: 8px 12px 8px 13px;
    color: var(--ink-4);
    font: 400 12.5px/1.5 var(--sans);
  }
  @container (max-width: 560px) {
    .body {
      display: block;
      overflow: auto;
    }
    .say,
    .log {
      border-left: 0;
    }
    .say {
      padding-bottom: 6px;
    }
    .list,
    .log {
      overflow: visible;
    }
    .step {
      display: none;
    }
  }
</style>
