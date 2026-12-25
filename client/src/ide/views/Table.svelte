<script lang="ts">
  // A CSV or TSV file as a table. Click a column to sort by it. Only the rows in view are drawn.
  // With `page` it shows a table that lives elsewhere, and fetches the rows it comes to.
  import { ArrowDown, ArrowUp } from "@lucide/svelte";
  import type { Page } from "../../../../shared/cells";
  import { api, enc } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import Button from "../../ui/Button.svelte";
  import { ide } from "../ide.svelte";
  let {
    path,
    at,
    page,
    turn,
  }: {
    path: string;
    at: number;
    page?: (from: number, count: number) => Promise<Page>;
    /** Changes when the rows may have. */ turn?: () => unknown;
  } = $props();
  const ROW = 26;
  const PART = 200;
  const MOST = 1_000_000; // a page can be no higher
  let all = $state.raw<string[][] | null>(null);
  let error = $state("");
  let top = $state(0);
  let high = $state(500);
  let by = $state(-1);
  let down = $state(false);
  let box = $state<HTMLElement>();
  // Quotes, doubled quotes and line breaks inside them; the separator is whichever the first line uses most.
  function parse(text: string) {
    const first = text.slice(0, text.search(/\r?\n|$/));
    const sep = path.toLowerCase().endsWith(".tsv")
      ? "\t"
      : [",", ";", "\t", "|"].reduce((a, b) => (first.split(b).length > first.split(a).length ? b : a));
    const out: string[][] = [];
    let row: string[] = [];
    let i = 0;
    while (i < text.length) {
      let cell: string;
      if (text[i] === '"') {
        let j = i + 1;
        let s = "";
        for (;;) {
          const k = text.indexOf('"', j);
          if (k < 0) {
            s += text.slice(j);
            j = text.length;
            break;
          }
          s += text.slice(j, k);
          if (text[k + 1] === '"') {
            s += '"';
            j = k + 2;
          } else {
            j = k + 1;
            break;
          }
        }
        cell = s;
        i = j;
        while (i < text.length && text[i] !== sep && text[i] !== "\n") i++;
      } else {
        let j = i;
        while (j < text.length && text[j] !== sep && text[j] !== "\n") j++;
        cell = text.slice(i, j).replace(/\r$/, "");
        i = j;
      }
      row.push(cell);
      if (text[i] === sep) {
        i++;
        if (i === text.length) row.push("");
        else if (text[i] !== "\n") continue;
        else row.push("");
      }
      if (i >= text.length || text[i] === "\n") {
        out.push(row);
        row = [];
        i++;
      }
    }
    return out;
  }
  // Elsewhere: what is known of it, and the parts that were fetched.
  let far = $state.raw<Page | null>(null);
  let parts = $state.raw(new Map<number, Page | null>());
  $effect(() => {
    if (!page) return;
    turn?.();
    let live = true;
    page(0, PART).then(
      (p) => {
        if (!live) return;
        far = p;
        parts = new Map([[0, p]]);
        error = "";
      },
      (e) => live && (error = e.message),
    );
    return () => {
      live = false;
    };
  });
  $effect(() => {
    if (!page || !far) return;
    for (let n = Math.floor(from / PART); n * PART < to; n++) {
      if (parts.has(n)) continue;
      const mine = far;
      parts = new Map(parts).set(n, null);
      page(n * PART, PART).then(
        (p) => far === mine && (parts = new Map(parts).set(n, p)),
        (e) => far === mine && (error = e.message),
      );
    }
  });
  const rowAt = (i: number) => {
    const p = parts.get(Math.floor(i / PART));
    return [p?.rows[i % PART] ?? [], i, p?.index[i % PART] ?? ""] as const;
  };
  $effect(() => {
    if (page) return;
    at;
    const p = path;
    let live = true;
    api.get(`/workspaces/${desk.ws!.id}/file/${enc(p)}`).then(
      (f) => {
        if (!live) return;
        if (typeof f.text !== "string") return (error = "This table is too large to show.");
        all = parse(f.text);
        error = "";
      },
      (e) => live && (error = e.message),
    );
    return () => {
      live = false;
    };
  });
  const number = (s: string) => s.trim() !== "" && Number.isFinite(Number(s.replace(/,(?=\d{3}\b)/g, "")));
  const value = (s: string) => Number(s.replace(/,(?=\d{3}\b)/g, ""));
  // A first row without any numbers above rows that have some is a heading.
  const named = $derived(!!all && all.length > 1 && !all[0].some(number));
  const head = $derived(far ? far.columns.map((c) => c.name) : named ? all![0] : null);
  const body = $derived(all ? (named ? all.slice(1) : all) : []);
  const columns = $derived(body.reduce((n, r) => Math.max(n, r.length), head?.length ?? 0));
  const sample = $derived(far ? far.rows : body.slice(0, 300));
  const kinds = $derived(
    Array.from({ length: columns }, (_, c) => {
      if (far) return far.columns[c].number;
      const has = sample.filter((r) => r[c]?.trim());
      return has.length > 0 && has.every((r) => number(r[c]));
    }),
  );
  const widths = $derived(
    Array.from({ length: columns }, (_, c) =>
      Math.min(
        340,
        Math.max(54, 26 + 7.4 * Math.max((head?.[c] ?? "").length + 2, ...sample.map((r) => (r[c] ?? "").length))),
      ),
    ),
  );
  const count = $derived(far ? Math.min(far.total, MOST) : body.length);
  // What lives elsewhere is only sorted when all of it is here.
  const sorts = $derived(!far || far.total <= far.rows.length);
  const sorted = $derived.by(() => {
    const body_ = far ? (sorts ? far.rows : []) : body;
    if (by < 0) return body_.map((r, i) => [r, i] as const);
    const n = kinds[by];
    const sign = down ? -1 : 1;
    const order = new Intl.Collator(undefined, { numeric: true });
    return body_
      .map((r, i) => [r, i] as const)
      .sort(([a, i], [b, j]) => {
        const x = a[by] ?? "";
        const y = b[by] ?? "";
        return !x.trim() || !y.trim()
          ? Number(!x.trim()) - Number(!y.trim()) || i - j
          : sign * (n ? value(x) - value(y) : order.compare(x, y)) || i - j;
      });
  });
  const from = $derived(Math.max(0, Math.floor(top / ROW) - 10));
  const to = $derived(Math.min(count, from + Math.ceil(high / ROW) + 20));
  const seen = $derived(
    sorts
      ? sorted.slice(from, to).map(([r, i]) => [r, i, far?.index[i] ?? String(i + 1)] as const)
      : Array.from({ length: to - from }, (_, k) => rowAt(from + k)),
  );
  const label = $derived(Math.max(String(count).length, ...(far?.index ?? []).slice(0, 100).map((x) => x.length)));
  const grid = $derived(`${Math.min(260, Math.max(44, 20 + 8 * label))}px ${widths.map((w) => w + "px").join(" ")}`);
  const sort = (c: number) => {
    if (by !== c) {
      by = c;
      down = false;
    } else if (!down) down = true;
    else {
      by = -1;
      down = false;
    }
    box?.scrollTo({ top: 0 });
  };
</script>

<div class="tool">
  <span class="num">
    {#if all || far}{(far?.total ?? count).toLocaleString("en")}
      {count === 1 ? "row" : "rows"} · {(far?.wide ?? columns).toLocaleString("en")}
      {columns === 1 ? "column" : "columns"}{/if}
  </span>{#if far && (far.wide || far.total > MOST)}<span class="faint">
      The first {far.wide ? `${columns} columns` : `${MOST.toLocaleString("en")} rows`} are shown
    </span>{/if}<i></i>{#if !page}<Button look="quiet" size="s" onclick={() => ide.open(path, { as: "text" })}>
      Open as text
    </Button>{/if}
</div>
{#if error}<p class="faint">{error}</p>{:else if (all || far) && !count}<p class="faint">
    This table is empty.
  </p>{:else if all || far}
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div
    class="room"
    tabindex="0"
    role="region"
    aria-label="Table"
    bind:this={box}
    bind:clientHeight={high}
    onscroll={(e) => (top = e.currentTarget.scrollTop)}
  >
    <div
      class="table"
      role="table"
      aria-rowcount={count}
      style:--grid={grid}
      style:height={(count + 1) * ROW + 24 + "px"}
    >
      <div class="row head" role="row">
        <span class="no" role="columnheader"></span>{#each widths as _, c}<button
            role="columnheader"
            aria-sort={by === c ? (down ? "descending" : "ascending") : undefined}
            class={[{ right: kinds[c] }]}
            disabled={!sorts}
            onclick={() => sort(c)}
          >
            <span class="cut">
              {head?.[c] ?? String.fromCharCode(65 + (c % 26)) + (c >= 26 ? Math.floor(c / 26) : "")}
            </span>{#if by === c}{#if down}<ArrowDown size={12} />{:else}<ArrowUp size={12} />{/if}{/if}
          </button>{/each}
      </div>
      {#each seen as [r, i, name], k (i)}<div
          class="row"
          role="row"
          style:transform={`translateY(${(from + k) * ROW}px)`}
        >
          <span class="no cut">{name}</span>{#each widths as _, c}<span
              role="cell"
              class={["cut", { right: kinds[c] }]}
              title={(r[c] ?? "").length > 40 ? r[c] : undefined}
            >
              {r[c] ?? ""}
            </span>{/each}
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
  }
  i {
    flex: 1;
  }
  p {
    padding: 24px;
  }
  .room {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline-offset: -2px;
  }
  .table {
    position: relative;
    min-width: max-content;
  }
  .row {
    position: absolute;
    left: 0;
    top: 26px;
    display: grid;
    grid-template-columns: var(--grid);
    height: 26px;
    border-bottom: 1px solid var(--line);
    font: 12.5px/25px var(--mono);
    color: var(--ink-2);
  }
  .row:not(.head):hover {
    background: var(--surface);
  }
  .row > * {
    padding: 0 10px;
    border-right: 1px solid var(--line);
  }
  .no {
    position: sticky;
    left: 0;
    background: var(--bg);
    color: var(--ink-4);
    text-align: right;
  }
  .right {
    text-align: right;
    justify-content: flex-end;
  }
  .head {
    position: sticky;
    top: 0;
    z-index: 2;
    background: var(--bg);
  }
  .head button {
    display: flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
    font: 550 12.5px/1.5 var(--sans);
    color: var(--ink);
  }
  .head button:hover:not(:disabled) {
    background: var(--hover);
  }
  .head button:disabled {
    opacity: 1;
  }
  .head .no {
    z-index: 1;
  }
</style>
