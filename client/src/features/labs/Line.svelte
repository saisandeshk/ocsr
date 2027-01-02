<script lang="ts">
  // In the panel of the tests: what comes after the open ones. Handing it in, what that said, and the next lab.
  import { ArrowRight, Check, Square, X } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import Said from "../../ui/Said.svelte";
  import { pretty } from "../../ui/tip";
  import { fetchDoc } from "../lesson/docs";
  import type { Doc } from "../../../../shared/types";
  import { today } from "../today/today.svelte";
  import { labs } from "./labs.svelte";
  import { rowsOf, verdict, type Share } from "./says";
  let { ref, open }: { ref: string; /** The open tests that pass, for the code as it is. */ open?: Share } = $props();
  const s = $derived(labs.state(ref));
  const x = $derived(labs.of(ref));
  const said = $derived(s.attempts[0] && s.attempts[0].action !== "test" ? verdict(s, open) : null);
  let next = $state.raw<Doc["next"]>();
  $effect(() => {
    const of = ref;
    if (!(of in labs.states)) void labs.look(of);
    void fetchDoc(of).then(
      (d) => of === ref && (next = d.next),
      () => {},
    );
  });
  let now = $state(Date.now());
  $effect(() => {
    if (!s.running) return;
    const t = setInterval(() => (now = Date.now()), 250);
    return () => clearInterval(t);
  });
  const passed = $derived(labs.passed(ref));
  const all = $derived(!!open && open.passed === open.total);
  /** Too few tests of one's own are there for it to pass. */
  const own = $derived(
    s.own && s.own.written < s.own.need ? rowsOf({ lab: undefined }, s).find((r) => r.at)?.at : null,
  );
</script>

{#if s.running}<p role="status">
    <i class="lamp"></i><span class="cut">
      {{
        test: "Trying it",
        submit: "The hidden tests are looking at it",
        final: "Scoring it on the hidden data",
        grade: "Checking the report",
      }[s.running.action]}
    </span><span class="num">{Math.max(0, Math.round((now - s.running.since) / 1000))} s</span><Button
      look="quiet"
      size="s"
      icon={Square}
      onclick={() => labs.stop(ref)}
    >
      Stop
    </Button>
  </p>{:else if said}<div role="status" class={["said", said.ok ? "ok" : "bad"]}>
    {#if said.ok}<Check size={14} strokeWidth={2.25} />{:else}<X size={14} strokeWidth={2.25} />{/if}
    <div>
      <Said text={said.text} />
      {#if said.list?.length}<ul>
          {#each said.list as one (one)}<li><Said text={one} /></li>{/each}
        </ul>{/if}
      {#if said.more}<button class="more" onclick={() => void labs.open(ref)}>What its program said</button>{/if}
    </div>
  </div>{/if}
{#if !s.running && all && !passed && x && own}<button class="next" onclick={() => void labs.write(ref, own!)}>
    <span class="label">Next</span><span class="cut">
      {s.own!.written ? "Go on with tests of your own" : "Write tests of your own"}: {s.own!.need} have to count
    </span><ArrowRight size={14} />
  </button>{:else if !s.running && all && !passed && x}<button
    class="next"
    onclick={() => void labs.judge(ref, x.kind === "open" ? "grade" : "submit")}
  >
    <span class="label">Next</span><span class="cut">
      {said && !said.ok ? "Submit it again" : "Submit it: the hidden tests have a look too"}
    </span><kbd aria-hidden="true">{pretty("Alt+Y")}</kbd><ArrowRight size={14} />
  </button>{:else if !s.running && passed && today.here?.ref === ref && today.after}<button
    class="next"
    onclick={() => void today.on()}
  >
    <span class="label">Next today</span><span class="cut">{today.after.name}</span><kbd aria-hidden="true">
      {pretty("Alt+G")}
    </kbd><ArrowRight size={14} />
  </button>{:else if !s.running && passed && next}<button class="next" onclick={() => void labs.start(next!.ref)}>
    <span class="label">Next</span><span class="cut">{next.no}: {next.title}</span><ArrowRight size={14} />
  </button>{/if}

<style>
  p,
  .said {
    display: flex;
    align-items: baseline;
    gap: 9px;
    padding: 10px 13px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    color: var(--ink-2);
    font: 450 13.5px/1.5 var(--sans);
  }
  .said > :global(svg) {
    flex: none;
    translate: 0 2.5px;
  }
  .said div {
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .said :global(code) {
    color: var(--ink);
    font: 500 0.92em/1.4 var(--mono);
  }
  ul {
    margin: 4px 0 0;
    padding-left: 18px;
    list-style: disc;
  }
  .more {
    display: block;
    margin-top: 3px;
    color: var(--path);
    font: 500 13px/1.5 var(--sans);
  }
  .more:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .ok :global(svg) {
    color: var(--ok);
  }
  .bad :global(svg) {
    color: var(--bad);
  }
  .lamp {
    flex: none;
    align-self: center;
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
  .next kbd {
    margin-left: auto;
    color: var(--ink-4);
  }
  .next .cut + :global(svg) {
    margin-left: auto;
  }
  .next :global(svg) {
    flex: none;
    color: var(--path);
  }
</style>
