<script lang="ts">
  // When to stop, or what to print instead.
  import type { Point } from "../../../../shared/debug";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import { dbg } from "./debugger.svelte";
  let open = $state(false);
  let p = $state<Point | null>(null);
  $effect(() => {
    if (dbg.edit) {
      p = { ...dbg.edit };
      open = true;
    }
  });
  const shut = () => {
    dbg.edit = null;
    p = null;
  };
  const says = $derived(p?.log !== undefined && p.kind === "line");
  function save(e: Event) {
    e.preventDefault();
    if (!p) return;
    const x: Point = {
      ...p,
      if: p.if?.trim() || undefined,
      hits: p.hits?.trim() || undefined,
      log: says ? p.log?.trim() || undefined : undefined,
      name: p.name?.trim(),
      expr: p.expr?.trim(),
    };
    if ((x.kind === "function" && !x.name) || (x.kind === "data" && !x.expr)) return;
    dbg.put(x);
    open = false;
  }
</script>

<Dialog
  bind:open
  title={p?.kind === "function"
    ? "Stop when a function is called"
    : p?.kind === "data"
      ? "Stop when a value changes"
      : says
        ? "Print instead of stopping"
        : "Stop here only when"}
  width={430}
  onclose={shut}
>
  {#if p}<form onsubmit={save}>
      {#if p.kind === "function"}<label>
          <span>Function</span><!-- svelte-ignore a11y_autofocus --><input
            autofocus
            bind:value={p.name}
            placeholder="push"
            spellcheck="false"
          />
        </label>{:else if p.kind === "data"}<label>
          <span>Value</span><!-- svelte-ignore a11y_autofocus --><input
            autofocus
            bind:value={p.expr}
            placeholder="list->length"
            spellcheck="false"
          />
        </label>
      {:else if says}<label>
          <span>Text</span><!-- svelte-ignore a11y_autofocus --><input
            autofocus
            bind:value={p.log}
            placeholder={"n is {n}, next is {n->next}"}
            spellcheck="false"
          />
        </label>
        <p>What stands in braces is worked out each time.</p>{/if}
      {#if p.kind !== "data"}<label>
          <span>{says ? "Only when" : "Is true"}</span><!-- svelte-ignore a11y_autofocus --><input
            autofocus={p.kind === "line" && !says}
            bind:value={p.if}
            placeholder="n == NULL"
            spellcheck="false"
          />
        </label><label>
          <span>Which time</span><input
            bind:value={p.hits}
            placeholder="every time, or 3, or % 10"
            spellcheck="false"
          />
        </label>{/if}
      <div class="end"><Button look="solid" type="submit">Save</Button></div>
    </form>{/if}
</Dialog>

<style>
  form {
    display: grid;
    gap: 10px;
  }
  label {
    display: grid;
    grid-template-columns: 90px minmax(0, 1fr);
    align-items: center;
    color: var(--ink-3);
    font-size: 12.5px;
  }
  input {
    height: 32px;
    padding: 0 10px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    font: 400 13px/1 var(--mono);
    outline: none;
  }
  input:focus {
    border-color: var(--path-mid);
  }
  input::placeholder {
    color: var(--ink-4);
  }
  p {
    margin-left: 90px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .end {
    display: flex;
    justify-content: flex-end;
    margin-top: 4px;
  }
</style>
