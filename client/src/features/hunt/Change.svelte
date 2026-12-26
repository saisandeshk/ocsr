<script lang="ts">
  // Lines that gave way to others, in color, with their numbers in the program as it was.
  import type { Piece } from "../../../../shared/hunts";
  let { pieces, label }: { pieces: (Piece & { above?: string })[]; label: string } = $props();
  /** Without the blanks that all lines of a piece begin with: it stands far to the right in the program, and here it need not. */
  const rows = (p: Piece & { above?: string }) => {
    const all = [
      ...(p.above !== undefined ? [{ html: p.above, sign: " ", no: p.at - 1 }] : []),
      ...p.was.map((html, i) => ({ html, sign: "−", no: p.at + i })),
      ...p.now.map((html) => ({ html, sign: "+", no: 0 })),
    ];
    const edge = Math.min(...all.filter((r) => r.html.trim()).map((r) => /^ */.exec(r.html)![0].length));
    return all.map((r) => ({ ...r, html: r.html.slice(Number.isFinite(edge) ? edge : 0) }));
  };
</script>

<div class="change" role="group" aria-label={label}>
  {#each pieces as p, i (i)}<div class="piece">
      {#each rows(p) as r}<div class={["row", { was: r.sign === "−", now: r.sign === "+", above: r.sign === " " }]}>
          <span class="no" aria-hidden="true">{r.no || ""}</span><span class="sign_">{r.sign}</span><code>
            {@html r.html}
          </code>
        </div>{/each}
    </div>{/each}
</div>

<style>
  .change {
    overflow-x: auto;
    border: 1px solid var(--line);
    border-radius: var(--r-3);
    background: var(--bg);
    font: 400 12.5px/1.6 var(--mono);
  }
  .piece {
    width: max-content;
    min-width: 100%;
    padding: 7px 0;
  }
  .piece + .piece {
    border-top: 1px solid var(--line);
  }
  .row {
    display: flex;
    padding-right: 14px;
  }
  /* It is there for finding the place, and does not make the piece any wider. */
  .above {
    contain: inline-size;
    overflow: clip;
  }
  .no {
    flex: none;
    width: 40px;
    color: var(--ink-4);
    text-align: right;
    user-select: none;
  }
  .sign_ {
    flex: none;
    width: 28px;
    color: var(--ink-4);
    text-align: center;
    user-select: none;
  }
  @container (width < 420px) {
    .no {
      display: none;
    }
  }
  code {
    font: inherit;
    color: var(--s-text);
    white-space: pre;
  }
  .was {
    background: color-mix(in srgb, var(--bad) 13%, transparent);
  }
  .now {
    background: color-mix(in srgb, var(--ok) 13%, transparent);
  }
  .was .sign_ {
    color: var(--bad);
  }
  .now .sign_ {
    color: var(--ok);
  }
</style>
