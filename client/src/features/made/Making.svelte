<script lang="ts">
  // An exercise while it is being made. The task can be read already; its tests are written and tried meanwhile. Then the page turns
  // into that of the exercise, in the same place.
  import { onMount, untrack } from "svelte";
  import { Play, RotateCw } from "@lucide/svelte";
  import type { Making } from "../../../../shared/made";
  import type { Source } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { prefs } from "../../core/prefs.svelte";
  import { fail } from "../../core/toast.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { fetchDoc, thing } from "../lesson/docs";
  import "../lesson/lesson.css";
  import { onColor, paint } from "../notes/color";
  import { told } from "../notes/markdown";
  import { onMath } from "../notes/math";
  import Station from "../topic/Station.svelte";
  import Another from "../ask/Another.svelte";
  import { makings } from "./made.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.ref!;
  const m = $derived<Making | undefined>(makings.now[id]);
  let gone = $state("");
  let version = $state(0);
  onMount(() => {
    if (!m)
      api.get<Making>("/made/making/" + id).then(
        (x) => (makings.now[id] ??= x),
        (e) => (gone = e.message),
      );
    const again = () => version++;
    const off = [onColor(again), onMath(again)];
    return () => off.forEach((f) => f());
  });
  // The exercise takes the place of this page, whether it is in front or not.
  $effect(() => {
    const ref = m?.step === "ready" && m.ref;
    if (!ref) return;
    void fetchDoc(ref).then((d) =>
      untrack(() => {
        const n: Source = { ...thing(d), id: crypto.randomUUID().slice(0, 8) };
        desk.set({
          sources: desk.sources.map((s) => (s.id === source.id ? n : s)),
          ...(desk.ws?.active === source.id ? { active: n.id } : {}),
        });
      }),
    );
  });
  let busy = $state(false);
  async function again() {
    busy = true;
    await makings.again(source).catch(fail);
    busy = false;
  }
  const draw = (text: string) => (node: HTMLElement) => {
    void version;
    node.innerHTML = told(text, desk.ws!.id);
    paint(node);
  };
  const steps = ["The task", "A solution", "Its tests", "A trial"];
  /** How far it is: which of the four is being done. */
  const at = $derived(
    !m || m.step === "none" || m.step === "failed"
      ? -1
      : m.step === "ready"
        ? 4
        : m.step === "trying" || m.step === "mending"
          ? 3
          : m.part === "tests"
            ? 2
            : m.part === "solution" || m.part === "starter"
              ? 1
              : 0,
  );
  const said = $derived(
    m?.step === "mending"
      ? "Something in it was not right. It is being mended."
      : m?.step === "trying"
        ? "Its tests are tried on the solution, and on the empty beginning."
        : at === 0 && !m?.task
          ? `Reading “${source.title}”`
          : "",
  );
</script>

<div class="making" style:--read="{prefs.readSize}px" aria-busy={at >= 0 && at < 4}>
  <div class="tools"><span class="cut">{source.by ?? "An exercise for you"}</span></div>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div class="view" tabindex="0" role="document" aria-label={m?.title ?? "An exercise for you"}>
    {#if gone || m?.step === "failed" || m?.step === "none"}<Blank
        page
        alert
        title={m?.step === "none" ? "Nothing to program here" : "It did not work out"}
      >
        {gone || m?.why}{#snippet action()}{#if m?.step === "failed"}<Button icon={RotateCw} {busy} onclick={again}>
              Try again
            </Button><Another error={m.why} {again} />{/if}{/snippet}
      </Blank>
    {:else}<div class="page">
        <p class="eyebrow">
          <Station state="underway" size={14} ground="var(--surface)" /><span>Made for you</span>
        </p>
        <h1 class={{ wait: !m?.title }}>{m?.title ?? "An exercise"}</h1>
        <div class="do">
          <Button look="path" size="l" icon={Play} disabled>Start</Button>
          <ol aria-label="How far it is">
            {#each steps as s, n (s)}<li class={{ past: n < at, on: n === at }} aria-current={n === at || undefined}>
                <i></i><span>{s}</span>
              </li>{/each}
          </ol>
        </div>
        {#if m?.task}<article class="lesson">
            <section class="sec">
              <h2>What to build</h2>
              <div class="task" {@attach draw(m.task)}></div>
            </section>
          </article>{/if}
        {#if said}<p class="said" role="status">{said}</p>{/if}
      </div>{/if}
  </div>
</div>

<style>
  .making {
    display: flex;
    flex-direction: column;
    height: 100%;
    background: var(--surface);
  }
  /* Everything stands where it stands on the page of an exercise (features/lesson/Reader), which takes its place. */
  .tools {
    display: flex;
    align-items: center;
    flex: none;
    height: var(--h-tool);
    padding: 0 12px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-2);
    font: 450 12.5px/26px var(--sans);
  }
  .view {
    flex: 1;
    min-height: 0;
    overflow: hidden auto;
    outline: none;
    container-type: inline-size;
    font-size: var(--read);
  }
  .page {
    max-width: calc(43em + 108px);
    margin: 0 auto;
    padding: 38px 40px 90px;
  }
  h1 {
    margin: 0.36em 0 0.62em;
    font: 660 1.94em/1.15 var(--sans);
    letter-spacing: -0.028em;
  }
  .wait {
    color: var(--ink-4);
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 14px 24px;
    margin: 0 0 2em;
  }
  ol {
    display: flex;
    padding-top: 2px;
  }
  /* A small line of its own: the stations it passes until one can start. */
  li {
    position: relative;
    display: grid;
    justify-items: start;
    gap: 5px;
    min-width: 92px;
    color: var(--ink-4);
    font: 500 11px/1.2 var(--mono);
  }
  li i {
    position: relative;
    z-index: 1;
    width: 9px;
    height: 9px;
    border: 2px solid var(--line-3);
    border-radius: 50%;
    background: var(--surface);
  }
  li:not(:last-child)::before {
    content: "";
    position: absolute;
    top: 3.5px;
    left: 9px;
    right: 0;
    height: 2px;
    background: var(--line-2);
  }
  .past i {
    border-color: var(--path);
    background: var(--path);
  }
  .past:not(:last-child)::before {
    background: var(--path);
  }
  .on {
    color: var(--ink-2);
  }
  .on i {
    border-color: var(--path);
    animation: breathe 0.9s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.35;
    }
  }
  .said {
    margin-top: 1.4em;
    color: var(--ink-4);
    font: var(--t-ui);
  }
  .task :global(pre) {
    margin: 0 0 var(--gap);
    padding: 12px 14px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    font: 400 0.87em/1.6 var(--mono);
    overflow: auto;
  }
  .task :global(pre code) {
    padding: 0;
    background: none;
    font: inherit;
    white-space: pre;
  }
  @container (width >= 620px) {
    .page {
      padding-left: 58px;
      padding-right: 50px;
    }
  }
  @container (width < 620px) {
    .page {
      padding: 26px 22px 70px;
    }
  }
</style>
