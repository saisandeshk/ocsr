<script lang="ts" module>
  import type { Route } from "../../../../shared/types";
  let show: ((r: Route) => void) | undefined;
  export const addRecordings = (r: Route) => show?.(r);
</script>

<script lang="ts">
  // Recordings for a route that one follows already: each video of a playlist beside the lecture that it is. The reader sees the pairs
  // before anything is added. Videos that fit no lecture for certain can be taken as steps of their own.
  import { ListVideo } from "@lucide/svelte";
  import { lacks } from "../../../../shared/recordings";
  import { clipOf } from "../../../../shared/web";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import { grab } from "../../ui/grab";
  import { routeOf } from "../route/route.svelte";
  import { listOf, save } from "./course.svelte";
  import { Draft, type Tapes } from "./draft.svelte";
  import { long, room } from "./kinds";
  import Tick from "./Tick.svelte";
  let open = $state(false);
  let id = $state("");
  const route = $derived(routeOf(id));
  let text = $state("");
  let asked = "";
  let wait = $state(false);
  let busy = $state(false);
  let wrong = $state("");
  let got = $state<Tapes>();
  show = (r) => {
    id = r.id;
    // Whoever has found the playlist here has it open.
    text = desk.sources.map((s) => listOf(s.url ?? "")).find((l) => l) ?? "";
    asked = wrong = "";
    got = undefined;
    wait = false;
    open = true;
    void look();
  };
  async function look() {
    const list = listOf(text.trim());
    if (!list || list === asked) return;
    asked = list;
    wrong = "";
    got = undefined;
    wait = true;
    try {
      const now = await api.post<Tapes>(`/routes/${id}/recordings`, { url: list });
      if (asked !== list) return;
      got = {
        ...now,
        pairs: now.pairs.map((p) => ({ ...p, on: true })),
        rest: now.rest.map((s) => ({ ...s, on: false })),
      };
    } catch (e: any) {
      if (asked !== list) return;
      wrong = e.message;
      asked = ""; // the same one can be asked for again
    }
    wait = false;
  }
  function send(e: Event) {
    e.preventDefault();
    if (wait || busy) return;
    if (got) return void add();
    if (listOf(text.trim())) return void look();
    if (!text.trim()) return;
    wrong = clipOf(text.trim())
      ? "That is a single video. The address of a playlist has “list=” in it."
      : "That is not a playlist on YouTube. The address of one has “list=” in it.";
  }

  const steps = $derived(route?.stages.flatMap((g) => g.steps.map((s) => ({ ...s, links: s.links ?? [] }))) ?? []);
  const at = $derived(new Map(steps.map((s) => [s.key, s])));
  const lectures = $derived(steps.filter((s) => s.what === "lecture"));
  const taken = $derived([...(got?.pairs ?? []), ...(got?.rest ?? [])].filter((x) => x.on).length);
  const many = $derived(`${taken || ""} ${taken === 1 ? "recording" : "recordings"}`.trim());
  const free = $derived(lectures.filter(lacks).length);
  const bare = $derived(free === lectures.length);
  const says = $derived.by(() => {
    if (!got) return "";
    const n = got.pairs.length;
    if (!n && !got.rest.length) return "Everything in it is on the route already";
    if (!n)
      return `${bare ? "None of its videos is certainly a lecture of this route" : free ? "It has nothing for the lectures that are still without a recording" : "Every lecture has its recording already"}. Those that you tick become steps at its end`;
    return bare && n <= free
      ? `${n} of ${free} lectures ${n === 1 ? "has its recording" : "have their recording"} here`
      : `${n} more ${got.pairs.every((p) => at.get(p.key)?.what === "lecture") ? "lecture" : "step"}${n === 1 ? " has its recording" : "s have their recording"} here`;
  });
  // Deleted in another window.
  $effect(() => {
    if (!route) open = false;
  });
  const some = $derived(got?.rest.filter((s) => s.on).length ?? 0);
  async function add() {
    if (!got || !route || !taken || busy) return;
    busy = true;
    const n = many;
    try {
      const d = Draft.from(route);
      d.record(got);
      await save(id, d.out(), d.changed);
      open = false;
      toast(`Added ${n}`);
    } catch (e) {
      fail(e);
    } finally {
      busy = false;
    }
  }
</script>

{#snippet length(seconds?: number)}<small class="num">{seconds ? long(seconds) : ""}</small>{/snippet}
{#snippet footer()}<Button look="quiet" onclick={() => (open = false)}>Cancel</Button><Button
    look="solid"
    {busy}
    disabled={!taken}
    onclick={add}
  >
    Add {many}
  </Button>{/snippet}
<Dialog bind:open title="Add recordings" width={720} {footer}>
  <div class="all" data-path={route?.path}>
    <form onsubmit={send}>
      <label class="field big">
        <ListVideo size={16} strokeWidth={1.75} /><input
          {@attach grab}
          bind:value={text}
          oninput={() => {
            wrong = "";
            void look();
          }}
          placeholder="Paste the link to a playlist on YouTube"
          aria-label="Link to a playlist"
          spellcheck="false"
          autocomplete="off"
        />
      </label>
    </form>
    {#if wrong}<p class="wrong" role="alert">{wrong}</p>{:else if wait}<p class="wait">
        Reading the playlist<span></span>
      </p>{:else if !got}<p>
        Each video goes to the lecture that it is. You see the pairs before anything is added.
      </p>{:else}<p class="says"><b>{got.title}</b>{says}</p>
      {#if got.note}<p class="note">{got.note}</p>{/if}
      {#if got.pairs.length + got.rest.length}<div class="list" style:--no={room([...steps, ...got.rest])}>
          {#if got.pairs.length}<ul>
              {#each got.pairs as p (p.key)}{const s = $derived(at.get(p.key))}
                <li class={{ off: !p.on }}>
                  <Tick on={p.on} label={s?.title ?? ""} turn={() => (p.on = !p.on)} />
                  <span class="no">{s?.no ?? ""}</span><span class="name cut">{s?.title}</span><span class="tape cut">
                    {p.said}
                  </span>{@render length(p.links.reduce((n, l) => n + (l.seconds ?? 0), 0))}
                </li>{/each}
            </ul>{/if}
          {#if got.rest.length}<ul>
              <li class="head">
                <Tick
                  on={some === got.rest.length}
                  some={some > 0 && some < got.rest.length}
                  label="All that fit no lecture"
                  turn={() => {
                    const on = some < got!.rest.length;
                    for (const s of got!.rest) s.on = on;
                  }}
                />
                <h3>{got.pairs.length || !bare ? "Fits no lecture for certain" : "The videos in it"}</h3>
                <small class="num">{got.rest.length}</small>
              </li>
              {#each got.rest as s (s.links[0].url)}<li class={["alone", { off: !s.on }]}>
                  <Tick on={s.on} label={s.title} turn={() => (s.on = !s.on)} />
                  <span class="no">{s.no ?? ""}</span><span class="name cut">{s.title}</span>{@render length(
                    s.links[0].seconds,
                  )}
                </li>{/each}
            </ul>{/if}
        </div>{/if}{/if}
  </div>
</Dialog>

<style>
  .all {
    container-type: inline-size;
  }
  p {
    margin-top: 12px;
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
  }
  .wrong {
    color: var(--bad);
  }
  .says {
    color: var(--ink-2);
  }
  .says b {
    display: block;
    color: var(--ink);
    font: 550 14px/1.45 var(--sans);
  }
  .note {
    margin-top: 2px;
    color: var(--ink-4);
    font: var(--t-ui);
  }
  .wait {
    position: relative;
    padding-bottom: 12px;
    overflow: hidden;
  }
  .wait span {
    position: absolute;
    left: 0;
    bottom: 0;
    width: 30%;
    height: 2px;
    border-radius: 2px;
    background: var(--path);
    animation: come 1.3s 0.2s var(--ease) infinite alternate backwards;
  }
  @keyframes come {
    from {
      translate: 0 0;
    }
    to {
      translate: 233% 0;
    }
  }
  .list {
    max-height: min(50vh, 520px);
    margin: 10px -10px 0 -7px;
    padding-right: 10px;
    overflow: auto;
  }
  ul + ul {
    margin-top: 14px;
  }
  li {
    display: grid;
    grid-template-columns: 30px auto minmax(0, 1fr) minmax(0, 1fr) 56px;
    align-items: center;
    border-radius: var(--r-2);
    color: var(--ink);
    font: 400 13.5px/1.45 var(--sans);
  }
  li:not(.head):hover {
    background: var(--hover);
  }
  .alone {
    grid-template-columns: 30px auto minmax(0, 1fr) 56px;
  }
  .head {
    grid-template-columns: 30px minmax(0, 1fr) auto;
  }
  h3 {
    font: 600 13.5px/1.45 var(--sans);
  }
  .no {
    width: var(--no);
    overflow: hidden;
    color: var(--ink-4);
    font: 400 12px/18px var(--mono);
    font-feature-settings: "tnum";
  }
  .tape {
    padding-left: 16px;
    color: var(--ink-3);
  }
  .off .name,
  .off .tape {
    color: var(--ink-4);
  }
  small {
    justify-self: end;
    padding-right: 8px;
    font-size: 11.5px;
  }
  @container (width < 480px) {
    /* The video goes below its lecture. */
    li:not(.head, .alone) {
      grid-template-columns: 30px auto minmax(0, 1fr) 56px;
      padding: 3px 0;
    }
    li:not(.head, .alone) .tape {
      grid-area: 2 / 3;
      padding: 0;
      font-size: 12.5px;
    }
  }
</style>
