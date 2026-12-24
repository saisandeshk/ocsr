<script lang="ts">
  // The machine code of the file beside it, as the compiler writes it. A line and its instructions share a tint; pointing
  // at either shows the other, and the foot of the view says in words what the instruction does.
  import { Copy, SlidersHorizontal } from "@lucide/svelte";
  import { onMount } from "svelte";
  import { explain, type Asm, type AsmLine, type AsmOptions } from "../../../../shared/asm";
  import { langOf } from "../../../../shared/syntax";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { prefs } from "../../core/prefs.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { runner } from "./run.svelte";
  import { code } from "./words";
  let { path }: { path?: string } = $props();
  const shows = new Set(["c", "cpp", "rust", "zig"]);
  const levels = [
    ["-O0", "Every step as written, all variables in memory"],
    ["-Og", "Tidy, and still close to the source"],
    ["-O1", "Simple optimizations"],
    ["-O2", "What most programs are built with"],
    ["-O3", "Everything for speed: unrolled loops, vectors"],
    ["-Os", "As small as possible"],
  ];

  /* ── Which file, and how ──────────────────────────────────────────────── */
  let picked = $state<string | null>(null);
  let edits = $state(0);
  const front = () => (ide.active && ide.tab && !ide.tab.virtual && shows.has(langOf(ide.active)) ? ide.active : null);
  $effect(() => {
    const p = front();
    if (p) picked = p;
  });
  const file = $derived(picked ?? path ?? null);
  const lang = $derived(file ? langOf(file) : "");
  const how = $derived((desk.ws?.ide.asm || {}) as AsmOptions);
  const level = $derived(how.opt || "-Og");
  const set = (c: Partial<AsmOptions>) => desk.set({ ide: { ...desk.ws!.ide, asm: { ...how, ...c } } });
  let got = $state.raw<Asm | null>(null);
  let now = $state.raw<Asm | null>(null);
  let of = $state("");
  let busy = $state(false);
  let broken = $state("");
  let turn: AbortController | undefined;
  let asked = "";
  async function load(p: string, o: AsmOptions) {
    turn?.abort();
    const c = (turn = new AbortController());
    busy = true;
    broken = "";
    try {
      const a = await api.post<Asm>(
        `/asm/${desk.ws!.id}`,
        { path: p, text: await ide.text(p), options: o },
        { signal: c.signal },
      );
      if (c.signal.aborted) return;
      now = a;
      if (a.ok) {
        if (of !== p) {
          sel = -1;
          hot = 0;
        }
        got = a;
        of = p;
      } else if (of !== p) got = null;
    } catch (e: any) {
      if (e?.name !== "AbortError") {
        broken = e.message;
        now = null;
      }
    } finally {
      if (turn === c) busy = false;
    }
  }
  $effect(() => {
    if (!file || !desk.ws) return;
    void edits;
    const p = file;
    const k = runner.kept(p).options || {};
    const o: AsmOptions = { opt: level, syntax: how.syntax, hardening: how.hardening, std: k.std, flags: k.flags };
    const key = JSON.stringify([p, o]);
    const typed = asked === key;
    asked = key;
    const t = setTimeout(() => void load(p, o), typed ? 260 : 0);
    return () => clearTimeout(t);
  });

  /* ── The rows in view ─────────────────────────────────────────────────── */
  let list: HTMLElement;
  let top = $state(0);
  let height = $state(600);
  let sel = $state(-1);
  let hover = $state(-1);
  let hot = $state(0);
  const size = $derived(prefs.fontSize - 0.5);
  const H = $derived(Math.round(size * 1.55));
  const lines = $derived(got?.lines ?? []);
  const first = $derived(Math.max(0, Math.floor(top / H) - 8));
  const last = $derived(Math.min(lines.length, Math.ceil((top + height) / H) + 8));
  const wide = $derived(
    lines.reduce((n, l) => Math.max(n, l.text.length + (l.t === "op" ? 11 : 4) + (noteOf(l)?.length || 0)), 0),
  );
  // Tints are given in the order lines appear in the source, so neighbors differ.
  const tints = $derived(
    new Map(
      [...new Set(lines.flatMap((l) => (l.t === "op" && l.src ? [l.src] : [])))]
        .sort((a, b) => a - b)
        .map((s, i) => [s, i % 8]),
    ),
  );
  const count = $derived(lines.reduce((n, l) => n + Number(l.t === "op"), 0));
  function noteOf(l: AsmLine) {
    return (
      l.note ?? (l.t === "op" && l.to !== undefined && got!.lines[l.to].t !== "fn" ? got!.lines[l.to].note : undefined)
    );
  }
  // Jumps inside a function are drawn in the margin, short ones nearest to the code.
  const jumps = $derived.by(() => {
    const out: { from: number; to: number; lane: number }[] = [];
    const ends = lines
      .map((l, i) => ({ l, i }))
      .filter(({ l }) => l.t === "op" && l.to !== undefined && l.op![0] === "j" && lines[l.to].t === "label")
      .map(({ l, i }) => ({ from: i, to: l.to!, lane: 0 }))
      .sort((a, b) => Math.abs(a.to - a.from) - Math.abs(b.to - b.from));
    for (const j of ends) {
      const a = Math.min(j.from, j.to);
      const b = Math.max(j.from, j.to);
      const used = new Set(
        out
          .filter((o) => Math.min(o.from, o.to) <= b && Math.max(o.from, o.to) >= a && o.to !== j.to)
          .map((o) => o.lane),
      );
      const same = out.find((o) => o.to === j.to && !used.has(o.lane));
      let n = same?.lane ?? 0;
      while (used.has(n)) n++;
      j.lane = n;
      out.push(j);
    }
    return out;
  });
  const lanes = $derived(
    Math.min(
      5,
      jumps.reduce((n, j) => Math.max(n, j.lane + 1), 0),
    ),
  );
  const margin = $derived(lanes ? lanes * 7 + 12 : 6);
  const drawn = $derived(
    jumps.filter((j) => j.lane < 5 && Math.min(j.from, j.to) < last && Math.max(j.from, j.to) >= first),
  );
  const at = $derived(hover >= 0 ? hover : sel);
  const says = $derived(got && got.arch === "x86-64" && at >= 0 ? explain(lines, at, got.syntax) : null);
  const line = $derived(at >= 0 ? lines[at] : undefined);
  const mid = (i: number) => i * H + H / 2;
  const arc = (j: { from: number; to: number; lane: number }) => {
    const x = margin - 7 - j.lane * 7;
    const r = 3;
    const d = j.to > j.from ? 1 : -1;
    return `M${margin - 1} ${mid(j.from)}H${x + r}Q${x} ${mid(j.from)} ${x} ${mid(j.from) + d * r}V${mid(j.to) - d * r}Q${x} ${mid(j.to)} ${x + r} ${mid(j.to)}H${margin - 3}`;
  };
  const pieces =
    /("(?:[^"\\]|\\.)*")|(%[a-z]\w*|\b(?:[re]?(?:ax|bx|cx|dx|si|di|sp|bp)|r\d+[dwb]?|[abcd][lh]|[sd]il|[sb]pl|[xyz]mm\d+|rip)\b)|([$]?-?\b(?:0x[\da-f]+|\d+)\b)|([A-Za-z_.][\w.$@]*)|([^\w%$".]+|.)/g;
  const paint = (t: string) =>
    [...t.matchAll(pieces)].map((m) => [
      m[0],
      m[1]
        ? "str"
        : m[2]
          ? "reg"
          : m[3]
            ? "num"
            : m[4]
              ? /^(?:PTR|BYTE|WORD|DWORD|QWORD|OFFSET|FLAT|XMMWORD|YMMWORD)$/.test(m[4])
                ? "dim"
                : "sym"
              : "dim",
    ]);
  const show = (i: number) => {
    const y = i * H;
    if (y < list.scrollTop + 8 || y > list.scrollTop + list.clientHeight - 3 * H)
      list.scrollTo({ top: Math.max(0, y - list.clientHeight / 3), behavior: "smooth" });
  };

  /* ── Both ways ────────────────────────────────────────────────────────── */
  const editor = () => {
    const m = file && ide.model(file);
    return m ? ide.monaco?.editor.getEditors().find((e) => e.getModel() === m) : undefined;
  };
  $effect(() => {
    if (of && got)
      ide.mark(
        "asm",
        of,
        [...tints].map(([line, t]) => ({ line, whole: true, class: `tint-${t}` })),
      );
  });
  $effect(() => {
    if (of && hot && tints.has(hot))
      ide.mark("asm-on", of, [{ line: hot, whole: true, class: `tint-${tints.get(hot)} tint-on` }]);
    else ide.unmark("asm-on");
  });
  function pick(i: number) {
    sel = i;
    const l = lines[i];
    if (l?.src && of === file) {
      hot = l.src;
      editor()?.revealLineInCenterIfOutsideViewport(l.src, 0);
    }
  }
  function follow(i: number) {
    const to = lines[i]?.to;
    if (to !== undefined) {
      sel = to;
      show(to);
    }
  }
  $effect(() => {
    void ide.editor;
    void of;
    const e = file && of === file ? editor() : null;
    if (!e) return;
    const near = (n: number) => {
      if (tints.has(n)) {
        hot = n;
        return true;
      }
      return false;
    };
    const all = [
      e.onMouseMove((x) => {
        const n = x.target.position?.lineNumber ?? 0;
        if (n !== hot) near(n) || (hot = 0);
      }),
      e.onMouseLeave(() => {
        hot = sel >= 0 ? (lines[sel]?.src ?? 0) : 0;
      }),
      e.onDidChangeCursorPosition((x) => {
        if (x.reason !== 3 && x.source !== "mouse") return;
        const n = x.position.lineNumber;
        if (!near(n)) return;
        const rows = lines.flatMap((l, i) => (l.src === n && l.t === "op" ? [i] : []));
        sel = rows[0];
        if (!rows.some((i) => i * H >= list.scrollTop && (i + 1) * H <= list.scrollTop + list.clientHeight))
          show(rows[0]);
      }),
    ];
    return () => all.forEach((d) => d.dispose());
  });
  function key(e: KeyboardEvent) {
    const d = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (d) {
      e.preventDefault();
      let i = sel + d;
      while (lines[i] && lines[i].t === "gap") i += d;
      if (lines[i]) {
        hover = -1;
        pick(i);
        const y = i * H;
        if (y < list.scrollTop) list.scrollTop = y;
        else if (y + H > list.scrollTop + list.clientHeight) list.scrollTop = y + H - list.clientHeight;
      }
    } else if (e.key === "Enter") follow(sel);
  }
  onMount(() => {
    const off = ide.onChange((p) => {
      if (p === file) edits++;
    });
    const o = new ResizeObserver(() => (height = list.clientHeight));
    o.observe(list);
    return () => {
      off();
      o.disconnect();
      turn?.abort();
      ide.unmark("asm");
      ide.unmark("asm-on");
    };
  });

  const copy = () =>
    navigator.clipboard
      .writeText(
        lines
          .map((l) =>
            l.t === "fn" || l.t === "label" ? l.text + ":" : l.t === "gap" ? "" : `        ${l.op!.padEnd(8)}${l.text}`,
          )
          .join("\n") + "\n",
      )
      .then(() => toast("Copied"), fail);
  const menu = (): Item[] => [
    { heading: "Written the way of" },
    {
      label: "AT&T",
      note: "gcc, CS:APP",
      checked: how.syntax !== "intel" && lang !== "zig",
      disabled: lang === "zig",
      run: () => set({ syntax: "att" }),
    },
    {
      label: "Intel",
      note: "manuals, most tools",
      checked: how.syntax === "intel" || lang === "zig",
      run: () => set({ syntax: "intel" }),
    },
    "line",
    ...(lang === "c" || lang === "cpp"
      ? [
          {
            label: "Protection against attacks",
            checked: !!how.hardening,
            run: () => set({ hardening: !how.hardening }),
          },
          "line" as const,
        ]
      : []),
    { label: "Copy all of it", icon: Copy, disabled: !lines.length, run: () => void copy() },
  ];
</script>

<div class="asm">
  <div class="tools">
    <div class="seg" role="group" aria-label="Optimization">
      {#each levels as [v, about]}<button
          aria-pressed={level === v}
          {@attach tip(about)}
          onclick={() => set({ opt: v })}
        >
          {v.slice(1)}
        </button>{/each}
    </div>
    <span class={["num cut", { busy }]}>
      {busy && !got ? "Compiling" : got ? `${count.toLocaleString("en")} instructions` : ""}
    </span>
    <Menu items={menu} align="end" width={232}>
      {#snippet button({ toggle, open })}<Button
          look="quiet"
          size="s"
          icon={SlidersHorizontal}
          label="How it is written"
          pressed={open}
          onclick={toggle}
        />{/snippet}
    </Menu>
  </div>
  {#if now && !now.ok && now.error}<button
      class="bad"
      onclick={() =>
        file && now?.error?.line && void ide.open(file, { line: now.error.line, column: now.error.column })}
    >
      <i></i><span>
        {#each code(now.error.message.replace(/[‘’]/g, "`")) as [t, c]}{#if c}<code>{t}</code>{:else}{t}{/if}{/each}
      </span>{#if now.error.line}<span class="num">line {now.error.line}</span>{/if}
    </button>{:else if broken}<p class="bad"><i></i><span>{broken}</span></p>{/if}
  <!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_no_noninteractive_tabindex -->
  <div
    class={["list", { old: got && (!now?.ok || of !== file) }]}
    bind:this={list}
    role="listbox"
    aria-label="Assembly"
    aria-activedescendant={sel >= 0 ? `asm-${sel}` : undefined}
    tabindex="0"
    onscroll={() => (top = list.scrollTop)}
    onkeydown={key}
    onpointerleave={() => {
      hover = -1;
      hot = sel >= 0 ? (lines[sel]?.src ?? 0) : 0;
    }}
    style:font-size="{size}px"
    style:--h="{H}px"
  >
    <div class="all" style:height="{lines.length * H + 24}px" style:min-width="calc({wide + 8}ch + {margin + 24}px)">
      <svg width={margin} height={lines.length * H} aria-hidden="true">
        {#each drawn as j (j.from)}<path d={arc(j)} class={{ on: j.from === at || j.to === at }} /><path
            d="M{margin - 6} {mid(j.to) - 3}l4 3l-4 3"
            class={{ on: j.from === at || j.to === at }}
          />{/each}
      </svg>
      {#each lines.slice(first, last) as l, k (first + k)}{const i = $derived(first + k)}{const note = $derived(
          noteOf(l),
        )}
        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_interactive_supports_focus -->
        <div
          id="asm-{i}"
          role="option"
          aria-selected={i === sel}
          class={[
            "r",
            l.t,
            l.src && l.t === "op" ? `tint-${tints.get(l.src)}` : "",
            { on: !!hot && l.src === hot && l.t === "op", now: i === at && l.t === "op", lib: l.lib },
          ]}
          style:top="{i * H}px"
          style:padding-left="{margin}px"
          onpointerenter={() => {
            hover = i;
            hot = l.src && l.t === "op" ? l.src : 0;
          }}
          onclick={() => pick(i)}
        >
          {#if l.t === "op"}<span class="n">{l.src ?? ""}</span><span class="o">{l.op}</span><span class="a">
              {#each paint(l.text) as [t, c]}{#if c === "sym" && l.to !== undefined && t === lines[l.to].text}<button
                    class="to"
                    tabindex="-1"
                    onclick={(e) => {
                      e.stopPropagation();
                      follow(i);
                    }}
                  >
                    {t}
                  </button>{:else}<i class={c}>{t}</i>{/if}{/each}
            </span>{#if note}<span class="note">{note}</span>{/if}
          {:else if l.t === "fn"}<b>{l.text}</b>{#if l.src}<span class="num">line {l.src}</span>{/if}
          {:else if l.t === "label"}<span class="l">{l.text}</span>{#if note}<span class="note">{note}</span>{/if}
          {:else if l.t === "data"}<span class="d">{l.op}</span><span class="a">
              {#each paint(l.text) as [t, c]}<i class={c}>{t}</i>{/each}
            </span>{/if}
        </div>{/each}
    </div>
    {#if got && !lines.length}<div class="none">
        <p>Nothing in this file becomes machine code yet.</p>
        <p class="faint">Write a function and its instructions appear here.</p>
      </div>{/if}
  </div>
  <div class="foot">
    {#if says}<p class="t">
        <b>{says.title}</b><code>{line!.op}</code>{#if line?.lib}<span class="num cut">from {line.lib}</span>{/if}
      </p>
      <p>{says.text}</p>
      {#if says.registers.length}<p class="regs">
          {#each says.registers as r}<span><code>{r.name}</code> {r.role}</span>{/each}
        </p>{/if}
    {:else if got}<p class="faint">
        Point at an instruction to read what it does. {got.hidden
          ? `${got.hidden.toLocaleString("en")} library ${got.hidden === 1 ? "function is" : "functions are"} left out.`
          : ""}
      </p>
      <p class="cmd cut" {@attach tip(got.command)}>{got.command}</p>{/if}
  </div>
</div>

<style>
  .asm {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--bg);
    container-type: inline-size;
  }
  .tools {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px 0 8px;
    border-bottom: 1px solid var(--line);
  }
  .tools > .num {
    margin-left: auto;
  }
  .busy {
    opacity: 0.5;
  }
  .seg {
    display: flex;
    gap: 1px;
  }
  .seg button {
    height: 23px;
    padding: 0 7px;
    border-radius: 5px;
    font: 500 11.5px/1 var(--mono);
    color: var(--ink-3);
  }
  .seg button:hover {
    color: var(--ink);
    background: var(--hover);
  }
  .seg [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .bad {
    display: flex;
    align-items: baseline;
    gap: 9px;
    flex: none;
    width: 100%;
    padding: 6px 13px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
    color: var(--ink-2);
  }
  button.bad:hover {
    background: var(--hover);
  }
  .bad > i {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--bad);
    translate: 0 -1px;
  }
  .bad .num {
    margin-left: auto;
    white-space: nowrap;
  }
  .list {
    position: relative;
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding-top: 8px;
    font-family: var(--mono);
    line-height: var(--h);
    outline: none;
    transition: opacity var(--fast);
  }
  .old {
    opacity: 0.45;
  }
  .all {
    position: relative;
  }
  svg {
    position: absolute;
    left: 0;
    top: 0;
    z-index: 1;
    pointer-events: none;
  }
  path {
    fill: none;
    stroke: var(--line-3);
    stroke-width: 1.2;
  }
  path.on {
    stroke: var(--path);
    stroke-width: 1.6;
  }
  .r {
    position: absolute;
    left: 0;
    right: 0;
    height: var(--h);
    display: flex;
    align-items: baseline;
    white-space: pre;
    cursor: default;
    color: var(--ink-2);
  }
  .op[class*="tint-"] {
    background: color-mix(in srgb, var(--tint) 9%, transparent);
  }
  .op.on {
    background: color-mix(in srgb, var(--tint) 24%, transparent);
  }
  .now {
    box-shadow: inset 2px 0 var(--path);
  }
  .op.now:not([class*="tint-"]) {
    background: var(--hover);
  }
  .n {
    flex: none;
    width: 4ch;
    padding-right: 1ch;
    text-align: right;
    color: var(--ink-4);
    font-size: 0.86em;
  }
  .o {
    flex: none;
    width: 9ch;
    margin-left: 1ch;
    color: var(--s-keyword);
  }
  .o + .a {
    margin-left: 0;
  }
  .a i,
  .to {
    font-style: normal;
  }
  .reg {
    color: var(--s-type);
  }
  .num,
  .a .num {
    color: var(--ink-4);
  }
  .a .num {
    font-size: inherit;
    color: var(--s-number);
    letter-spacing: 0;
  }
  .str {
    color: var(--s-string);
  }
  .sym,
  .to {
    color: var(--s-function);
  }
  .dim {
    color: var(--s-punct);
  }
  .to {
    font: inherit;
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  .to:hover {
    text-decoration-color: currentColor;
  }
  .lib .o,
  .lib .a i {
    color: var(--ink-4);
  }
  .note {
    margin-left: 3ch;
    color: var(--s-comment);
  }
  .note::before {
    content: "; ";
  }
  .fn {
    align-items: center;
    gap: 1.5ch;
  }
  .fn b {
    padding-left: 1ch;
    color: var(--ink);
    font: 600 1em/1 var(--mono);
  }
  .label .l {
    padding-left: 5ch;
    color: var(--s-function);
  }
  .d {
    flex: none;
    width: 9ch;
    margin-left: 5ch;
    color: var(--ink-4);
  }
  .none {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    gap: 6px;
    padding: 16px;
    text-align: center;
    font: var(--t-ui);
    color: var(--ink-3);
  }
  .foot {
    flex: none;
    height: 92px;
    overflow: auto;
    padding: 9px 13px 8px;
    border-top: 1px solid var(--line);
    background: var(--surface);
    color: var(--ink-2);
    line-height: 1.5;
  }
  .t {
    display: flex;
    align-items: baseline;
    gap: 9px;
    color: var(--ink);
  }
  .t b {
    font: var(--t-strong);
  }
  code {
    font: 500 0.92em/1 var(--mono);
    color: var(--s-keyword);
  }
  .bad code {
    color: var(--ink);
  }
  .regs {
    display: flex;
    flex-wrap: wrap;
    gap: 0 16px;
    color: var(--ink-3);
    font-size: 12px;
  }
  .regs code {
    color: var(--s-type);
  }
  .cmd {
    margin-top: 5px;
    font: 400 11.5px/1.5 var(--mono);
    color: var(--ink-4);
  }
  @container (max-width: 360px) {
    .tools > .num {
      display: none;
    }
    .tools > :global(:last-child) {
      margin-left: auto;
    }
    .seg button {
      padding: 0 5px;
    }
  }
</style>
