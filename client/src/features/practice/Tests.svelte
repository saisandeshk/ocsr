<script lang="ts">
  // How it went, test by test. The first one that fails is open: what was called, what came back, what was expected.
  import { emit } from "../../core/events.svelte";
  import {
    ArrowRight,
    Check,
    ChevronRight,
    GitCompare,
    Hand,
    HandHelping,
    History,
    Minus,
    Pin,
    Plus,
    Repeat2,
    RotateCcw,
    SquareTerminal,
    Trash2,
    X,
  } from "@lucide/svelte";
  import { asks, differ, type OwnCase, type Result } from "../../../../shared/practice";
  import { nameOf } from "../../../../shared/labs";
  import { langOf } from "../../../../shared/syntax";
  import type { Doc } from "../../../../shared/types";
  import { can, run } from "../../core/commands.svelte";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { when } from "../../ui/ago";
  import { pretty } from "../../ui/tip";
  import Nudge from "../ask/Nudge.svelte";
  import { beside } from "../ask/beside.svelte";
  import { huntOf, openHunt } from "../hunt/hunts.svelte";
  import LabLine from "../labs/Line.svelte";
  import { labs } from "../labs/labs.svelte";
  import { fetchDoc } from "../lesson/docs";
  import { makings } from "../made/made.svelte";
  import { first, problems } from "../run/problems.svelte";
  import { runner, runs } from "../run/run.svelte";
  import { said } from "../run/words";
  import { after, goOn, here, placesOf } from "../route/route.svelte";
  import { openDoc } from "../search/open";
  import { gym } from "../gym/gym.svelte";
  import { checker } from "./checker.svelte";
  import Growth from "./Growth.svelte";
  import "../../ui/drawn.css";
  let { active }: { active: boolean } = $props();
  const r = $derived(checker.now);
  const done = $derived(!!r && r.total > 0 && r.passed === r.total && !r.broken);
  const old = $derived(checker.stale && !checker.busy);
  /** It was handed in since, with other code: that answer counts, and what failed before is over. */
  const handed = $derived(old ? checker.handed : undefined);
  const own = $derived(checker.path ? checker.own(checker.path) : []);
  const name = $derived(checker.path?.split("/").pop() ?? "");
  /** What stands in the way of the tests. About another text, only the check itself still knows. */
  const wrong = $derived(old ? r?.problems?.[0] : first(r?.problems));
  let open = $state<Record<string, boolean>>({});
  let from = $state.raw<unknown>();
  let next = $state.raw<Doc["next"]>();
  /** An exercise that was made for the reader has nothing after it, so one more is made. */
  let harder = $state.raw<(() => void) | null>(null);
  /** The mistake that was found with this, or one in somebody else's solution of what was solved. */
  let hunt = $state.raw<{ id: string } | null>(null);
  // On a route its next step comes next, and not what follows in the set or the project that this one is from.
  const place = $derived(here.route && r?.ref ? placesOf(here.route).find((p) => p.at.ref === r.ref) : undefined);
  const ahead = $derived(place && after(place));
  /** One that trains a lesson is followed by what else trains it. */
  const onto = $derived((r?.ref && gym.after(r.ref)) || next);
  let editing = $state(-1);
  let now = $state(0);
  // A new result opens its first failure and folds the rest.
  $effect(() => {
    if (r === from) return;
    from = r;
    const first = r?.results.find((x) => x.ok === false);
    open = first ? { [first.id]: true } : {};
  });
  $effect(() => {
    const ref = r?.ref;
    next = undefined;
    harder = null;
    if (ref && done)
      void fetchDoc(ref).then(
        (d) => {
          if (checker.now?.ref !== ref) return;
          next = d.next;
          const { made } = d;
          const lang = d.files?.[0]?.path.endsWith(".c") ? "c" : "python";
          if (made) harder = () => void makings.like(ref, made, lang, "harder").catch(fail);
        },
        () => {},
      );
  });
  $effect(() => {
    const now = r;
    hunt = now?.hunt ? { id: now.hunt } : null;
    if (now?.ref && done)
      void huntOf(now.ref).then(
        (h) => {
          if (checker.now === now) hunt = h;
        },
        () => {},
      );
  });
  $effect(() => {
    if (!checker.busy) return;
    const t = setInterval(() => (now = performance.now()), 100);
    now = performance.now();
    return () => clearInterval(t);
  });
  const long = $derived(checker.busy && now - checker.began > 1500);
  const sorted = $derived(r ? [...r.results].sort((a, b) => Number(a.ok !== false) - Number(b.ok !== false)) : []);
  /** What was said about another text, or on another day, says so. */
  const past = $derived(checker.stale ? "before your last change" : checker.at ? when(checker.at) : "");
  const says = $derived(
    checker.busy && (!r || long)
      ? "Checking"
      : checker.failed
        ? checker.failed
        : !r
          ? ""
          : handed
            ? `${handed.failed + handed.errored ? `${handed.passed} of` : "All"} ${handed.passed + handed.failed + handed.errored} passed when you submitted it`
            : r.missing?.length
              ? r.broken
              : r.broken && !r.results.length
                ? past
                  ? `Could not be tested ${past}`
                  : "Cannot be tested yet"
                : (done ? `All ${r.total}` : `${r.passed} of ${r.total}`) +
                  (past ? ` passed ${past}` : done && r.total === 1 ? " passes" : " pass"),
  );
  // The tests of a lab in C start its program by themselves: there is nothing to follow but them.
  const watchable = (t: Result) =>
    checker.traced &&
    t.ok !== null &&
    t.id !== "end" &&
    !(checker.what?.lab && langOf(checker.watched(t) ?? "") !== "python");
  /** The lab that this is about, for its page may be that of another one. */
  const which = $derived(checker.what?.lab && nameOf(checker.what.lab.ref.split("/").pop()!));
  /** The reader's line behind a test: where it failed, or where the answer comes from. In some languages only the file is known. */
  const mine = (t: Result) => t.own ?? t.from;
  function see({ path, line }: NonNullable<Result["at"]>) {
    const [, ref, file] = /^lab-tests:([^:]+):(.+)$/.exec(path) ?? [];
    void (ref ? labs.tests(ref, { file, line }) : ide.open(path, { line }));
  }
  const set = (i: number, c: Partial<OwnCase>) => checker.keep(own.map((x, k) => (k === i ? { ...x, ...c } : x)));
</script>

{#snippet text(whole: string, parts: [string, boolean][], kind: string)}<pre>{#if /^\n+$/.test(whole)}<i
        >an empty line</i
      >{:else}{#each parts as [s, x]}{#if x}<mark class={kind}>{s}</mark>{:else}{s}{/if}{:else}<i>nothing</i
        >{/each}{/if}</pre>{/snippet}
{#snippet words(s: string)}{#each s.split("`") as t, i}{#if i % 2}<code>{t}</code>{:else}{t}{/if}{/each}{/snippet}
{#snippet two(t: Result)}{const d = $derived(differ(t.got ?? "", t.want ?? ""))}{const big = $derived(
    (t.got ?? "").includes("\n") || (t.want ?? "").includes("\n") || (t.got ?? "").length > 70,
  )}
  <div class={["two", { big }]}>
    <div>
      <span class="label">Yours</span>
      {@render text(t.got ?? "", d.a, "got")}
    </div>
    <div>
      <span class="label">{asks(t.op)}</span>
      {@render text(t.want ?? "", d.b, "want")}
    </div>
  </div>{/snippet}
<div class={["tests", { old }]}>
  <div class="row">
    <i
      class={[
        "lamp",
        { on: checker.busy, ok: !checker.busy && !old && done, bad: !checker.busy && !old && !!r && !done },
      ]}
    ></i>{#if which}<span class="which">{which}</span>{/if}<b class="cut" role="status">
      {says ||
        (checker.what?.lab?.tests === false
          ? "Judged by the course's own program"
          : checker.has
            ? "Not checked yet"
            : "No tests for this file")}
    </b>{#if r && !checker.busy && r.ms && !past}<span class="num">
        {r.ms < 1000 ? `${Math.round(r.ms)} ms` : `${(r.ms / 1000).toFixed(1)} s`}
      </span>{/if}
    <span class="end">
      {#if (r || (beside.on && checker.has)) && !checker.what?.hunt}<Button
          look="quiet"
          size="s"
          icon={HandHelping}
          about="After every check, one sentence on where to look"
          aria-label="Stay beside me"
          pressed={beside.on}
          onclick={() => void beside.toggle(checker.path!, r, checker.file).catch(fail)}
        >
          <span class="word">Stay beside me</span>
        </Button>{/if}{#if checker.what?.solution && (done || r)}<Button
          look="quiet"
          size="s"
          icon={GitCompare}
          onclick={() => checker.solution()}
        >
          {done ? "Compare with the reference" : "Show the reference"}
        </Button>{/if}{#if old}<Button
          look="path"
          size="s"
          icon={RotateCcw}
          keys="Alt+T"
          onclick={() => checker.check()}
        >
          Check again
        </Button>{/if}{#if checker.what?.lab?.tests !== false}<Button
          look="quiet"
          size="s"
          icon={Repeat2}
          label="Check again whenever I save"
          pressed={checker.watch}
          onclick={() => run("check.watch")}
        />{/if}{#if checker.busy && long}<Button size="s" onclick={() => checker.cancel()}>Stop</Button>{/if}
    </span>
  </div>
  <div class="list">
    {#if checker.path}<Nudge path={checker.path} />{/if}
    {#if !r && !checker.busy && !checker.failed && checker.what && checker.what.lab?.tests !== false}<Blank>
        Each test calls your code and compares what comes back with what should. The first that fails opens here.{#snippet action()}<Button
            look="path"
            icon={Check}
            onclick={() => checker.check()}
          >
            Check<kbd aria-hidden="true">{pretty("Alt+T")}</kbd>
          </Button>{/snippet}
      </Blank>{/if}
    {#if handed}<!-- Its own line says what came of it.
      -->{:else if r?.missing?.length}<div class="say">
        {#if r.unknown}<p>
            The desk knows no package named {#each r.unknown.names as n, i (n)}{i ? " or " : ""}<code>{n}</code>{/each}.
            If it is spelled right, install it from a terminal.
          </p>
          <Button size="s" icon={SquareTerminal} onclick={() => runner.byHand(r!.unknown!.command)}>
            Write the command
          </Button>
        {:else}<p>The tests need {r.missing.length > 1 ? "them" : "it"} to start.</p>
          <Button look="path" size="s" busy={checker.busy} onclick={() => checker.install(r!.missing!)}>
            Install {r.missing.length > 1 ? "them" : "it"}
          </Button>{/if}
      </div>
    {:else if r?.broken}<div class="say">
        <p class="pre">{@render words(r.broken)}</p>
        {#if wrong}{const p = $derived(wrong)}{const message = $derived(p.message.split("\n")[0])}<button
            class="wrong"
            onclick={() => void ide.open(p.path, { line: p.line, column: p.column })}
          >
            {#if !r.broken.includes(message)}<span>
                {#each said(message) as [t, isCode]}{#if isCode}<code>{t}</code>{:else}{t}{/if}{/each}
              </span>{/if}<i class="link">{p.path.split("/").pop()}:{p.line}</i>
          </button>{/if}{#if (r.problems?.length ?? 0) > 1 && problems.list.length > 1}<Button
            size="s"
            onclick={() => ide.show("problems")}
          >
            Show the problems
          </Button>{/if}
      </div>{/if}
    {#if checker.what?.lab}<LabLine
        ref={checker.what.lab.ref}
        open={r?.total && !old ? r : undefined}
      />{:else if done && place}<button class="next" onclick={() => void goOn(place)}>
        <span class="label">Next</span><span class="cut">
          {!ahead
            ? "The end of your route"
            : ahead.stage === place.stage
              ? ahead.at.title
              : ahead.route.stages[ahead.stage].title}
        </span><kbd aria-hidden="true">{pretty("Alt+G")}</kbd><ArrowRight size={14} />
      </button>{:else if done && onto}<button class="next" onclick={() => void openDoc(onto!.ref).catch(fail)}>
        <span class="label">Next</span><span class="cut">{onto.title}</span><kbd aria-hidden="true">
          {pretty("Alt+G")}
        </kbd><ArrowRight size={14} />
      </button>{:else if done && harder}<button class="next" onclick={harder}>
        <span class="label">Next</span><span class="cut">The same, one step harder</span><ArrowRight size={14} />
      </button>{/if}
    {#if done && hunt}<button class="next" onclick={() => void openHunt(hunt!.id)}>
        {#if r?.hunt}<span class="label">Found</span><span class="cut">See what the mistake was</span>{:else}<span
            class="label"
          >
            Or
          </span><span class="cut">Somebody else solved it too, with one mistake. Find it</span>{/if}<ArrowRight
          size={14}
        />
      </button>{/if}
    {#if checker.growth !== undefined && !old}<Growth g={checker.growth} />{/if}
    {#each handed ? [] : sorted as t (t.id)}{const shut = $derived(!open[t.id])}
      <div class={["test", { bad: t.ok === false }]}>
        <button class="head" aria-expanded={!shut} onclick={() => (open = { ...open, [t.id]: shut })}>
          {#if t.ok}<Check size={14} strokeWidth={2.25} />{:else if t.ok === null}<Minus size={14} />{:else}<X
              size={14}
              strokeWidth={2.25}
            />{/if}<span class="cut">{t.name}</span>{#if t.ok === null}<small>
              Skipped
            </small>{:else if t.ms !== undefined && t.ms >= 1}<span class="num">
              {t.ms < 1000 ? `${Math.round(t.ms)} ms` : `${(t.ms / 1000).toFixed(1)} s`}
            </span>{/if}<ChevronRight size={13} class="chev" />
        </button>
        {#if !shut}<div class="more">
            {#if t.args || t.stdin}<div class="how">
                {#if t.args}<span class="label">Arguments</span><code>{t.args}</code>{/if}{#if t.stdin}<span
                    class="label"
                  >
                    Input
                  </span>
                  <pre class="in">{t.stdin}</pre>{/if}
              </div>{/if}
            {#if t.call}<pre
                class="call">{t.call}{#if t.returned !== undefined && t.returned !== null && t.got === undefined}{"\n"}<i
                    >gave</i
                  > {t.returned}{/if}</pre>{/if}
            {#if t.error}<p class="why"><b>{t.error}</b>{t.message ? `: ${t.message}` : ""}</p>{:else if t.message}<p
                class="why pre"
              >
                {t.message}
              </p>{/if}
            {#if t.asserted && t.asserted !== "False"}<p class="why">
                This should hold: <code>{t.asserted}</code>
              </p>{/if}
            {#if t.given?.drawn}{@html t.given.drawn}{/if}
            {#if t.got !== undefined || t.want !== undefined}{@render two(t)}{/if}
            {#each t.why ?? [] as s (s)}<p class="why">{@render words(s)}</p>{/each}
            {#if t.ok && !t.call && !t.out && !t.args && !t.stdin}<p class="faint">Passed.</p>{/if}
            {#if t.out}<span class="label">It printed</span>
              <pre class="in">{t.out}</pre>{/if}
            {#if watchable(t) || t.ok === false || t.at}<p class="ways">
                {#if t.ok === false && can("ask.open")}<Button
                    size="s"
                    icon={Hand}
                    onclick={() => emit("ask", { question: `Give me a hint for the test “${t.name}”.` })}
                  >
                    Hint
                  </Button>{/if}
                {#if watchable(t)}<Button size="s" icon={History} onclick={() => checker.trace(t)}>
                    Watch it run
                  </Button>{/if}{#if checker.what?.takes && t.id === "smallest" && t.given}{const { text } = $derived(
                    t.given,
                  )}{const kept = $derived(own.some((c) => c.args === text))}<Button
                    size="s"
                    icon={kept ? Check : Pin}
                    disabled={kept}
                    about="Every check will try this input as well"
                    onclick={() => checker.keep([...own, { args: text }])}
                  >
                    {kept ? "Kept as a case" : "Keep as a case"}
                  </Button>{/if}
                {#if mine(t)}<button class="link" onclick={() => see(mine(t)!)}>
                    {mine(t)!.path.split("/").pop()}:{mine(t)!.line}
                  </button>{:else if t.ok === false && checker.what?.lab && checker.file}<button
                    class="link"
                    onclick={() => void ide.open(checker.file)}
                  >
                    {checker.file.split("/").pop()}
                  </button>{/if}{#if t.at}<button class="link" onclick={() => see(t.at!)}>
                    The test, {t.at.path.split(/[/:]/).pop()}:{t.at.line}
                  </button>{/if}
              </p>{/if}
          </div>{/if}
      </div>{/each}
    {#if checker.path && (own.length || checker.what?.takes || (!checker.what && runs.has(langOf(checker.path))))}{const takes =
        $derived(checker.what?.takes)}
      <section>
        <h3>Your own cases</h3>
        {#each own as c, i}<div class="case">
            <button class="head" onclick={() => (editing = editing === i ? -1 : i)}>
              <span class="cut">{c.name || `Case ${i + 1}`}</span><small class="cut">
                {[
                  c.args && (takes ? c.args : `with ${c.args}`),
                  c.stdout !== undefined && `prints ${JSON.stringify(c.stdout.slice(0, 40))}`,
                ]
                  .filter(Boolean)
                  .join(", ")}
              </small>
            </button><Button
              look="quiet"
              size="s"
              icon={Trash2}
              label="Remove"
              onclick={() => checker.keep(own.filter((_, k) => k !== i))}
            />
            {#if editing === i}<div class="edit">
                <label>
                  <span>Arguments</span><input
                    value={c.args ?? ""}
                    placeholder={takes?.join(", ")}
                    spellcheck="false"
                    {@attach (e: HTMLInputElement) => e.focus()}
                    onkeydown={(e) => e.key === "Enter" && takes && void checker.check()}
                    oninput={(e) => set(i, { args: e.currentTarget.value || undefined })}
                  />
                </label>{#if !takes}<label>
                    <span>Input</span><textarea
                      rows="2"
                      spellcheck="false"
                      value={c.stdin ?? ""}
                      oninput={(e) => set(i, { stdin: e.currentTarget.value || undefined })}></textarea>
                  </label><label>
                    <span>Should print</span><textarea
                      rows="3"
                      spellcheck="false"
                      value={c.stdout ?? ""}
                      oninput={(e) => set(i, { stdout: e.currentTarget.value })}></textarea>
                  </label>{/if}
              </div>{/if}
          </div>{/each}
        <div class="add">
          <Button
            size="s"
            icon={Plus}
            onclick={() => {
              editing = own.length;
              checker.keep([...own, takes ? { args: "" } : { stdout: "" }]);
            }}
          >
            Add a case
          </Button>{#if !takes}<Button look="quiet" size="s" onclick={() => checker.fromRun()}>
              Use what {name} printed last
            </Button>{/if}
        </div>
        {#if !own.length}<p class="faint">
            {takes
              ? "A case is an input you want to try. What is right for it comes from the reference."
              : "A case is some input and what the program should print for it."}
          </p>{/if}
      </section>{/if}
  </div>
</div>

<style>
  .ways {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 3px;
  }
  .tests {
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
  .row > b {
    font: var(--t-strong);
    color: var(--ink);
  }
  .which {
    flex: none;
    color: var(--ink-3);
    font: 450 12.5px/1 var(--mono);
  }
  .end {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-left: auto;
  }
  @container (width < 640px) {
    .word {
      display: none;
    }
  }
  .lamp {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--ink-4);
  }
  .ok {
    background: var(--ok);
  }
  .bad.lamp {
    background: var(--bad);
  }
  .on.lamp {
    background: var(--path);
    animation: beat 1.1s var(--ease) infinite alternate;
  }
  @keyframes beat {
    to {
      opacity: 0.35;
    }
  }
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding-bottom: 16px;
  }
  .say {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px 14px;
    padding: 12px 13px 12px 29px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    color: var(--ink-2);
  }
  .say p {
    flex: 1 1 260px;
  }
  .pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  code {
    font: 500 0.93em/1.4 var(--mono);
    color: var(--ink);
  }
  .next {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    height: 42px;
    padding: 0 13px 0 29px;
    border-bottom: 1px solid var(--line);
    color: var(--ink);
    font: 550 13.5px/1.4 var(--sans);
  }
  .next:hover {
    background: var(--hover);
  }
  .next :global(svg) {
    color: var(--path);
  }
  .next kbd {
    margin-left: auto;
    color: var(--ink-4);
    font: 450 11px/1 var(--mono);
  }
  .head {
    display: flex;
    align-items: center;
    gap: 5px;
    flex: 1;
    width: 100%;
    min-width: 0;
    min-height: 30px;
    padding: 0 13px 0 10px;
    color: var(--ink-3);
    font: 400 13px/1.4 var(--sans);
  }
  .head .cut:first-of-type {
    flex: 0 1 auto;
  }
  .head > :global(.chev) {
    margin-left: auto;
  }
  .head .num + :global(.chev),
  .head small + :global(.chev) {
    margin-left: 0;
  }
  .head:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .head > :global(svg:first-child) {
    flex: none;
    color: var(--ok);
  }
  .bad .head > :global(svg:first-child) {
    color: var(--bad);
  }
  .bad .head {
    color: var(--ink);
  }
  /* What was said about another text steps back: it has no color any more. */
  .old .test .head {
    color: var(--ink-3);
  }
  .old .test .head > :global(svg:first-child) {
    color: var(--ink-4);
  }
  .old .why b {
    color: var(--ink-2);
  }
  .head .num,
  .head small {
    margin-left: auto;
    color: var(--ink-4);
    font-size: 11.5px;
  }
  .head > :global(.chev) {
    flex: none;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  [aria-expanded="true"] > :global(.chev) {
    rotate: 90deg;
  }
  .more {
    display: grid;
    gap: 9px;
    padding: 4px 13px 16px 29px;
  }
  .more pre {
    margin: 0;
    font: 400 12.5px/1.6 var(--mono);
    color: var(--ink-2);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .call {
    color: var(--ink);
  }
  .call i {
    color: var(--ink-4);
    font-style: normal;
  }
  .why {
    color: var(--ink-2);
    line-height: 1.55;
    overflow-wrap: anywhere;
  }
  .why.pre {
    max-height: 60vh;
    overflow: auto;
  }
  .why b {
    color: var(--bad);
    font-weight: 600;
  }
  .in {
    max-height: 180px;
    overflow: auto;
  }
  .how {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 4px 10px;
  }
  .label {
    font-size: 10px;
  }
  .two {
    display: grid;
    grid-template-columns: minmax(62px, max-content) minmax(0, 1fr);
    gap: 2px 12px;
  }
  .two > div {
    display: grid;
    grid-column: 1 / -1;
    grid-template-columns: subgrid;
    align-items: baseline;
  }
  .two .label {
    line-height: 20px;
  }
  .big {
    grid-template-columns: 1fr 1fr;
    gap: 10px 20px;
  }
  .big > div {
    display: block;
    grid-column: auto;
  }
  .big pre {
    max-height: 320px;
    overflow: auto;
  }
  mark {
    border-radius: 3px;
    color: var(--ink);
  }
  .got {
    background: color-mix(in srgb, var(--bad) 26%, transparent);
  }
  .want {
    background: color-mix(in srgb, var(--ok) 24%, transparent);
  }
  .two i {
    color: var(--ink-4);
    font-style: normal;
  }
  /* The first thing the compiler says, and the line that it says it of. */
  .wrong {
    flex: 1 1 100%;
    color: var(--ink);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  .wrong .link {
    font-style: normal;
  }
  .wrong:hover .link {
    color: var(--ink);
    text-decoration-color: var(--path);
  }
  .link {
    margin-left: 8px;
    color: var(--ink-3);
    font: 400 12px/1.4 var(--mono);
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  .link:first-child {
    margin-left: 0;
  }
  .link:hover {
    color: var(--ink);
    text-decoration-color: var(--path);
  }
  section {
    padding: 14px 13px 4px;
  }
  h3 {
    margin-bottom: 6px;
    font: var(--t-strong);
    letter-spacing: 0;
  }
  .case {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
  }
  .case .head {
    padding: 0 6px;
    border-radius: var(--r-2);
  }
  .edit {
    display: grid;
    gap: 7px;
    flex: 1 1 100%;
    padding: 6px 6px 12px;
  }
  label {
    display: grid;
    grid-template-columns: 92px minmax(0, 1fr);
    gap: 10px;
    align-items: start;
    color: var(--ink-3);
    font-size: 12.5px;
  }
  label span {
    padding-top: 5px;
  }
  input,
  textarea {
    width: 100%;
    padding: 5px 8px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    font: 400 12.5px/1.5 var(--mono);
    outline: none;
    resize: vertical;
  }
  input:focus,
  textarea:focus {
    border-color: var(--path-line);
  }
  .add {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 6px 0;
  }
  @container (width < 560px) {
    .big {
      grid-template-columns: 1fr;
    }
  }
</style>
