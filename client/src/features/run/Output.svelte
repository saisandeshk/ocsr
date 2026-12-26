<script lang="ts">
  // What a run prints, and above it how the run went: in words, where it stopped, and the lesson that explains it.
  import {
    BookOpen,
    Bug,
    ChartLine,
    ChartSpline,
    Hand,
    ScanSearch,
    SquareTerminal,
    TextCursorInput,
  } from "@lucide/svelte";
  import { onMount } from "svelte";
  import type { Frame } from "../../../../shared/types";
  import { onlyDefines } from "../../../../shared/python";
  import { can, run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { emit } from "../../core/events.svelte";
  import { look, prefs, setPref } from "../../core/prefs.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty } from "../../ui/tip";
  import { languages } from "../languages/languages.svelte";
  import Find from "../terminal/Find.svelte";
  import { fileAt, folder } from "../terminal/paths";
  import { Screen } from "../terminal/screen";
  import Curves from "./Curves.svelte";
  import { former } from "./former";
  import { hintFor } from "./hints";
  import { runner } from "./run.svelte";
  import Uncalled from "./Uncalled.svelte";
  import { amount, code, took } from "./words";
  let { active }: { active: boolean } = $props();
  let host: HTMLElement;
  let screen = $state.raw<Screen>();
  let finding = $state(false);
  let now = $state(0);
  let started = $state(0);
  const s = $derived(runner.state);
  const done = $derived(s?.phase === "done");
  const kept = $derived(runner.kept());
  const crash = $derived(done ? s?.crash : undefined);
  const mine = $derived((crash?.frames || []).filter((f) => f.path));
  const hint = $derived(done && s ? hintFor(s) : null);
  /** What became of something a library no longer has. */
  const instead = $derived.by(() => {
    const p = done && s?.lang === "python" && s.problems?.find((p) => p.severity === "error");
    return p ? former(`${p.code}: ${p.message}`) : null;
  });
  /** Why nothing was printed, when the program only says what its functions do. */
  const uncalled = $derived(
    done && s?.ok && s.lang === "python" && /printed nothing/.test(s.message ?? "")
      ? onlyDefines(ide.model(s.path)?.getValue() ?? "")
      : [],
  );
  const native = $derived(s && ["c", "cpp"].includes(s.lang));
  const check = $derived(
    done &&
      native &&
      !kept.options?.sanitize &&
      ["SIGSEGV", "SIGABRT", "SIGBUS"].includes(s?.signal || "") &&
      !/assert|stack overflow|uncaught/i.test(crash?.what || ""),
  );
  const tone = $derived(
    !s || !done
      ? "on"
      : s.ok
        ? "ok"
        : /^Stopped( with Ctrl\+C)?$/.test(s.message || "")
          ? ""
          : s.code && !crash && !s.problems?.length
            ? "warn"
            : /^Finished, but/.test(s.message || "")
              ? "warn"
              : "bad",
  );
  /** The first program of a language may wait for its compiler or its packages to arrive. */
  const comes = $derived(s?.phase === "building" ? languages.tools[s.lang] : undefined);
  const says = $derived(
    !s
      ? ""
      : done
        ? s.message || "Finished"
        : s.phase === "building"
          ? comes && comes.phase !== "failed"
            ? `${comes.phase === "installing" ? "Installing" : "Fetching"} ${comes.what}`
            : "Building"
          : s.waiting
            ? "Waiting for input"
            : s.message || "Running",
  );
  const clock = $derived(!done && s ? Math.max(0, now - (s.phase === "running" ? runner.began : started)) : 0);
  /** Named when it is not the file in front: a header runs its program, and a run stays here while one looks at other files. */
  const other = $derived(s && s.path !== ide.active && s.path.split("/").pop());
  const facts = $derived(
    !s
      ? []
      : [
          other,
          ...(done
            ? [
                s.runMs !== undefined && took(s.runMs),
                s.peakKb && amount(s.peakKb * 1024),
                s.cached || !s.buildMs || s.buildMs < 5 || s.runMs === undefined ? "" : `built in ${took(s.buildMs)}`,
              ]
            : [
                comes?.phase === "downloading" && `${amount(comes.loaded)} of ${amount(comes.total)}`,
                clock > 700 && took(clock, true),
                s.flood && `${amount(s.flood.bytes)} printed so far. The end will show here.`,
              ]),
        ].filter(Boolean),
  );
  let old = "";
  $effect(() => {
    if (s && s.phase === "building" && old !== "building") started = now = performance.now();
    old = s?.phase || "";
  });
  $effect(() => {
    if (!s || done) return;
    const t = setInterval(() => (now = performance.now()), 100);
    return () => clearInterval(t);
  });
  onMount(() => {
    const t = new Screen(host, {
      label: "Output",
      onInput: (text) => {
        if (!runner.busy) return;
        runner.type(text);
        return runner.send({ in: text });
      },
      onSize: (c, r) => runner.send({ size: [c, r] }),
      onDrawn: (n) => runner.send({ drawn: n }),
      find: (p) => fileAt(p, folder(runner.state?.path || "")),
      open: (at) => void ide.open(at.path, at),
      onSearch: () => (finding = true),
    });
    screen = t;
    const leave = runner.attach({
      receive: (d) => t.receive(d),
      size: () => [t.term.cols, t.term.rows],
      focus: () => t.focus(),
      clear: () => t.term.reset(),
      got: (n) => t.got(n),
    });
    return () => {
      leave();
      t.end();
    };
  });
  $effect(() => screen?.front(active));
  $effect(() => {
    look.dark;
    prefs.terminalSize;
    prefs.fontSize;
    desk.ws?.path;
    screen?.look();
  });
  // A program that has ended needs no cursor.
  $effect(() => {
    if (done) screen?.write("\x1b[?25l");
  });
  const failed = $derived(done && !s!.ok && s!.runMs === undefined ? s!.id : "");
  $effect(() => {
    if (failed) screen?.toError();
  });
  const place = (f: Frame) => `${f.path!.split("/").pop()}:${f.line}`;
  const values = (f: Frame) => (f.values || []).filter((v) => v.text.length < 60).slice(0, 5);
</script>

{#snippet words(text: string)}{#each code(text) as [t, isCode]}{#if isCode}<code>
        {t}
      </code>{:else}{t}{/if}{/each}{/snippet}
<div class="out">
  {#if s}
    <div class="row">
      <i class={["lamp", tone]}></i><b class="cut" role="status">{says}</b><span class="num facts cut">
        {facts.join("  ·  ")}
      </span>
      {#if runner.away}<span class="away">
          Connecting again. {runner.stopping
            ? "The program is stopped then."
            : s.phase === "running"
              ? "The program goes on."
              : s.id
                ? "It is built meanwhile."
                : "The program starts then."}
        </span>{/if}
      <span class="end">
        {#if crash && can("debug.start")}<Button
            size="s"
            icon={Bug}
            label="Runs it again and stops where it fails"
            keys=" "
            onclick={() => run("debug.start", { path: s!.path, first: false })}
          >
            Debug
          </Button>{/if}{#if check}<Button
            size="s"
            icon={ScanSearch}
            label="Runs it again with AddressSanitizer, which stops at the first wrong access"
            keys=" "
            onclick={() => {
              runner.option({ sanitize: "address" });
              void runner.run();
            }}
          >
            Check memory
          </Button>{/if}{#if s.plots && !ide.isOpen("plots")}<Button
            size="s"
            icon={ChartSpline}
            onclick={() => runner.showPlots()}
          >
            Plots
          </Button>{/if}
        {#if done && s.ok === false && can("ask.open")}<Button
            look="quiet"
            size="s"
            icon={Hand}
            label="Ask what went wrong"
            onclick={() => emit("ask", { question: "What went wrong?" })}
          />{/if}
        {#if runner.charts.length}<Button
            look="quiet"
            size="s"
            icon={ChartLine}
            label="The numbers it prints, as curves"
            pressed={prefs.curves}
            onclick={() => setPref("curves", !prefs.curves)}
          />{/if}
        {#if s.lang !== "sql"}<Button
            look="quiet"
            size="s"
            icon={TextCursorInput}
            label={kept.box ? "Type the input instead" : "Give the input in a box"}
            pressed={!!kept.box}
            onclick={() => runner.keep({ box: !kept.box })}
          />{/if}
      </span>
    </div>
    {#if crash && (crash.why || mine.length)}
      <div class="crash">
        {#if crash.why}<p>{@render words(crash.why)}</p>{/if}
        {#if mine.length}<ol>
            {#each mine.slice(0, 5) as f, i}<li>
                <button onclick={() => void ide.open(f.path!, { line: f.line, column: f.column })}>
                  <span class="fn cut">{f.name}</span><span class="at">{place(f)}</span>
                </button><span class="vals cut">
                  {#each values(f) as v}<span><i>{v.name}</i> {v.text}</span>{/each}
                </span>
              </li>{/each}{#if mine.length > 5}<li class="faint">and {mine.length - 5} more calls</li>{/if}
          </ol>{/if}
      </div>
    {/if}
    {#if s.offer === "bookshop" && done}<div class="offer">
        <p>These tables belong to the Bookshop, the example database of the Databases course.</p>
        <Button size="s" onclick={() => runner.database("bookshop")}>Load the Bookshop</Button>
      </div>{/if}
    {#if s.missing && done}<div class="offer">
        {#if s.install}<p>
            <code>{s.missing}</code> is not installed here, and the desk knows no package of that name. If it is spelled right,
            install it from a terminal.
          </p>
          <Button size="s" icon={SquareTerminal} onclick={() => runner.byHand(s!.install!)}>Write the command</Button>
        {:else}<p>
            {#each [s.missing, ...(s.more ?? [])] as name, i}{i ? (i === s.more!.length ? " and " : ", ") : ""}<code>
                {name}
              </code>{/each}
            {s.more ? "are" : "is"} not installed here.
          </p>
          <Button size="s" look="path" busy={runner.installing} onclick={() => runner.install()}>
            {runner.installing ? "Installing" : `Install ${s.more ? "them" : "it"} and run again`}
          </Button>{/if}
      </div>{/if}
    {#if s.library && done}<div class="offer">
        <p>
          {#if s.library.startsWith("-m32")}This program is built for 32-bit machines (<code>-m32</code>), and this one
            has no C for them.{:else if s.library.startsWith(":")}<code>{s.library.slice(1)}</code> is not on this machine.{:else if !s.library.startsWith("=")}<code>
              {s.library}
            </code>
            {#if s.libraryName}belongs to {s.libraryName}, which is not on this machine.{:else}is not on this machine.{/if}{/if}
          {#if s.libraryBy === undefined}The desk can {#if s.libraryName || /^[-:=]/.test(s.library)}keep a copy for
              you, from{:else}look for a library that has it, in{/if} the system's own packages. That needs no administrator.{/if}
        </p>
        {#if s.libraryBy === undefined}<Button
            size="s"
            look="path"
            busy={!!runner.library}
            onclick={() => runner.fetch(s!.library!)}
          >
            {runner.library || "Get it and run again"}
          </Button>{:else if s.libraryBy}<Button
            size="s"
            icon={SquareTerminal}
            onclick={() => runner.byHand(s!.libraryBy!)}
          >
            Write the command
          </Button>{/if}
      </div>{/if}
    {#if uncalled.length}<Uncalled path={s.path} list={uncalled} />{/if}
    {#if instead}<div class="offer"><p>{@render words(instead)}</p></div>{/if}
    {#if hint && !instead}<button
        class="hint"
        onclick={() => desk.add({ kind: "lesson", ref: hint.ref, title: hint.lesson })}
      >
        <BookOpen size={14} strokeWidth={1.75} /><span class="cut">
          <b>{hint.title}</b>
          {hint.many ? "are" : "is"} explained in {hint.lesson}
        </span>
      </button>{/if}
  {/if}
  {#if kept.box && s?.lang !== "sql"}<label class="box">
      <span class="label">Input</span><textarea
        spellcheck="false"
        rows="3"
        placeholder="What the program reads, line by line"
        value={kept.stdin || ""}
        oninput={(e) => runner.keep({ stdin: e.currentTarget.value })}></textarea>
    </label>{/if}
  {#if finding && screen}<Find
      {screen}
      onclose={() => {
        finding = false;
        screen?.focus();
      }}
    />{/if}
  <div class={["both", { curves: prefs.curves && runner.charts.length }]}>
    <div class={["term", { blank: !s }]} bind:this={host}></div>
    {#if s && prefs.curves && runner.charts.length}<Curves />{/if}
  </div>
  {#if !s}<Blank over>
      What your program prints appears here.{#if !runner.path}{" "}Open one, then press {pretty(
          "Mod+Enter",
        )}.{/if}{#snippet action()}{#if runner.path}<Button onclick={() => runner.run()} keys="Mod+Enter">
            <span class="cut">Run {runner.path.split("/").pop()}</span>
          </Button>{/if}{/snippet}
    </Blank>{/if}
</div>

<style>
  .out {
    position: relative;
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
    padding: 0 5px 0 13px;
    border-bottom: 1px solid var(--line);
    min-width: 0;
  }
  b {
    font: var(--t-strong);
    color: var(--ink);
  }
  .facts {
    flex: 0 1 auto;
    white-space: pre;
  }
  .end {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-left: auto;
  }
  .away {
    color: var(--warn);
    font-size: 12px;
    white-space: nowrap;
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
  .lamp.bad {
    background: var(--bad);
  }
  .lamp.warn {
    background: var(--warn);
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
  .crash {
    flex: none;
    max-height: 42%;
    overflow: auto;
    padding: 8px 13px 9px 29px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  .crash p {
    color: var(--ink);
  }
  code {
    font: 500 0.92em/1 var(--mono);
  }
  ol {
    margin-top: 5px;
  }
  li {
    display: flex;
    align-items: baseline;
    gap: 12px;
    min-width: 0;
    font: 400 12px/21px var(--mono);
  }
  li button {
    display: flex;
    align-items: baseline;
    gap: 9px;
    flex: none;
    max-width: 60%;
    margin-left: -6px;
    padding: 0 6px;
    border-radius: var(--r-1);
    font: inherit;
  }
  li button:hover {
    background: var(--hover);
  }
  .fn {
    color: var(--s-function);
  }
  .at {
    color: var(--ink-3);
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  li button:hover .at {
    color: var(--ink);
  }
  .vals {
    color: var(--ink-3);
  }
  .vals span {
    margin-right: 14px;
  }
  .vals i {
    color: var(--ink-4);
    font-style: normal;
  }
  .offer {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px 12px;
    flex: none;
    padding: 7px 8px 7px 29px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  .offer p {
    flex: 1 1 240px;
  }
  .hint {
    display: flex;
    align-items: center;
    gap: 5px;
    flex: none;
    height: 30px;
    padding: 0 13px 0 10px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-3);
  }
  .hint:hover {
    background: var(--hover);
    color: var(--ink-2);
  }
  .hint :global(svg) {
    flex: none;
    color: var(--path);
  }
  .box {
    display: flex;
    gap: 12px;
    flex: none;
    padding: 8px 13px 6px 13px;
    border-bottom: 1px solid var(--line);
  }
  .box .label {
    padding-top: 5px;
  }
  textarea {
    flex: 1;
    min-width: 0;
    min-height: 30px;
    max-height: 40vh;
    padding: 4px 8px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--surface);
    color: var(--ink);
    font: 400 12.5px/1.55 var(--mono);
    resize: vertical;
    outline: none;
  }
  textarea:focus {
    border-color: var(--path-line);
  }
  .both {
    flex: 1;
    display: flex;
    min-height: 0;
  }
  .both > :global(aside) {
    flex: 0 0 46%;
    border-left: 1px solid var(--line);
  }
  .term {
    flex: 1;
    min-width: 0;
    min-height: 0;
    padding: 7px 0 2px 13px;
  }
  .blank {
    visibility: hidden;
  }

  /* Where there is no room beside the text, the curves stand above it. */
  @container (max-width: 560px) {
    .both.curves {
      flex-direction: column-reverse;
    }
    .both > :global(aside) {
      flex: 0 1 auto;
      max-height: 62%;
      border-left: 0;
      border-bottom: 1px solid var(--line);
    }
  }
  @container (max-width: 420px) {
    .vals {
      display: none;
    }
  }
  @container (max-width: 330px) {
    .facts {
      display: none;
    }
  }
</style>
