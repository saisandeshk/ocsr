<script lang="ts">
  // Where the program stands and why, what its variables hold, who called whom, and a place to ask it questions.
  import {
    ArrowDownToLine,
    ArrowRight,
    ArrowUpFromLine,
    CornerDownRight,
    Pause,
    Play,
    Plus,
    RotateCcw,
    Square,
    X,
  } from "@lucide/svelte";
  import { onMount, tick } from "svelte";
  import type { Point, Wait } from "../../../../shared/debug";
  import { commands, keysOf } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { look, prefs } from "../../core/prefs.svelte";
  import { ide } from "../../ide/ide.svelte";
  import { arrows } from "../../ui/strip";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { fileAt } from "../terminal/paths";
  import { Screen } from "../terminal/screen";
  import { dbg } from "./debugger.svelte";
  import Tree from "./Tree.svelte";
  let { active }: { active: boolean } = $props();
  let host = $state<HTMLElement>();
  let screen = $state.raw<Screen>();
  let side = $state<"program" | "ask">("program");
  let text = $state("");
  let watching = $state("");
  let box = $state<HTMLElement>();
  let line = $state<HTMLInputElement>();
  let past: string[] = [];
  let back = 0;
  const s = $derived(dbg.state);
  const shot = $derived(dbg.shot);
  // A panic or an abort is deep in a library. What is of interest there is the first call of one's own.
  let unfolded = $state(false);
  const deep = $derived(shot?.frames.findIndex((f) => f.mine) ?? 0);
  const folded = $derived(!unfolded && deep > 2 && shot!.frame >= deep ? deep : 0);
  $effect(() => {
    if (s.phase === "building" || s.phase === "starting") unfolded = false;
  });
  const stopped = $derived(dbg.stopped);
  const many = $derived((shot?.threads.length ?? 0) > 1);
  const name = $derived(s.path?.split("/").pop() ?? "");
  const says = $derived(
    s.phase === "idle"
      ? ""
      : s.phase === "building"
        ? "Building"
        : s.phase === "starting"
          ? "Starting"
          : s.phase === "running"
            ? s.waiting === "input"
              ? "Waiting for input"
              : s.waiting === "threads"
                ? "Its threads are waiting"
                : "Running"
            : s.phase === "stopped"
              ? (shot?.title ?? "Paused")
              : (s.title ?? "Ended"),
  );
  const detail = $derived(s.phase === "stopped" ? shot?.detail : s.phase === "ended" ? s.detail : undefined);
  const bad = $derived(s.phase === "stopped" ? shot?.bad : s.bad);
  onMount(() => {
    const t = new Screen(host!, {
      label: "What the program prints",
      keep: (c) => Object.values(commands).some((x) => x.group === "Debug" && keysOf(x.id).split(" ").includes(c)),
      onInput: (x) => dbg.tell({ do: "input", data: x }),
      onSize: (cols, rows) => dbg.tell({ do: "size", cols, rows }),
      onDrawn: () => {},
      find: (p) => fileAt(p),
      open: (at) => void ide.open(at.path, at),
    });
    screen = t;
    const leave = dbg.attach({
      write: (x, all) => {
        if (all) t.term.reset();
        if (x) t.write(x);
      },
      size: () => [t.term.cols, t.term.rows],
      focus: () => {
        side = "program";
        void tick().then(() => t.focus());
      },
    });
    return () => {
      leave();
      t.end();
    };
  });
  $effect(() => screen?.front(active && side === "program"));
  $effect(() => {
    look.dark;
    prefs.fontSize;
    desk.ws?.path;
    screen?.look();
  });
  $effect(() => {
    void dbg.lines.length;
    void tick().then(() => box?.scrollTo({ top: box.scrollHeight }));
  });
  let heard = 0;
  $effect(() => {
    const n = dbg.lines.at(-1)?.id ?? 0;
    if (n > heard && dbg.lines.at(-1)?.kind !== "asked" && dbg.live) side = "ask";
    heard = n;
  });
  function key(e: KeyboardEvent) {
    if (e.key === "Enter") {
      e.preventDefault();
      if (!text.trim()) return;
      past.push(text);
      back = past.length;
      void dbg.say(text);
      text = "";
    } else if (e.key === "ArrowUp" && back > 0) {
      e.preventDefault();
      text = past[--back];
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      back = Math.min(past.length, back + 1);
      text = past[back] ?? "";
    }
  }
  const of = (p: Point) =>
    p.kind === "line"
      ? `${p.path!.split("/").pop()}:${dbg.status[p.id]?.line ?? p.line}`
      : p.kind === "function"
        ? `${p.name}()`
        : p.kind === "data"
          ? p.expr!
          : p.name!;
  const when = (p: Point) =>
    p.kind === "function"
      ? "when it is called"
      : p.kind === "data"
        ? "when it changes"
        : p.kind === "exception" || p.kind === "signal"
          ? ""
          : p.log
            ? `prints ${p.log}`
            : p.if
              ? `when ${p.if}`
              : p.hits
                ? `the ${p.hits} time`
                : "";
  const waits = (w: Wait) =>
    w.kind === "lock"
      ? `waits for ${w.what ?? "a lock"}${w.by ? `, which thread ${w.by} holds` : ""}`
      : w.kind === "join"
        ? `waits for ${w.by ? `thread ${w.by}` : "another thread"} to end`
        : w.kind === "input"
          ? "waits for input"
          : `waits for a ${w.kind}`;
  const unset = $derived(shot?.locals.filter((v) => v.remark && v.text === "not set yet") ?? []);
  const set = $derived(shot?.locals.filter((v) => !unset.includes(v)) ?? []);
  const add = (): Item[] => [
    {
      label: "When a function is called",
      run: () => (dbg.edit = { id: crypto.randomUUID().slice(0, 8), kind: "function", name: "" }),
    },
    {
      label: "When a value changes",
      disabled: s.can ? !s.can.data : false,
      run: () => (dbg.edit = { id: crypto.randomUUID().slice(0, 8), kind: "data", expr: "" }),
    },
    ...((s.can?.exceptions.length
      ? [
          { heading: "When it throws" },
          ...s.can.exceptions.map((x) => {
            const had = dbg.points.find((p) => p.kind === "exception" && p.name === x.name);
            return {
              label: x.label,
              checked: !!had,
              run: () =>
                had ? dbg.drop(had) : dbg.put({ id: "exception-" + x.name, kind: "exception", name: x.name }),
            };
          }),
        ]
      : []) as Item[]),
  ];
  const more = (): Item[] => [
    { label: "Global variables", checked: !!dbg.kept.globals, run: () => dbg.show("globals", !dbg.kept.globals) },
    {
      label: "Registers",
      checked: !!dbg.kept.registers,
      disabled: s.can ? !s.can.registers : false,
      run: () => dbg.show("registers", !dbg.kept.registers),
    },
    {
      label: "Machine code",
      checked: !!dbg.kept.code,
      disabled: s.can ? !s.can.registers : false,
      run: () => dbg.show("code", !dbg.kept.code),
    },
    { label: "Step into libraries", checked: !!dbg.kept.library, run: () => dbg.show("library", !dbg.kept.library) },
  ];
</script>

{#snippet controls()}
  {#if s.phase === "running" || s.phase === "starting"}<Button
      look="path"
      size="s"
      icon={Pause}
      label="Pause"
      keys="F6"
      onclick={() => dbg.pause()}
    />{:else}<Button
      look="path"
      size="s"
      icon={Play}
      label={stopped ? "Go on" : `Debug ${name}`}
      keys="F5"
      disabled={s.phase === "building"}
      onclick={() => (stopped ? dbg.go("continue") : dbg.launch())}
    />{/if}
  <Button
    look="quiet"
    size="s"
    icon={CornerDownRight}
    label="Next line, over any call"
    keys="F10"
    disabled={!stopped}
    onclick={() => dbg.go("over")}
  /><Button
    look="quiet"
    size="s"
    icon={ArrowDownToLine}
    label="Into the call"
    keys="F11"
    disabled={!stopped}
    onclick={() => dbg.go("into")}
  /><Button
    look="quiet"
    size="s"
    icon={ArrowUpFromLine}
    label="Out of this function"
    keys="Shift+F11"
    disabled={!stopped}
    onclick={() => dbg.go("out")}
  />
{/snippet}
{#snippet ends()}<Button
    look="quiet"
    size="s"
    icon={RotateCcw}
    label="From the beginning"
    keys="Mod+Shift+F5"
    disabled={s.phase === "idle"}
    onclick={() => dbg.restart()}
  /><Button
    look="quiet"
    size="s"
    icon={Square}
    label="Stop"
    keys="Shift+F5"
    disabled={!dbg.live}
    onclick={() => dbg.stop()}
  />
{/snippet}
<div class="debug">
  {#if s.phase !== "idle"}<div class="row">
      <span class="go">{@render controls()}</span><i
        class={[
          "lamp",
          {
            on: s.phase === "running" || s.phase === "building" || s.phase === "starting",
            bad,
            ok: s.phase === "ended" && !bad,
            here: s.phase === "stopped" && !bad,
          },
        ]}
      ></i><b class="cut" role="status">{says}</b>{#if detail}<span
          class="detail cut"
          {@attach tip(detail.length > 60 ? detail : "")}
        >
          {detail}
        </span>{/if}{#if dbg.away}<span class="away">Connecting again</span>{/if}<span class="end">
        {@render ends()}
      </span>
    </div>{/if}
  <div class={["body", { idle: s.phase === "idle" }]}>
    {#if s.phase === "idle"}<Blank title="Stop a program in the middle and look around">
        Click beside a line number to choose where. Without a choice it stops at the first line.{#snippet action()}<Button
            look="path"
            icon={Play}
            onclick={() => dbg.launch()}
          >
            <span class="cut">Debug {ide.active?.split("/").pop() ?? "this file"}</span><kbd>F5</kbd>
          </Button>{/snippet}
      </Blank>
    {:else}<div class="col values">
        <h3 class="label">
          <span>Variables</span><Menu items={more} align="end" width={210}>
            {#snippet button({ toggle })}<button class="opt" onclick={toggle}>Show</button>{/snippet}
          </Menu>
        </h3>
        {#if shot && stopped}{#if shot.returned}<Tree rows={[shot.returned]} fixed />{/if}<Tree
            rows={set}
          />{#if unset.length}<p class="unset">
              Not set yet: <span>{unset.map((v) => v.name).join(", ")}</span>
            </p>{:else if !set.length}<p class="none">Nothing here has a name.</p>{/if}
          {#if Array.isArray(shot.globals)}<h3 class="label"><span>Global</span></h3>
            <Tree rows={shot.globals} />{/if}{#if shot.registers}<h3 class="label"><span>Registers</span></h3>
            <Tree rows={shot.registers} />{/if}{#if shot.code}<h3 class="label"><span>Machine code</span></h3>
            <div class="code">
              {#each shot.code.rows as r (r.at)}<div class={{ now: r.at === shot.code.pc }}>
                  <span>{r.at}</span>{r.text}
                </div>{/each}
            </div>{/if}
        {:else}<p class="none">{dbg.live ? "They are shown when the program stands still." : ""}</p>{/if}
        <h3 class="label"><span>Watched</span></h3>
        {#if shot && stopped}{#each shot.watches as w, i (w.id)}<div class="watched">
              <div><Tree rows={[w]} fixed /></div>
              <button aria-label="Stop watching" onclick={() => dbg.unwatch(dbg.watches[i])}><X size={12} /></button>
            </div>{/each}{:else}{#each dbg.watches as w (w)}<div class="watched">
              <div class="w">{w}</div>
              <button aria-label="Stop watching" onclick={() => dbg.unwatch(w)}><X size={12} /></button>
            </div>{/each}{/if}
        <form
          onsubmit={(e) => {
            e.preventDefault();
            dbg.watch(watching);
            watching = "";
          }}
        >
          <Plus size={12} /><input
            bind:value={watching}
            placeholder="Any expression, such as n * 2"
            aria-label="Watch an expression"
            spellcheck="false"
          />
        </form>
      </div>{/if}
    <div class="col calls">
      {#if shot && stopped}{#if many}<h3 class="label"><span>Threads</span></h3>
          {#each shot.threads as t (t.id)}<button
              class={["item", "thread", { sel: t.id === shot.thread, tied: shot.knot?.includes(t.id) }]}
              onclick={() => dbg.pick({ thread: t.id })}
            >
              <span class="who">{t.id}</span><span class="cut">{t.where ?? t.top ?? t.name}</span>{#if t.path}<small
                  class="cut"
                >
                  {t.path.split("/").pop()}:{t.line}
                </small>{/if}{#if t.waits}<em>{waits(t.waits)}</em>{/if}
            </button>{/each}{/if}
        <h3 class="label"><span>Calls</span></h3>
        {#if folded}<button class="item faint" onclick={() => (unfolded = true)}>
            {folded} calls inside libraries
          </button>{/if}{#each shot.frames.slice(folded) as f (f.level)}<button
            class={["item", { sel: f.level === shot.frame, theirs: !f.mine }]}
            onclick={() => dbg.pick({ frame: f.level })}
          >
            <span class="cut">
              {f.name}{#if f.args?.length}<span class="args">
                  ({f.args.map(([n, v]) => `${n}=${v}`).join(", ")})
                </span>{/if}
            </span><small class="cut">
              {f.path || f.file ? `${(f.path ?? f.file)!.split("/").pop()}:${f.line}` : (f.library ?? "")}
            </small>
          </button>{/each}{#if shot.deeper}<button
            class="item faint"
            onclick={() => dbg.ask({ do: "show", depth: shot!.frames.length + 200 })}
          >
            Show more calls
          </button>{/if}{/if}
      <h3 class="label">
        <span>Breakpoints</span><Menu items={add} align="end" width={230}>
          {#snippet button({ toggle })}<button class="opt" onclick={toggle}>Add</button>{/snippet}
        </Menu>
      </h3>
      {#each dbg.points as p (p.id)}{const st = $derived(dbg.status[p.id])}
        <div class={["item point_", { off: p.off, lost: st && !st.ok }]}>
          <input
            type="checkbox"
            checked={!p.off}
            aria-label="Stop here"
            onchange={(e) => dbg.put({ ...p, off: !e.currentTarget.checked || undefined })}
          /><button
            class="cut"
            onclick={() => (p.path ? void ide.open(p.path, { line: st?.line ?? p.line }) : (dbg.edit = { ...p }))}
            {@attach tip(st && !st.ok ? (st.why ?? "It could not be set.") : "")}
          >
            {of(p)}<small> {when(p)}</small>
          </button>{#if st?.hits}<span class="num">{st.hits}×</span>{/if}<button
            class="x"
            aria-label="Remove"
            onclick={() => dbg.drop(p)}
          >
            <X size={12} />
          </button>
        </div>{:else}<p class="none">Click beside a line number, or press F9.</p>{/each}
    </div>
    <div class={["col out", { hidden: s.phase === "idle" }]}>
      <div class="tabs" role="tablist" aria-label="Output" {@attach arrows}>
        <button
          role="tab"
          tabindex={side === "program" ? 0 : -1}
          aria-selected={side === "program"}
          onclick={() => (side = "program")}
        >
          Program
        </button><button
          role="tab"
          tabindex={side === "ask" ? 0 : -1}
          aria-selected={side === "ask"}
          onclick={() => {
            side = "ask";
            void tick().then(() => line?.focus());
          }}
        >
          Console{#if side !== "ask" && dbg.lines.length}<i></i>{/if}
        </button>
      </div>
      <div class="term" hidden={side !== "program"} bind:this={host}></div>
      {#if side === "ask"}<div class="ask">
          <div class="lines" bind:this={box}>
            {#each dbg.lines as l (l.id)}<div class={l.kind}>
                {#if l.value}<Tree rows={[l.value]} fixed />{:else}{l.text}{/if}
              </div>{:else}<p class="none">
                Ask for any value, or change one: total = 5.{#if s.can?.commands}{" "}gdb's own commands work too.{/if}
              </p>{/each}
          </div>
          <label>
            <ArrowRight size={12} /><input
              bind:this={line}
              bind:value={text}
              onkeydown={key}
              placeholder="An expression"
              aria-label="Ask the program"
              spellcheck="false"
              autocomplete="off"
            />
          </label>
        </div>{/if}
    </div>
  </div>
</div>

<style>
  .debug {
    display: flex;
    flex-direction: column;
    height: 100%;
    container-type: inline-size;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 9px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px;
    border-bottom: 1px solid var(--line);
    min-width: 0;
  }
  .go {
    display: flex;
    gap: 1px;
    margin-right: 4px;
  }
  b {
    flex: 0 1 auto;
    color: var(--ink);
    font: var(--t-strong);
  }
  .detail {
    flex: 0 2 auto;
    color: var(--ink-3);
  }
  .end {
    display: flex;
    align-items: center;
    gap: 1px;
    margin-left: auto;
  }
  .away {
    color: var(--warn);
    font-size: 12px;
  }
  .lamp {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--ink-4);
  }
  .lamp.ok {
    background: var(--ok);
  }
  .lamp.here {
    background: var(--path);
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
  .body {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr) minmax(0, 1.1fr);
  }
  .idle {
    grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
  }
  .col {
    min-width: 0;
    min-height: 0;
    overflow: auto;
    padding-bottom: 10px;
  }
  .col + .col {
    border-left: 1px solid var(--line);
  }
  .out {
    display: flex;
    flex-direction: column;
    padding: 0;
    overflow: hidden;
  }
  .hidden {
    position: absolute;
    visibility: hidden;
    width: 300px;
    height: 100px;
  }
  h3 {
    position: sticky;
    z-index: 2;
    top: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 28px;
    padding: 0 6px 0 13px;
    background: var(--bg);
  }
  .opt {
    height: 21px;
    padding: 0 7px;
    border-radius: 5px;
    color: var(--ink-4);
    font: 450 11.5px/1 var(--sans);
    letter-spacing: 0;
    text-transform: none;
  }
  .opt:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .none {
    padding: 3px 13px 8px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .unset {
    padding: 1px 13px 7px 30px;
    color: var(--ink-4);
    font-size: 12.5px;
    line-height: 20px;
  }
  .unset span {
    font: 400 12.5px/20px var(--mono);
  }

  .item {
    position: relative;
    display: flex;
    align-items: baseline;
    gap: 8px;
    width: 100%;
    min-height: 24px;
    padding: 0 10px 0 13px;
    color: var(--ink-2);
    font: 400 12.5px/24px var(--mono);
    text-align: left;
  }
  .item:hover {
    background: var(--hover);
  }
  .item small {
    flex: none;
    max-width: 55%;
    margin-left: auto;
    color: var(--ink-4);
    font: 400 11.5px/1.4 var(--mono);
  }
  .sel {
    --ink-4: var(--ink-3);
    background: var(--path-soft);
    color: var(--ink);
  }
  .sel::before {
    content: "";
    position: absolute;
    left: 0;
    top: 3px;
    bottom: 3px;
    width: 2px;
    background: var(--path);
  }
  .theirs {
    color: var(--ink-4);
  }
  .args {
    color: var(--ink-4);
  }
  .who {
    flex: none;
    min-width: 14px;
    color: var(--ink-4);
  }
  .thread {
    flex-wrap: wrap;
    row-gap: 0;
    padding-bottom: 1px;
  }
  .thread .cut {
    flex: 1;
  }
  em {
    flex: 1 0 100%;
    margin: -3px 0 3px;
    padding-left: 22px;
    color: var(--ink-3);
    font: 400 12px/18px var(--sans);
  }
  .tied em {
    color: var(--bad);
  }
  .point_ {
    align-items: center;
  }
  .point_ button.cut {
    flex: 1;
    color: inherit;
    font: inherit;
    text-align: left;
  }
  .point_ small {
    max-width: none;
    margin-left: 5px;
    font-family: var(--sans);
  }
  .point_ input {
    appearance: none;
    flex: none;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--bad);
  }
  .point_.off input,
  .point_ input:not(:checked) {
    background: none;
    box-shadow: inset 0 0 0 1.5px var(--ink-4);
  }
  .off,
  .lost {
    color: var(--ink-4);
  }
  .lost input {
    background: none;
    box-shadow: inset 0 0 0 1.5px var(--bad);
  }
  .x {
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
    border-radius: 4px;
    color: var(--ink-4);
    opacity: 0;
  }
  .point_:hover .x,
  .x:focus-visible {
    opacity: 1;
  }
  .x:hover {
    background: var(--press);
    color: var(--ink);
  }
  .watched {
    position: relative;
  }
  .watched > button {
    position: absolute;
    right: 5px;
    top: 2px;
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
    border-radius: 4px;
    background: var(--bg);
    color: var(--ink-4);
    opacity: 0;
  }
  .watched:hover > button {
    opacity: 1;
  }
  .w {
    padding: 0 13px 0 29px;
    color: var(--ink-4);
    font: 400 12.5px/22px var(--mono);
  }
  form,
  label {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 26px;
    padding: 0 10px 0 12px;
    color: var(--ink-4);
  }
  form input,
  label input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 12.5px/1 var(--mono);
  }
  input::placeholder {
    font-family: var(--sans);
  }
  .code {
    font: 400 12px/19px var(--mono);
    color: var(--ink-3);
    white-space: pre;
  }
  .code > div {
    padding: 0 13px;
  }
  .code span {
    margin-right: 14px;
    color: var(--ink-4);
  }
  .now {
    background: var(--path-soft);
    color: var(--ink);
  }
  .tabs {
    display: flex;
    flex: none;
    height: 28px;
    padding: 0 6px;
  }
  .tabs button {
    position: relative;
    padding: 0 7px;
    border-radius: 6px;
    outline-offset: -2px;
    color: var(--ink-4);
    font: 450 12px/1 var(--sans);
  }
  .tabs button:hover,
  .tabs [aria-selected="true"] {
    color: var(--ink);
  }
  .tabs i {
    display: inline-block;
    width: 5px;
    height: 5px;
    margin-left: 6px;
    border-radius: 50%;
    background: var(--path);
    vertical-align: 1px;
  }
  .term {
    flex: 1;
    min-height: 0;
    padding: 2px 0 2px 13px;
  }
  .ask {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  .lines {
    flex: 1;
    min-height: 0;
    overflow: auto;
    font: 400 12.5px/20px var(--mono);
  }
  .lines > div {
    padding: 0 13px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .lines > div:has(:global(.row)) {
    padding: 0;
  }
  .lines .asked {
    color: var(--ink-4);
  }
  .lines .note {
    color: var(--info);
  }
  .lines .bad {
    color: var(--bad);
  }
  label {
    border-top: 1px solid var(--line);
    height: 30px;
  }
  @container (width < 820px) {
    .body {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      grid-template-rows: minmax(0, 1fr) minmax(90px, 0.7fr);
    }
    .out {
      grid-column: 1 / -1;
      border-left: 0 !important;
      border-top: 1px solid var(--line);
    }
    .idle {
      grid-template-rows: 1fr;
    }
  }
  @container (width < 470px) {
    .detail {
      display: none;
    }
    .body {
      display: block;
      overflow: auto;
    }
    .col {
      overflow: visible;
      border-left: 0 !important;
    }
    .out {
      height: 200px;
    }
  }
</style>
