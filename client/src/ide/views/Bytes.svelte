<script lang="ts">
  // A file that is not text: its bytes, sixteen to a row, read from the server as they scroll into view. Text that is too
  // long to be loaded shows its lines.
  import { untrack } from "svelte";
  import { SvelteMap } from "svelte/reactivity";
  import { enc } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import Button from "../../ui/Button.svelte";
  import { ide } from "../ide.svelte";
  import { size } from "../views";
  import Lines from "./Lines.svelte";
  let { path, at }: { path: string; at: number } = $props();
  const ROW = 20;
  const PART = 16384;
  // As the server says it with every part. The list of files knows only how long it was when it was made.
  let total = $state(untrack(() => ide.known.get(path)?.size ?? 0));
  const file = $derived(`/workspaces/${desk.ws!.id}/file/${enc(path)}`);
  const url = $derived(`/api${file}?raw=1`);
  let raw = $state(false);
  let lines = $state(0);
  let top = $state(0);
  let high = $state(400);
  let error = $state(false);
  const parts = new SvelteMap<number, Uint8Array | null>();
  let start = $state.raw<Uint8Array>();
  // Browsers limit how tall a page may be; past that the first part of the file has to do.
  const rows = $derived(Math.min(Math.ceil(total / 16), 1_500_000));
  const from = $derived(Math.max(0, Math.floor(top / ROW) - 8));
  const to = $derived(Math.min(rows, from + Math.ceil(high / ROW) + 16));
  const wide = $derived(Math.max(6, (total - 1).toString(16).length));
  $effect(() => {
    at;
    url;
    parts.clear();
  });
  $effect(() => {
    const last = Math.min(Math.floor((to * 16 - 1) / PART), Math.ceil(total / PART) - 1);
    for (let p = Math.floor((from * 16) / PART); !p || p <= last; p++)
      if (!parts.has(p)) {
        parts.set(p, null);
        fetch(url, { headers: { Range: `bytes=${p * PART}-${(p + 1) * PART - 1}` } })
          .then(async (r) => {
            if (!r.ok && r.status !== 416) throw 0; // 416: it is empty
            total = Number(r.headers.get("Content-Range")?.split("/")[1]);
            const b = new Uint8Array(r.ok ? await r.arrayBuffer() : []);
            parts.set(p, b);
            if (!p) start = b;
          })
          .catch(() => (error = true));
      }
  });
  const row = (n: number) => {
    const b = parts.get(Math.floor((n * 16) / PART));
    const o = (n * 16) % PART;
    return b ? [...b.subarray(o, o + 16)] : [];
  };
  const hex = (b: number) => b.toString(16).padStart(2, "0");
  const sign = (b: number) => (b > 32 && b < 127 ? String.fromCharCode(b) : b === 32 ? " " : "·");
  // What the first bytes say this is.
  const kind = $derived.by(() => {
    const b = start;
    if (!b) return "";
    const s = String.fromCharCode(...b.subarray(0, 16));
    return s.startsWith("\x7fELF")
      ? (["", "Object file", "Program", "Program or shared library", "Core dump"][b[16]] ?? "ELF file")
      : s.startsWith("PK\x03\x04")
        ? "Zip archive"
        : s.startsWith("\x1f\x8b")
          ? "Gzip archive"
          : s.startsWith("!<arch>")
            ? "Static library"
            : s.startsWith("SQLite format 3")
              ? "SQLite database"
              : s.startsWith("\x93NUMPY")
                ? "NumPy array"
                : s.startsWith("\0asm")
                  ? "WebAssembly"
                  : total > 8 << 20 && b.length && !b.some((x) => x < 9)
                    ? "Large text"
                    : "Not text";
  });
  const long = $derived(kind === "Large text");
</script>

<div class="tool">
  <span class="cut">{kind}</span><span class="num">
    {size(total)}{#if long && lines}{" · "}{lines.toLocaleString("en")} lines{/if}
  </span><i></i>{#if long}<Button look="quiet" size="s" onclick={() => (raw = !raw)}>
      {raw ? "Show its lines" : "Show its bytes"}
    </Button>{/if}{#if total <= 32 << 20}<Button look="quiet" size="s" onclick={() => ide.open(path, { as: "text" })}>
      {long ? "Open it all" : "Open as text anyway"}
    </Button>{/if}
</div>
{#if error}<p class="faint">This file could not be read.</p>{/if}
{#if long && !raw}<Lines
    {file}
    {at}
    {total}
    bind:count={lines}
  />{:else}<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div
    class="list"
    tabindex="0"
    role="region"
    aria-label="Bytes of the file"
    onscroll={(e) => (top = e.currentTarget.scrollTop)}
    bind:clientHeight={high}
  >
    <div class="all" style:height={rows * ROW + "px"}>
      {#each { length: Math.max(0, to - from) }, i}{const n = $derived(from + i)}{const b = $derived(row(n))}
        <div class="row" style:top={n * ROW + "px"}>
          <span class="at">{(n * 16).toString(16).padStart(wide, "0")}</span><span class="hex">
            {#each b as x, j}<b class={[{ zero: !x, gap: j === 8 }]}>{hex(x)}</b>{/each}
          </span><span class="text">{b.map(sign).join("")}</span>
        </div>{/each}
    </div>
  </div>{/if}

<style>
  .tool {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px 0 14px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-3);
  }
  i {
    flex: 1;
  }
  p {
    padding: 14px;
  }
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline-offset: -2px;
  }
  .all {
    position: relative;
    min-width: max-content;
  }
  .row {
    position: absolute;
    display: flex;
    gap: 22px;
    height: 20px;
    padding: 0 14px;
    font: 12.5px/20px var(--mono);
    white-space: pre;
  }
  .at {
    color: var(--ink-4);
  }
  .hex {
    display: inline-flex;
    gap: 7px;
    min-width: calc(32ch + 15 * 7px + 8px);
  }
  b {
    font-weight: 400;
    color: var(--ink-2);
  }
  .gap {
    margin-left: 8px;
  }
  .zero {
    color: var(--ink-4);
  }
  .text {
    color: var(--ink-3);
  }
</style>
