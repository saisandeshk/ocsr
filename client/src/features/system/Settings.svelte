<script lang="ts">
  // This desk: the machine behind it, its version, its laptops, its disk, its courses and its tools.
  import { Check, Copy } from "@lucide/svelte";
  import type { Disk, Tools } from "../../../../shared/system";
  import { api } from "../../core/api";
  import { on } from "../../core/events.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { here } from "./here.svelte";
  /** `own`: a copy that ocsr fetched, and not a folder of the reader's. */
  type Course = { id: string; title: string; here: boolean; own: boolean; progress?: number };
  let disk = $state.raw<Disk | null>(null);
  let tools = $state.raw<Tools | null>(null);
  let wrong = $state("");
  let copied = $state("");
  let all = $state(false);
  let sure = $state(false);
  let checking = $state(false);
  let courses = $state.raw<Course[]>([]);
  /** Parts that are here and could not be read. */ let hurt = $state.raw<string[]>([]);
  let faults = $state.raw<Record<string, string>>({});
  let fetching = $state(false);
  let newest = $state(false);
  const s = $derived(here.about);
  const u = $derived(here.update);
  const missing = $derived(tools?.tools.filter((t) => t.get) ?? []);
  const linger = $derived(s?.runs === "service" && !s.boot);
  const none = "\u00a0"; // a line that is on its way keeps its height
  const fresh = $derived(s?.updated?.state === "updated" && !u?.behind ? s.updated.changes : []);
  const news = $derived(u?.behind ? u.changes : fresh);
  const note = $derived(
    u?.behind
      ? `. ${u.behind} ${u.behind === 1 ? "change" : "changes"} since then:`
      : u?.why
        ? `. ${u.why}`
        : here.looking && !u
          ? ". Looking for a newer one"
          : fresh.length
            ? ", the newest there is. It brought:"
            : u
              ? ", the newest there is"
              : "",
  );
  const load = () => {
    wrong = "";
    const bad = (e: any) => {
      wrong = e.message;
    };
    here.load().catch(bad);
    if (!here.doing) void here.look();
    api.get<Disk>("/system/disk").then((d) => (disk = d), bad);
    api.get<Tools>("/system/tools").then((t) => (tools = t), bad);
    material();
  };
  const material = () =>
    api.get<{ sources: Course[]; hurt: string[] }>("/content").then(
      (c) => {
        courses = c.sources;
        hurt = c.hurt;
      },
      () => {},
    ); // when the desk is away, the others say so
  load();
  $effect(() =>
    on("content", (e) => {
      if (e.error) faults = { ...faults, [e.source]: e.error };
      if (e.progress === undefined) void material();
      else courses = courses.map((c) => (c.id === e.source ? { ...c, progress: e.progress } : c));
    }),
  );
  async function renew() {
    if (fetching) return;
    fetching = true;
    newest = false;
    faults = {};
    try {
      ({ sources: courses, hurt } = await api.post<{ sources: Course[]; hurt: string[] }>("/content/refresh"));
      newest = true;
    } catch (e) {
      fail(e);
    } finally {
      fetching = false;
    }
  }
  const size = (n: number) =>
    n < 1 << 20
      ? `${Math.ceil(n / 1024)} KB`
      : n < 1 << 30
        ? `${(n / (1 << 20)).toFixed(n < 10 << 20 ? 1 : 0)} MB`
        : `${(n / (1 << 30)).toFixed(n < 100 * (1 << 30) ? 1 : 0)} GB`;
  const date = (t: string | number) =>
    new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const sum = (d: Disk) => d.work.workspaces + d.work.library + d.work.history + d.work.progress;
  const parts = (d: Disk) =>
    (
      [
        ["Workspaces", d.work.workspaces],
        ["library", d.work.library],
        ["earlier versions", d.work.history],
        ["progress", d.work.progress],
      ] as const
    )
      .filter((p) => p[1])
      .map(([k, n]) => `${k} ${size(n)}`)
      .join(", ");
  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      copied = text;
      setTimeout(() => (copied = ""), 1400);
    } catch (e) {
      fail(e);
    }
  }
  async function again() {
    checking = true;
    try {
      tools = await api.get<Tools>("/system/tools?again=1");
    } catch (e) {
      fail(e);
    } finally {
      checking = false;
    }
  }
  async function empty() {
    if (!sure) {
      sure = true;
      setTimeout(() => (sure = false), 4000);
      return;
    }
    sure = false;
    try {
      await api.del("/trash");
      disk = await api.get<Disk>("/system/disk?again=1");
      toast("The trash is empty");
    } catch (e) {
      fail(e);
    }
  }
</script>

{#snippet line(what: string, text: string)}<div class="paste">
    {#if what}<span class="faint">{what}</span>{/if}<code>{text}</code><Button
      look="quiet"
      size="s"
      icon={copied === text ? Check : Copy}
      label={copied === text ? "Copied" : "Copy"}
      onclick={() => copy(text)}
    />
  </div>{/snippet}
{#if wrong}<p class="wrong"><span>{wrong}</span><Button size="s" onclick={load}>Try again</Button></p>{/if}
{#if s || !wrong}
  <div class={["row", { open: linger }]}>
    <span>
      <b>{s?.name ?? none}</b><small>
        {s ? `${s.os}, ${s.cores} cores, ${Math.round(s.memory / 2 ** 30)} GB of memory` : none}
      </small>
      <small>
        {!s
          ? none
          : s.boot
            ? "ocsr starts with the machine"
            : s.runs === "service"
              ? "ocsr starts when you log in there. To start it with the machine, run this there once:"
              : "ocsr runs until the machine restarts. Opening it from a laptop starts it again."}
      </small>
    </span>
  </div>
  {#if linger}<div class="more">{@render line("", "loginctl enable-linger")}</div>{/if}

  <div class={["row", { open: news.length }]}>
    <span>
      Version {s?.version ?? ""} <span class="num">{s?.commit ?? ""}</span><small
        class={{ bad: here.failed && !here.doing }}
        aria-live="polite"
      >
        {here.doing || here.failed || (s ? `${date(s.date)}${note}` : none)}
      </small>
    </span>
    {#if here.doing}<Button look="solid" busy disabled>Updating</Button>{:else if u?.behind}<Button
        look="solid"
        onclick={() => here.start()}
      >
        {here.failed ? "Try again" : "Update"}
      </Button>{:else}<Button busy={here.looking} onclick={() => here.look(true)}>Look again</Button>{/if}
  </div>
  {#if news.length}<div class="more">
      <ul class="news">
        {#each all ? news : news.slice(0, 5) as c, i (i)}<li>{c}</li>{/each}
      </ul>
      {#if news.length > 5 && !all}<button onclick={() => (all = true)}>and {news.length - 5} more</button>{/if}
    </div>{/if}

  <div class="row">
    <span>
      Backup<small>All of {s?.home ?? "~/ocsr"} as one file. This desk's key is in it, so keep it private.</small>
    </span><Button onclick={() => here.backup()}>Back up</Button>
  </div>
  <div class={["row", { open: here.adding && s }]}>
    <span>Laptops<small>{s ? s.laptops.join(", ") || "None is set up yet" : none}</small></span><Button
      pressed={here.adding}
      onclick={() => (here.adding = !here.adding)}
    >
      Set up another
    </Button>
  </div>
  {#if here.adding && s}<div class="more">
      {#if s.lines.windows}{@render line(
          "Paste this in PowerShell on Windows",
          s.lines.windows,
        )}{/if}{#if s.lines.linux}{@render line(
          "Or in a terminal on Linux",
          s.lines.linux,
        )}{/if}{#if s.lines.tab}{@render line(
          "Or install nothing: this opens the way for a browser, each time",
          s.lines.tab,
        )}{/if}{#if s.laptops.length}{@render line(
          `To lock a laptop out, run this on ${s.name}`,
          `ocsr laptop remove ${s.laptops.length === 1 ? s.laptops[0] : "NAME"}`,
        )}{/if}
    </div>{/if}

  <h3 class="label">On the disk</h3>
  <div class="row">
    <span>Your work<small>{disk ? parts(disk) || "Nothing yet" : none}</small></span><span class="num">
      {disk ? size(sum(disk)) : ""}
    </span>
  </div>
  {#if disk?.work.trash}<div class="row">
      <span>Trash<small>Deleted workspaces and books, until you empty it</small></span><span class="end">
        <span class="num">{size(disk.work.trash)}</span><Button size="s" onclick={empty}>
          {sure ? "Delete for good" : "Empty"}
        </Button>
      </span>
    </div>{/if}
  <div class="row">
    <span>
      Fetched and prepared<small>
        In {s?.cache ?? "~/.cache/ocsr"}. It can be deleted, and comes back when it is needed.
      </small>
    </span><span class="num">{disk ? size(disk.cache) : ""}</span>
  </div>
  <div class="row">
    <span>
      Free{#if disk && disk.free < 3 * 2 ** 30}<small class="warn">
          Compilers and language servers need about 3 GB
        </small>{/if}
    </span><span class="num">{disk ? size(disk.free) : ""}</span>
  </div>

  {#if courses.length}<div class="head">
      <h3 class="label">Courses</h3>
      {#if courses.some((c) => c.own || !c.here)}<Button look="quiet" size="s" busy={fetching} onclick={renew}>
          Fetch the newest
        </Button>{/if}
    </div>
    <ul class="tools">
      {#each courses as c (c.id)}<li>
          <span class="cut">{c.title}</span>{#if c.progress !== undefined}<span class="num">
              {Math.round(c.progress * 100)}%
            </span>{:else}<span class="later">
              {!c.here
                ? "not here yet"
                : c.own
                  ? newest && !faults[c.id]
                    ? "the newest there is"
                    : "fetched by ocsr"
                  : "in your folder"}
            </span>{/if}
        </li>{/each}
    </ul>
    {#each hurt as h (h)}<p class="wrong">
        {h} could not be read and is left out. <code>ocsr logs</code> says what is wrong in it.
      </p>{/each}
    {#each Object.values(faults) as f (f)}<p class="fault">{f}</p>{/each}{/if}

  <div class="head">
    <h3 class="label">Tools</h3>
    <Button look="quiet" size="s" busy={checking} onclick={again}>Look again</Button>
  </div>
  <ul class="tools">
    {#each tools?.tools.filter((t) => !t.get) ?? [] as t (t.name)}<li>
        <span class="sign lang">{t.sign}</span><span class="cut">{t.name}</span>{#if t.version}<span class="num">
            {t.version}
          </span>{:else}<span class="later">when first needed</span>{/if}
      </li>{/each}
  </ul>
  {#each missing as t (t.name)}<div class="gone">
      <span class="sign lang">{t.sign}</span><span>{t.name} is missing</span>{@render line("", t.get)}
    </div>{/each}
  {#if tools?.own.length}<p class="fetched faint">Fetched by ocsr</p>
    <ul class="tools own">
      {#each tools.own as t (t.name)}<li>
          <span class="cut">{t.name}</span><span class="num">{t.version}</span>
        </li>{/each}
    </ul>{/if}
{/if}

<style>
  .row b {
    color: var(--ink);
    font-weight: 600;
  }
  .row > span:first-child {
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .row > .num,
  .end .num {
    color: var(--ink-3);
    font-size: 12px;
    white-space: nowrap;
  }
  .row.open {
    border-bottom: 0;
  }
  .end {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .row small.bad {
    color: var(--bad);
  }
  .row small.warn {
    color: var(--warn);
  }
  .wrong {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    padding: 6px 0;
    color: var(--ink);
  }
  h3 {
    margin: 24px 0 2px;
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 24px -6px 4px 0;
  }
  .head h3 {
    margin: 0;
  }
  .more {
    padding: 0 0 10px;
    border-bottom: 1px solid var(--line);
  }
  .more button {
    padding-left: 14px;
    color: var(--ink-3);
  }
  .more button:hover {
    color: var(--ink);
  }
  .paste {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 3px 6px;
    margin: 0 0 6px;
  }
  .paste .faint {
    grid-column: 1 / -1;
    font-size: 12px;
  }
  .paste code {
    height: 30px;
    padding: 0 10px;
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink-2);
    font: 11.5px/30px var(--mono);
    font-variant-ligatures: none;
    white-space: nowrap;
    overflow-x: auto;
    scrollbar-width: none;
    user-select: all;
  }
  .news li {
    position: relative;
    padding: 2px 0 2px 14px;
    font-size: 12.5px;
    color: var(--ink-2);
  }
  .news li::before {
    content: "";
    position: absolute;
    left: 2px;
    top: 10px;
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: var(--line-3);
  }
  .tools {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 0 26px;
    min-height: 30px;
  }
  .tools li {
    display: flex;
    align-items: center;
    gap: 9px;
    min-width: 0;
    height: 30px;
    color: var(--ink);
  }
  .tools .num {
    margin-left: auto;
    color: var(--ink-3);
    white-space: nowrap;
  }
  .later {
    margin-left: auto;
    color: var(--ink-4);
    font-size: 12px;
  }
  .own {
    margin-top: 6px;
  }
  .fetched {
    margin-top: 12px;
    font-size: 12px;
  }
  .fault {
    margin-top: 4px;
    color: var(--bad);
    font-size: 12.5px;
  }
  .gone {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    align-items: center;
    gap: 4px 9px;
    padding: 6px 0 0;
    color: var(--ink);
  }
  .gone > :global(.paste) {
    grid-column: 2;
    margin: 0;
  }
</style>
