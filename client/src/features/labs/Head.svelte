<script lang="ts">
  // At the head of a lab: beginning it, having it judged, and where it stands.
  import {
    ArrowRight,
    BookOpenCheck,
    Check,
    ChevronRight,
    Ellipsis,
    Eye,
    FileCode,
    Flag,
    Lock,
    Play,
    Send,
    Square,
    X,
  } from "@lucide/svelte";
  import { gathered, placeOf, type LabAction } from "../../../../shared/labs";
  import type { Doc } from "../../../../shared/types";
  import { desk } from "../../core/desk.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu from "../../ui/Menu.svelte";
  import Said from "../../ui/Said.svelte";
  import { when } from "../../ui/ago";
  import { pretty } from "../../ui/tip";
  import { checker } from "../practice/checker.svelte";
  import { runner } from "../run/run.svelte";
  import { labs } from "./labs.svelte";
  import { doing, figure, rowsOf, verdict } from "./says";
  let { d }: { d: Doc } = $props();
  const s = $derived(labs.state(d.ref));
  const kind = $derived(d.lab!.kind);
  $effect(() => {
    void labs.look(d.ref);
  });
  /** Its files are here, and not in another workspace. */
  const here = $derived(!!s.workspace && desk.ws?.id === s.workspace);
  const passed = $derived(labs.passed(d.ref));
  /** What the desk's own check of the open tests says about the code as it is now. */
  const place = $derived(placeOf(d.ref));
  const open = $derived.by(() => {
    const r = here && checker.holds(place) ? checker.results[place] : undefined;
    return r?.total ? { passed: r.passed, total: r.total } : undefined;
  });
  const rows = $derived(rowsOf(d, s, open));
  const said = $derived(verdict(s, open));
  const ready = $derived(open ? open.passed === open.total : !!said?.ok);
  let now = $state(Date.now());
  $effect(() => {
    if (!s.running) return;
    const t = setInterval(() => (now = Date.now()), 250);
    return () => clearInterval(t);
  });
  const judge = (a: LabAction) => void labs.judge(d.ref, a);
  /** The open tests: here, where a failing one shows what was called and what came back, or by the program of the course. */
  const check = () => (d.lab!.tests ? void checker.ofLab(d.ref) : judge("test"));
  const last = $derived(kind === "open" ? "grade" : "submit");
  /** What was handed in last is good enough for the score on the hidden data, which decides. */
  const saved = $derived(s.decides === "final" && s.attempts[0]?.action === "submit" && !!said?.ok);
  /** Hidden tests that failed when it was handed in last. */
  const missed = $derived.by(() => {
    const h = s.attempts.find((a) => a.action === "submit" && a.status !== "error")?.counts.heldback;
    return h ? h.failed + h.errored : 0;
  });
  const names = $derived(labs.hidden[d.ref]);
  const menu = $derived([
    ...(d.lab!.tests ? [{ label: "Read the open tests", run: () => void labs.tests(d.ref) }] : []),
    ...(s.stage
      ? [
          {
            label: `Take the course's forge, as before Part ${Number(s.stage.split(".")[0]) + 1}`,
            run: () => void labs.forge(d.ref),
          },
        ]
      : []),
    { label: "Put the handout there again", run: () => void labs.start(d.ref, { again: true }) },
  ]);
</script>

<div class="lab" data-lab-page={d.ref}>
  {#if s.lacks}<div class="say">
      <p>
        The labs of this course run in a Python of their own, with PyTorch in it, and that is not on this machine yet.
      </p>
      <Button size="s" onclick={() => runner.byHand(s.lacks!)}>Write the command that gets it</Button>
    </div>{/if}
  {#if s.away}<div class="say">
      <p>
        This lab is judged on a machine with a graphics card. The course calls it <code>{s.away}</code>, and ssh on this
        machine does not know that name. Give it an entry in <code>~/.ssh/config</code>, or write another name under
        <code>[hosts.gpu]</code> in the course's <code>code/runner.toml</code>. You can write the code meanwhile.
      </p>
    </div>{/if}
  <div class="do">
    {#if !here || !s.begun}<Button
        look="path"
        size="l"
        icon={s.begun ? ArrowRight : Play}
        busy={labs.starting === d.ref}
        onclick={() => void labs.start(d.ref)}
      >
        {s.begun ? "Go on with it" : "Start"}
      </Button>{:else}
      <Button
        look={ready || passed ? "line" : "path"}
        size="l"
        icon={Check}
        busy={checker.checking === place}
        disabled={!!s.running && !d.lab!.tests}
        onclick={check}
      >
        {d.lab!.tests
          ? "Check"
          : "Try it"}<!-- With another lab's file in front the keys mean that one.
        -->{#if checker.meant === place}<kbd
            aria-hidden="true"
          >
            {pretty("Alt+T")}
          </kbd>{/if}
      </Button><Button
        look={ready && !passed && !saved ? "path" : "line"}
        size="l"
        icon={Send}
        disabled={!!s.running}
        about={kind === "open"
          ? "Its checks, and your own scores by the rubric"
          : "The hidden part too. It is written down, and may be done as often as you like"}
        onclick={() => judge(last)}
      >
        {kind === "open" ? "Grade it" : "Submit"}{#if checker.lab === d.ref}<kbd aria-hidden="true">
            {pretty("Alt+Y")}
          </kbd>{/if}
      </Button>{#if s.finals}<Button
          look={saved && !passed ? "path" : "line"}
          size="l"
          icon={Flag}
          disabled={!!s.running ||
            s.used >= s.finals ||
            !s.attempts.some((a) => a.action === (kind === "open" ? "register" : "submit") && a.status !== "error")}
          about="{kind === 'open' ? 'What you registered' : 'Your last submission'}, on the hidden data. {s.finals -
            s.used} of {s.finals} left"
          onclick={() => judge("final")}
        >
          Final score
        </Button>{/if}{#if ide.ready && !labs.starting && !checker.fronts(place)}<!-- Its page was turned to by its tab, and the editor is left as it is. --><Button
          look="line"
          size="l"
          icon={FileCode}
          onclick={() => void labs.start(d.ref)}
        >
          Go to its files
        </Button>{/if}<Menu items={menu} width={300}>
        {#snippet button({ toggle })}<Button
            look="quiet"
            size="l"
            icon={Ellipsis}
            label="More"
            onclick={toggle}
          />{/snippet}
      </Menu>{/if}
  </div>
  {#if s.running}<p class="now" role="status">
      <i class="lamp"></i>{doing(s.running.action, kind)}<span class="num">
        {Math.max(0, Math.round((now - s.running.since) / 1000))} s
      </span><Button look="quiet" size="s" icon={Square} onclick={() => labs.stop(d.ref)}>Stop</Button>
    </p>{:else if said && here}<div class={["verdict", said.ok ? "ok" : "bad"]} role="status">
      {#if said.ok}<Check size={15} strokeWidth={2.25} />{:else}<X size={15} strokeWidth={2.25} />{/if}
      <div>
        <p><Said text={said.text} /></p>
        {#if said.list?.length}<ul>
            {#each said.list as one (one)}<li><Said text={one} /></li>{/each}
          </ul>{/if}
      </div>
    </div>{/if}
  {#if rows.length && s.begun}<dl>
      {#each rows as r (r.name)}<dt>{r.name}</dt>
        <dd class={{ ok: r.ok, bad: r.ok === false }}>
          {#if r.value}<b class="num">{r.value}</b>{#if r.of}<span class="num">{r.of}</span>{/if}{#if r.ok}<Check
                size={13}
                strokeWidth={2.25}
              />{/if}{:else}<span class="goal">{r.of ?? "Not tried yet"}</span>{/if}{#if r.at && here}<button
              class="go"
              onclick={() => void labs.write(d.ref, r.at!)}
            >
              {r.at.says}
            </button>{/if}
        </dd>{/each}
    </dl>{/if}
  {#if here && s.names && missed && !s.running}{#if names}<div class="names">
        <p>These fail. What they do stays hidden:</p>
        <ul>
          {#each gathered(names) as n (n)}<li>{n}</li>{/each}
        </ul>
      </div>{:else if !s.names.why}<div class="do">
        <Button
          icon={Eye}
          busy={labs.asking === d.ref}
          about="Their names, and not what they do. It is noted that you have looked"
          onclick={() => void labs.reveal(d.ref)}
        >
          Show what failed
        </Button>
      </div>{:else}<p class="lock">
        <Eye size={13} />Read the page again, change something and submit once more. If some still fail, you can see
        which.
      </p>{/if}{/if}
  {#if passed && here && s.names?.seen}<p class="lock">
      <Eye size={13} />Solved with a look at the names of hidden tests.
    </p>{/if}
  {#if passed && here}<div class="do">
      <Button icon={BookOpenCheck} onclick={() => void labs.solution(d.ref)}>
        Read the reference solution
      </Button>{#if d.next}<Button look="path" icon={ArrowRight} onclick={() => void labs.start(d.next!.ref)}>
          <span class="cut">Next, {d.next.no}: {d.next.title}</span>
        </Button>{/if}
    </div>{:else if s.begun && s.why && here && s.attempts.some((a) => a.action !== "test")}<p class="lock">
      <Lock size={13} />The reference solution opens when it is passed.
    </p>{/if}
  {#if s.attempts.length > 1 && here}<details class="past">
      <summary><ChevronRight size={13} class="chev" />What you have tried, {s.attempts.length} times</summary>
      <ol>
        {#each s.attempts as a (a.id)}<li>
            <span class="num">#{a.id}</span><span>
              {{ test: "Tried", submit: "Submitted", final: "Final score", grade: "Graded", register: "Registered" }[
                a.action
              ]}
            </span><time>{when(Date.parse(a.started))}</time><span class={a.status === "pass" ? "ok" : "bad"}>
              {a.counts.heldback
                ? `${a.counts.visible?.passed ?? 0} open, ${a.counts.heldback.passed} of ${a.counts.heldback.passed + a.counts.heldback.failed + a.counts.heldback.errored} hidden`
                : typeof (a.heldback ?? a.visible) === "number" && !a.counts.visible
                  ? figure((a.heldback ?? a.visible)!)
                  : a.counts.visible
                    ? `${a.counts.visible.passed} of ${a.counts.visible.passed + a.counts.visible.failed + a.counts.visible.errored}`
                    : { pass: "Passed", fail: "Not yet", error: "Could not be judged", budget: "Over its budget" }[
                        a.status
                      ]}
            </span>
          </li>{/each}
      </ol>
    </details>{/if}
  {#if s.said && here && !s.running}<!-- What the desk has no words for is not to be looked for.
    -->
    <details class="past" open={!!said?.more}>
      <summary><ChevronRight size={13} class="chev" />What its program said</summary>
      <pre>{s.said}</pre>
    </details>{/if}
</div>

<style>
  .lab {
    display: flex;
    flex-direction: column;
    gap: 14px;
    margin: 16px 0 34px;
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  kbd {
    margin-left: 3px;
    opacity: 0.85;
  }
  .say {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    padding: 12px 14px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    color: var(--ink-2);
    font: 450 14px/1.5 var(--sans);
  }
  .lab :global(code) {
    color: var(--ink);
    font: 500 0.92em/1.4 var(--mono);
  }
  .say p {
    flex: 1 1 280px;
  }
  .now,
  .verdict,
  .lock {
    display: flex;
    align-items: baseline;
    gap: 9px;
    color: var(--ink-2);
    font: 450 14.5px/1.5 var(--sans);
  }
  .now {
    align-items: center;
  }
  .verdict > :global(svg) {
    flex: none;
    translate: 0 2.5px;
  }
  .verdict div {
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .lock :global(svg) {
    flex: none;
    align-self: center;
  }
  .verdict.ok :global(svg) {
    color: var(--ok);
  }
  .verdict.bad :global(svg) {
    color: var(--bad);
  }
  .lock {
    color: var(--ink-3);
    font-size: 13.5px;
  }
  .names {
    padding: 12px 14px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    color: var(--ink-2);
    font: 450 14px/1.55 var(--sans);
  }
  ul {
    margin: 6px 0 0;
    padding-left: 18px;
    list-style: disc;
  }
  .names ul {
    color: var(--ink);
  }
  .lamp {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--path);
    animation: beat 1.1s var(--ease) infinite alternate;
  }
  @keyframes beat {
    to {
      opacity: 0.35;
    }
  }
  dl {
    display: grid;
    grid-template-columns: max-content minmax(0, 1fr);
    margin: 0;
    border-top: 1px solid var(--line);
    font: 450 14px/1.4 var(--sans);
  }
  dt,
  dd {
    margin: 0;
    padding: 8px 0;
    border-bottom: 1px solid var(--line);
  }
  dt {
    padding-right: 26px;
    color: var(--ink-3);
  }
  dd {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 2px 7px;
    color: var(--ink-3);
  }
  .go {
    color: var(--path);
    font: 500 13.5px/1.4 var(--sans);
  }
  .go:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .goal::first-letter {
    text-transform: uppercase;
  }
  dd b {
    color: var(--ink);
    font-weight: 600;
  }
  dd.ok :global(svg),
  li .ok {
    color: var(--ok);
  }
  dd.bad b {
    color: var(--bad);
  }
  .past summary {
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--ink-3);
    font: 450 13.5px/1.6 var(--sans);
    list-style: none;
    cursor: pointer;
  }
  .past :global(.chev) {
    transition: rotate 0.15s var(--ease);
  }
  .past[open] :global(.chev) {
    rotate: 90deg;
  }
  .past summary:hover {
    color: var(--ink);
  }
  ol {
    margin: 6px 0 0;
    padding: 0;
    list-style: none;
  }
  ol li {
    display: grid;
    grid-template-columns: 34px 90px 110px minmax(0, 1fr);
    gap: 10px;
    padding: 3px 0;
    color: var(--ink-3);
    font: 450 13px/1.5 var(--sans);
  }
  li .bad {
    color: var(--ink-2);
  }
  ul li {
    margin: 3px 0;
  }
  pre {
    margin: 8px 0 0;
    padding: 10px 12px;
    overflow: auto;
    border: 1px solid var(--line);
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 450 12.5px/1.55 var(--mono);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
</style>
