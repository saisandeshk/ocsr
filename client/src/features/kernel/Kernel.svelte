<script lang="ts">
  // What a program asked of the kernel: a sentence about the whole, what to see of it, the calls, and the chosen one from near.
  import { ChevronDown, CornerDownLeft, Layers, RotateCw, Search, X } from "@lucide/svelte";
  import { crashes } from "../../../../shared/kernel";
  import type { Item } from "../../ui/Menu.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { ide } from "../../ide/ide.svelte";
  import { runner } from "../run/run.svelte";
  import Calls from "./Calls.svelte";
  import Details from "./Details.svelte";
  import { watcher } from "./kernel.svelte";
  import { plain, who, whole } from "./say";
  let { active }: { active: boolean } = $props();
  let typed = $state("");
  let line = $state<HTMLInputElement>();
  const run = $derived(watcher.run);
  const s = $derived(runner.state);
  /** The program of this panel is the one that runs. That it is over is for the runner to say: it gives the keyboard back. */
  const goes = $derived(!!run && !watcher.away && s?.kernel === run.id && s.phase === "running");
  const starts = $derived(runner.busy && !s?.kernel && s?.phase === "building");
  const says = $derived.by(() => {
    void watcher.version;
    return run ? whole(watcher.story) : "";
  });
  const procs = $derived.by(() => {
    void watcher.version;
    return [...watcher.story.procs.values()].filter((p) => p.of === undefined);
  });
  const how = $derived.by(() => {
    void watcher.version;
    const p = watcher.story.procs.values().next().value;
    return !run?.done ? "on" : crashes.has(p?.signal ?? "") ? "bad" : p?.signal || p?.code ? "warn" : "ok";
  });
  /** A longer menu is not read. */
  const MANY = 40;
  const name = $derived(run?.path.split("/").pop());
  const chosen = $derived(watcher.pid && procs.find((p) => p.pid === watcher.pid));
  const which = $derived<Item[]>([
    { label: "All processes", checked: !watcher.pid, run: () => (watcher.pid = null) },
    "line",
    ...procs.slice(0, MANY).map((p) => ({
      label: plain(who(p.pid, watcher.story).filter((x) => typeof x === "string" || !("pid" in x))),
      note: String(p.pid),
      checked: watcher.pid === p.pid,
      run: () => (watcher.pid = p.pid),
    })),
    ...(procs.length > MANY
      ? [{ heading: `${(procs.length - MANY).toLocaleString("en")} more. Find one by its number.` }]
      : []),
  ]);
  // Once it has asked, the line stays until the end: between two questions it would only flicker.
  let asks = $state("");
  $effect(() => {
    if (goes && s?.waiting) asks = run!.id;
  });
  const asked = $derived(goes && asks === run?.id);
  $effect(() => {
    if (!active || !asked || !line) return;
    const el = line;
    return runner.lend(() => el.focus());
  });
  function send(text: string) {
    runner.send({ in: text });
    runner.type(text);
    typed = "";
  }
  function key(e: KeyboardEvent) {
    const c = e.ctrlKey && !e.shiftKey && !e.altKey ? { d: "\x04", c: "\x03" }[e.key] : undefined;
    // With text chosen, Ctrl+C copies it.
    if (!c || (c === "\x03" && line!.selectionStart !== line!.selectionEnd)) return;
    e.preventDefault();
    send(c === "\x04" && typed ? typed + c + c : c);
  }
  const lost = $derived(!!run && !watcher.rows.length);
</script>

<div class="kernel">
  {#if run}
    <div class="bar">
      <div class="whole">
        <i class={["lamp", starts ? "on" : how]}></i><b class="cut" role="status">
          {starts ? `Building ${s?.path.split("/").pop()}` : says}
        </b>{#if watcher.away}<span class="away">
            Connecting again
          </span>{/if}{#if name && !starts && run.path !== ide.active}<span class="num cut">
            {name}
          </span>{/if}
      </div>
      <div class="tools">
        <div class="wide">
          <Choice
            size="s"
            label="Which calls"
            options={watcher.kinds}
            value={watcher.kind}
            onpick={(k) => (watcher.kind = k)}
          />
        </div>
        <div class="narrow">
          <Menu
            items={watcher.kinds.map((k) => ({
              label: k.label,
              checked: k.value === watcher.kind,
              run: () => (watcher.kind = k.value),
            }))}
          >
            {#snippet button({ toggle })}<Button size="s" onclick={toggle}>
                {watcher.kinds.find((k) => k.value === watcher.kind)?.label}<ChevronDown size={12} />
              </Button>{/snippet}
          </Menu>
        </div>
        {#if procs.length > 1}<Menu items={which} align="end">
            {#snippet button({ toggle })}<Button size="s" look="quiet" onclick={toggle} about="Whose calls">
                <span class="cut one">
                  {chosen ? plain(who(chosen.pid, watcher.story)) : "All processes"}
                </span><ChevronDown size={12} />
              </Button>{/snippet}
          </Menu>{/if}
        <label class="field">
          <Search size={13} strokeWidth={1.75} /><input
            type="text"
            placeholder="Find"
            aria-label="Find a call"
            spellcheck="false"
            bind:value={watcher.search}
            onkeydown={(e) => {
              if (e.key !== "Escape" || !watcher.search) return;
              e.stopPropagation();
              watcher.search = "";
            }}
          />
        </label>
        <Button
          look="quiet"
          size="s"
          icon={Layers}
          label={watcher.house ? "Hide what the library does for itself" : "Show what the library does for itself"}
          pressed={watcher.house}
          disabled={!watcher.hides}
          onclick={() => (watcher.house = !watcher.house)}
        />
        <Button
          look="quiet"
          size="s"
          icon={RotateCw}
          label="Watch it again"
          keys="Alt+Shift+Enter"
          disabled={runner.busy}
          onclick={() => watcher.watch(run!.path)}
        />
      </div>
    </div>
    <div class={["main", { near: watcher.call }]}>
      <div class="list">
        <Calls {active} />
        {#if lost}<Blank over>
            {#if watcher.search}Nothing in this run contains “{watcher.search}”.{:else if watcher.kind !== "all" || watcher.pid}There
              are no such calls in this run.{:else}The program starts.{/if}
            {#snippet action()}{#if watcher.search || watcher.kind !== "all" || watcher.pid}<Button
                  size="s"
                  icon={X}
                  onclick={() => {
                    watcher.search = "";
                    watcher.kind = "all";
                    watcher.pid = null;
                  }}
                >
                  Show all calls
                </Button>{/if}{/snippet}
          </Blank>{/if}
      </div>
      {#if watcher.call}<Details />{/if}
    </div>
    {#if asked}<form
        data-typist
        class={{ now: s?.waiting }}
        onsubmit={(e) => {
          e.preventDefault();
          send(typed + "\r");
        }}
      >
        <label for="kernel-line">{s?.waiting ? "It waits for the keyboard" : "The keyboard"}</label><input
          id="kernel-line"
          class="field"
          spellcheck="false"
          autocomplete="off"
          bind:this={line}
          bind:value={typed}
          onkeydown={key}
        /><Button size="s" look="quiet" type="submit" icon={CornerDownLeft} label="Send the line" keys="Enter" />
      </form>{/if}
  {:else if watcher.able.say}<Blank title="Nothing can be watched here">{watcher.able.say}</Blank>
  {:else if starts}<Blank>Building {s?.path.split("/").pop()}</Blank>
  {:else if watcher.known}<Blank>
      What your program asks of the kernel appears here while it runs: the files it opens, the processes it starts, what
      it waits for.{#if watcher.able.gets}{" "}The desk fetches <code>strace</code> for it the first time.{/if}
      {#snippet action()}{#if watcher.can(runner.path)}<Button onclick={() => watcher.watch()} keys="Alt+Shift+Enter">
            <span class="cut">Watch {runner.path.split("/").pop()}</span>
          </Button>{/if}{/snippet}
    </Blank>{/if}
</div>

<style>
  .kernel {
    display: flex;
    flex-direction: column;
    height: 100%;
    container-type: inline-size;
  }
  .bar {
    display: flex;
    flex-wrap: wrap;
    flex: none;
    border-bottom: 1px solid var(--line);
  }
  .whole,
  .tools {
    display: flex;
    align-items: center;
    height: var(--h-tool);
    min-width: 0;
  }
  .whole {
    flex: 1 1 420px;
    gap: 9px;
    padding: 0 12px 0 13px;
  }
  .whole b {
    color: var(--ink);
    font: var(--t-strong);
  }
  .whole .num {
    flex: none;
    max-width: 30%;
  }
  .away {
    color: var(--warn);
    font-size: 12px;
    white-space: nowrap;
  }
  .tools {
    flex: 0 1 auto;
    gap: 5px;
    padding: 0 5px 0 9px;
  }
  .narrow {
    display: none;
  }
  .one {
    max-width: 130px;
  }
  .field {
    gap: 6px;
    width: 130px;
    height: 26px;
    padding: 0 8px;
  }
  .field input {
    font-size: 12.5px;
  }
  .lamp {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--ok);
  }
  .lamp.warn {
    background: var(--warn);
  }
  .lamp.bad {
    background: var(--bad);
  }
  .lamp.on {
    background: var(--path);
    animation: beat 1.1s var(--ease) infinite alternate;
  }
  @keyframes beat {
    to {
      opacity: 0.35;
    }
  }
  .main {
    display: grid;
    grid-template: minmax(0, 1fr) / minmax(0, 1fr);
    flex: 1;
    min-height: 0;
  }
  .list {
    position: relative;
    min-width: 0;
    min-height: 0;
  }
  .main :global(aside) {
    border-left: 1px solid var(--line);
  }
  .near {
    grid-template-columns: minmax(0, 1fr) clamp(270px, 36%, 400px);
  }
  form {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px 0 13px;
    border-top: 1px solid var(--line);
    background: var(--surface);
  }
  form label {
    flex: none;
    color: var(--ink-4);
    font: var(--t-control);
  }
  .now label {
    color: var(--path);
  }
  form input {
    flex: 1;
    width: auto;
    font: 400 12.5px/1 var(--mono);
  }
  code {
    font: 500 0.92em/1 var(--mono);
  }

  @container (max-width: 1080px) {
    .tools {
      flex: 1 1 100%;
      border-top: 1px solid var(--line);
    }
    .tools .field {
      flex: 0 1 200px;
      margin-left: auto;
    }
  }
  @container (max-width: 619px) {
    .near {
      grid-template: minmax(0, 1fr) minmax(0, 46%) / minmax(0, 1fr);
    }
    .main :global(aside) {
      max-height: 100%;
      border: 0;
      border-top: 1px solid var(--line);
    }
  }
  @container (max-width: 660px) {
    .wide {
      display: none;
    }
    .narrow {
      display: block;
    }
  }
  @container (max-width: 560px) {
    .one {
      max-width: 84px;
    }
    .whole .num {
      display: none;
    }
    .whole {
      height: auto;
      min-height: var(--h-tool);
      padding-block: 7px;
    }
    .whole b {
      white-space: normal;
    }
  }
</style>
