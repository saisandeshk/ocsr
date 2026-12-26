<script lang="ts">
  // The panel: where you are and what just happened, the track, the picture of memory, the values, and what was printed.
  import {
    ChevronDown,
    ChevronFirst,
    ChevronLast,
    ChevronLeft,
    ChevronRight,
    EllipsisVertical,
    History,
    Pause,
    Play,
    RotateCcw,
    Square,
    TextCursorInput,
    X,
  } from "@lucide/svelte";
  import { tick } from "svelte";
  import { desk } from "../../core/desk.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { pretty, tip } from "../../ui/tip";
  import { onlyDefines } from "../../../../shared/python";
  import { langOf } from "../../../../shared/syntax";
  import { runner } from "../run/run.svelte";
  import Uncalled from "../run/Uncalled.svelte";
  import { amount } from "../run/words";
  import { machine, speeds } from "./machine.svelte";
  import { news } from "./news";
  import Picture from "./Picture.svelte";
  import Printed from "./Printed.svelte";
  import Track from "./Track.svelte";
  import Values from "./Values.svelte";
  let { active }: { active: boolean } = $props();
  let host = $state<HTMLElement>();
  let more = $state<Record<number, boolean>>({});

  const s = $derived(machine.now);
  const t = $derived(machine.timeline);
  const busy = $derived(machine.phase === "building" || machine.phase === "recording");
  const file = $derived(machine.path?.split("/").pop() ?? "");
  const kept = $derived(runner.kept(machine.path));
  const next = $derived(machine.can(runner.path) ? runner.path : machine.path);
  const printed = $derived((void machine.version, !!(t?.printed.length || t?.held(Infinity).length)));
  const crash = $derived(machine.events.find((e) => e.kind === "crash"));
  // How the program ended is said of a program. A test ends with what it found, and that stands above the lines already.
  const note = $derived(
    machine.events.find((e) => e.kind !== "crash" && (e.kind !== "end" || (machine.last && !machine.test))),
  );
  // In Rust and Zig the language's own library is part of the program, and what it keeps would be held against the reader.
  const leaks = $derived(
    (void machine.version, t && !machine.stale && /^c(pp)?$/.test(langOf(machine.path ?? "")) ? t.leaks() : []),
  );
  /** The functions of a program that calls none of them: then there is nothing to watch but a test. */
  const uncalled = $derived(
    (void machine.version, t && machine.phase === "ready" && !machine.test && t.calls.length < 2) &&
      langOf(machine.path ?? "") === "python"
      ? onlyDefines(ide.model(machine.path!)?.getValue() ?? "")
      : [],
  );
  const address = (text: string) => text === "→" || text.startsWith("0x");
  /** In words: what went wrong, what a call gave back, what the last line changed. */
  const says = $derived.by(() => {
    if (!s || !t) return null;
    if (crash) return { text: crash.text, tone: "bad" };
    if (note)
      return {
        text: note.kind === "error" ? `raised ${note.text}` : note.text,
        tone: note.kind === "error" ? "warn" : "",
      };
    const r = s.returned;
    if (r && r.text && !(r.text === "None" && /__init__$/.test(r.name)))
      return {
        text: address(r.text) ? `${r.name} returned an address` : `${r.name} ${r.gave ? "gave" : "returned"} ${r.text}`,
        tone: "",
      };
    const c = t.call(s.step);
    const first = machine.at === 0 || t.call(t.stops[machine.at - 1]) !== c;
    if (first && c.parent >= 0 && t.stops[machine.at - 1] < c.start) return { text: `${c.name} begins`, tone: "" };
    return { text: news(s, machine.changed, /^(c|cpp|rust|zig)$/.test(langOf(s.path))), tone: "" };
  });
  // Recorded to be looked at: the arrow keys work at once.
  let greeted: unknown = null;
  $effect(() => {
    if (active && machine.phase === "ready" && t && greeted !== t) {
      greeted = t;
      void tick().then(() => host?.focus({ preventScroll: true }));
    }
  });

  function key(e: KeyboardEvent) {
    if ((e.target as HTMLElement).closest("input, textarea") || e.ctrlKey || e.metaKey || e.altKey || !s) return;
    const by = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (by) {
      if (e.shiftKey) machine.over(by as 1 | -1);
      else machine.step(by);
    } else if (e.key === "ArrowUp") machine.edge(-1);
    else if (e.key === "ArrowDown") machine.edge(1);
    else if (e.key === "Home") machine.step(-machine.count);
    else if (e.key === "End") machine.step(machine.count);
    else if (e.key === " " && !(e.target as HTMLElement).closest("button")) machine.toggle();
    else if (e.key === "Escape") {
      if (machine.focus) machine.focus = null;
      else ide.editor?.focus();
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }
  const options = (): Item[] =>
    [
      {
        label: "Record again when I save",
        checked: !!desk.ws?.ide.record,
        run: () => desk.set({ ide: { ...desk.ws!.ide, record: !desk.ws!.ide.record } }),
      },
      {
        label: "Give the program its input",
        checked: !!kept.box,
        run: () =>
          runner.keep({ box: !kept.box, stdin: kept.stdin ?? runner.typed.get(machine.path!) ?? "" }, machine.path),
      },
      "line",
      { heading: "Speed" },
      ...speeds.map((x) => ({ label: `${x}×`, checked: machine.speed === x, run: () => (machine.speed = x) })),
      "line",
      { label: "Close the recording", run: () => machine.leave() },
    ] as Item[];
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
<div class="machine" role="region" aria-label="Time machine" tabindex={t ? 0 : -1} bind:this={host} onkeydown={key}>
  {#if t && s && machine.phase !== "failed"}
    <div class="row">
      <span class="go">
        <Button
          look="quiet"
          size="s"
          icon={ChevronFirst}
          label="To the beginning"
          keys="Home"
          disabled={machine.at === 0}
          onclick={() => machine.step(-machine.count)}
        /><Button
          look="quiet"
          size="s"
          icon={ChevronLeft}
          label="One line back"
          keys="ArrowLeft"
          disabled={machine.at === 0}
          onclick={() => machine.step(-1)}
        /><Button
          look="path"
          size="s"
          icon={machine.playing ? Pause : Play}
          label={machine.playing ? "Pause" : "Play"}
          keys="Space"
          onclick={() => machine.toggle()}
        /><Button
          look="quiet"
          size="s"
          icon={ChevronRight}
          label="One line on"
          keys="ArrowRight"
          disabled={machine.last}
          onclick={() => machine.step(1)}
        /><Button
          look="quiet"
          size="s"
          icon={ChevronLast}
          label="To the end"
          keys="End"
          disabled={machine.last}
          onclick={() => machine.step(machine.count)}
        />
      </span>
      <span class="num count" {@attach tip("Moments: each is a line that is about to run")}>
        {machine.at + 1}<i>&nbsp;/ {machine.count}{t.paused || busy ? "+" : ""}</i>
      </span>
      <button class="where cut" onclick={() => ide.open(s.path, { line: s.line })}>
        {s.frames[0]?.name}<i>:{s.line}</i>
      </button>{#if says?.text}<span class={["says cut", says.tone]} role="status">{says.text}</span>{/if}
      <span class="end">
        {#if machine.stale}<Button
            look="path"
            size="s"
            icon={RotateCcw}
            onclick={() => machine.record(machine.path)}
            keys="Mod+Shift+Enter"
          >
            Record again
          </Button>{:else if machine.phase === "recording" && machine.long}<Button
            size="s"
            icon={Square}
            label="It is still running. This ends it and keeps what it has done"
            keys=" "
            onclick={() => machine.stop()}
          >
            Stop
          </Button>{:else if t.paused}<Button size="s" onclick={() => machine.more()}>Record more</Button>{:else}<Button
            look="quiet"
            size="s"
            icon={RotateCcw}
            label={busy ? "Recording" : `Record ${next?.split("/").pop() ?? file} again`}
            keys="Mod+Shift+Enter"
            {busy}
            onclick={() => machine.record(next)}
          />{/if}
        <Menu items={options} align="end" width={230}>
          {#snippet button({ toggle })}<Button
              look="quiet"
              size="s"
              icon={EllipsisVertical}
              label="More"
              onclick={toggle}
            />{/snippet}
        </Menu>
      </span>
    </div>
    {#if machine.stale}<p class="stale">
        The code has changed since this was recorded, so its lines are not marked any more.
      </p>{/if}
    {#if uncalled.length}<Uncalled path={machine.path!} list={uncalled} trace />{/if}
    {#if machine.test}{const w = $derived(machine.test)}
      <p class="test">
        <span class="label">Test</span><b class="cut">{w.name}</b>{#if w.got !== undefined}<span class="cut">
            gave <code>{w.got.slice(0, 200)}</code>, expected <code class="want">{(w.want ?? "").slice(0, 200)}</code>
          </span>{:else if w.error}<span class="cut">{w.error}</span>{/if}<button
          aria-label="Record the program itself"
          {@attach tip("Record the program itself")}
          onclick={() => machine.record(machine.path, null)}
        >
          <X size={12} />
        </button>
      </p>{/if}
    {#if leaks.length}<p class="leaks">
        <span class="label">Never freed</span>{#each leaks.slice(0, 3) as l}<button
            class="cut"
            {@attach tip("Go to where it was asked for")}
            onclick={() => {
              machine.pause();
              machine.goStep(l.step);
            }}
          >
            {amount(l.bytes)}{l.count > 1 ? ` in ${l.count} blocks` : ""}<i>&nbsp;{l.name}:{l.line}</i>
          </button>{/each}{#if leaks.length > 3}<i>and {leaks.length - 3} more</i>{/if}
      </p>{/if}
    {#if kept.box && !machine.test}<label class="box">
        <TextCursorInput size={13} /><textarea
          rows="2"
          spellcheck="false"
          placeholder="What the program reads, line by line"
          value={kept.stdin ?? ""}
          oninput={(e) => runner.keep({ stdin: e.currentTarget.value }, machine.path)}></textarea>
      </label>{/if}
    <Track />
    <div class={["body", { quiet: !printed }]}>
      <div class="values">
        <h3>Values</h3>
        {#each s.frames as f, i (f.call)}{const open = $derived(
            more[f.call] ?? (i < 2 || s.frames.length < 5 || i === s.frames.length - 1),
          )}
          {#if s.gap && i === s.gap.after}<p class="gap">{s.gap.count} more calls in between</p>{/if}
          {#if s.frames.length > 1 || f.name !== "main"}<div class={["call", { top: i === 0 }]}>
              <button
                class="fold"
                aria-expanded={open}
                aria-label={open ? "Fold" : "Unfold"}
                onclick={() => (more[f.call] = !open)}
              >
                <ChevronDown size={12} />
              </button><button class="name cut" onclick={() => ide.open(f.path, { line: f.line })}>
                {f.name}
              </button>{#if !open}<span class="brief cut">
                  {f.vars
                    .slice(0, 4)
                    .map((v) => `${v.name}=${v.text}`)
                    .join("  ")}
                </span>{/if}<small>{f.line}</small>
            </div>{/if}
          {#if open}<Values rows={f.vars} way={f.name} />{#if f.result && f.result !== "None"}<p class="gives">
                returns <b>{address(f.result) ? "an address" : f.result}</b>
              </p>{/if}{/if}
        {/each}
        {#if s.globals.length}<div class="call"><span class="fold"></span><span class="name">Global</span></div>
          <Values rows={s.globals} way="global" />{/if}
      </div>
      <div class="art"><Picture /></div>
      {#if printed}<div class="out"><Printed /></div>{/if}
    </div>
  {:else if machine.phase === "failed"}
    <div class="wait" role="alert">
      <p>{machine.message}</p>
      {#if machine.log}<pre>{machine.log.replace(/\x1b\[[\d;]*m/g, "").slice(0, 6000)}</pre>{/if}
      <p class="ways">
        <Button icon={RotateCcw} onclick={() => machine.record(next)} keys="Mod+Shift+Enter">
          Record again
        </Button>{#if machine.test}<Button onclick={() => machine.record(machine.path, null)}>
            Record the program itself
          </Button>{/if}
      </p>
    </div>
  {:else if busy}<div class="wait late"><p>Recording {file}</p></div>
  {:else}<Blank title="Record a run, then move through it both ways">
      {machine.can(next)
        ? "Every line that ran, every value it changed, and a picture of what is in memory."
        : "It records C, C++, Rust, Zig and Python. Open such a file first."}{#snippet action()}<Button
          look="path"
          icon={History}
          disabled={!machine.can(next)}
          onclick={() => machine.record(next)}
        >
          <span class="cut">
            Record {!next ? "a program" : /\.(h|hh|hpp|hxx|inc)$/.test(next) ? "its program" : next.split("/").pop()}
          </span>{#if machine.can(next)}<kbd>
              {pretty("Mod+Shift+Enter")}
            </kbd>{/if}
        </Button>{/snippet}
    </Blank>{/if}
</div>

<style>
  .machine {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-height: 0;
    container-type: size;
    outline: none;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px;
    border-bottom: 1px solid var(--line);
    min-width: 0;
  }
  .go {
    display: flex;
    align-items: center;
    gap: 1px;
  }
  .end {
    display: flex;
    align-items: center;
    gap: 1px;
    margin-left: auto;
  }
  i {
    font-style: normal;
    color: var(--ink-4);
  }
  .count {
    flex: none;
    min-width: 58px;
    color: var(--ink);
    font-size: 12px;
    line-height: 20px;
  }
  .where {
    flex: none;
    max-width: 32%;
    color: var(--ink);
    font: 500 12.5px/1 var(--mono);
    line-height: 20px;
  }
  .where:hover {
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  .says {
    color: var(--ink-3);
    font: 400 12.5px/20px var(--mono);
  }
  .says.bad {
    color: var(--bad);
    font-weight: 600;
  }
  .says.warn {
    color: var(--warn);
  }
  .test {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    height: 28px;
    padding: 0 6px 0 13px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    color: var(--ink-3);
    font-size: 12.5px;
  }
  .test b {
    flex: none;
    max-width: 40%;
    color: var(--ink);
    font-weight: 550;
  }
  code {
    color: var(--bad);
    font: 500 12px/1 var(--mono);
  }
  .want {
    color: var(--ok);
  }
  .test button {
    display: grid;
    place-items: center;
    flex: none;
    width: 20px;
    height: 20px;
    margin-left: auto;
    border-radius: 4px;
    color: var(--ink-4);
  }
  .test button:hover {
    background: var(--press);
    color: var(--ink);
  }
  .leaks {
    display: flex;
    align-items: center;
    gap: 14px;
    flex: none;
    height: 28px;
    padding: 0 13px;
    border-bottom: 1px solid var(--line);
    overflow: hidden;
    white-space: nowrap;
  }
  .leaks button {
    flex: 0 1 auto;
    color: var(--warn);
    font: 500 12px/20px var(--mono);
  }
  .leaks button:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .leaks > * {
    flex: none;
  }
  .stale {
    flex: none;
    padding: 6px 13px;
    border-bottom: 1px solid var(--line);
    color: var(--warn);
    font-size: 12.5px;
  }
  .box {
    display: flex;
    gap: 8px;
    flex: none;
    padding: 7px 10px 7px 13px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-4);
  }
  textarea {
    flex: 1;
    resize: vertical;
    border: 0;
    background: none;
    color: var(--ink);
    outline: none;
    font: 400 12.5px/1.5 var(--mono);
  }
  .body {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(200px, 27%) minmax(0, 1fr) minmax(150px, 21%);
    border-top: 1px solid var(--line);
  }
  .body.quiet {
    grid-template-columns: minmax(200px, 27%) minmax(0, 1fr);
  }
  .body > div {
    min-width: 0;
    min-height: 0;
  }
  .values {
    overflow: auto;
    padding-bottom: 10px;
  }
  .art,
  .out {
    border-left: 1px solid var(--line);
  }
  h3 {
    display: none;
  }
  .call {
    position: sticky;
    z-index: 1;
    top: 0;
    display: flex;
    align-items: center;
    gap: 4px;
    height: 25px;
    padding: 0 10px 0 8px;
    background: var(--bg);
    color: var(--ink-3);
    font: 500 12px/1 var(--mono);
  }
  .call:not(:first-of-type) {
    margin-top: 3px;
  }
  .top {
    color: var(--ink);
  }
  .call .name {
    flex: 0 1 auto;
    line-height: 20px;
  }
  .call button.name:hover {
    color: var(--ink);
  }
  .call small {
    margin-left: auto;
    color: var(--ink-4);
    font: inherit;
    font-weight: 400;
  }
  .fold {
    display: grid;
    place-items: center;
    flex: none;
    width: 14px;
    height: 18px;
    color: var(--ink-4);
  }
  .fold[aria-expanded="false"] :global(svg) {
    rotate: -90deg;
  }
  .brief {
    flex: 1;
    margin-left: 6px;
    color: var(--ink-4);
    font-weight: 400;
    line-height: 20px;
  }
  .gap,
  .gives {
    padding: 2px 13px 4px 27px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .gives b {
    color: var(--ink-2);
    font: 500 12.5px/1 var(--mono);
  }
  .wait {
    display: grid;
    align-content: center;
    justify-items: start;
    gap: 9px;
    height: 100%;
    padding: 16px 26px;
    overflow: auto;
    color: var(--ink-2);
  }
  .ways {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    margin-top: 5px;
  }
  .late {
    opacity: 0;
    animation: come 0.2s 0.35s forwards;
  }
  @keyframes come {
    to {
      opacity: 1;
    }
  }
  .wait pre {
    max-width: 100%;
    max-height: 40cqh;
    overflow: auto;
    color: var(--ink-3);
    font: 400 12px/1.5 var(--mono);
  }
  /* Beside the editor: the picture above, the values and the output under it. */
  @container (width < 700px) {
    .body,
    .body.quiet {
      grid-template: minmax(0, 1.25fr) minmax(0, 1fr) / minmax(0, 1fr) minmax(0, 0.8fr);
    }
    .body.quiet {
      grid-template-columns: minmax(0, 1fr);
    }
    .art {
      grid-row: 1;
      grid-column: 1 / -1;
      border-left: 0;
      border-bottom: 1px solid var(--line);
    }
    .where {
      max-width: 24%;
    }
  }
  @container (width < 460px) {
    .body {
      grid-template: minmax(0, 1.2fr) minmax(0, 1fr) minmax(0, 0.5fr) / minmax(0, 1fr);
    }
    .out {
      border-left: 0;
      border-top: 1px solid var(--line);
    }
    .says {
      display: none;
    }
  }
  @container (width >= 700px) and (height < 260px) {
    .row {
      height: 30px;
    }
  }
</style>
