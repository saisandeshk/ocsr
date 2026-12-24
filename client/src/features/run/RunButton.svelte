<script lang="ts">
  // Run, which is Stop while something runs, and beside it how this file is run.
  import { ChevronDown, Play, Square } from "@lucide/svelte";
  import { langName, langOf } from "../../../../shared/syntax";
  import { can, run } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { runner } from "./run.svelte";
  let sheet: HTMLElement;
  let chev: HTMLElement;
  let open = $state(false);
  const path = $derived(runner.path);
  const lang = $derived(path ? langOf(path) : "");
  const k = $derived(runner.kept());
  const o = $derived(k.options || {});
  const native = $derived(lang === "c" || lang === "cpp");
  const stops = $derived(runner.busy);
  const levels = $derived(
    lang === "rust" || lang === "zig" ? ["-O0", "-O2", "-O3", "-Os"] : ["-O0", "-Og", "-O1", "-O2", "-O3", "-Os"],
  );
  const optimizes = $derived(native || lang === "rust" || lang === "zig");
  const standards = $derived(
    lang === "c"
      ? ["c89", "c99", "c11", "c17", "gnu17", "c23"]
      : lang === "cpp"
        ? ["c++11", "c++14", "c++17", "c++20", "c++23", "gnu++23", "c++26"]
        : lang === "rust"
          ? ["2018", "2021", "2024"]
          : [],
  );
  // Lessons were recorded with the plain standard. Everything else speaks GNU's dialect, as the editor and the debugger do.
  const usual = $derived(
    { c: o.lesson ? "c17" : "gnu17", cpp: o.lesson ? "c++23" : "gnu++23", rust: "2024" }[lang] || "",
  );
  const checks = [
    ["", "Off"],
    ["address", "Memory"],
    ["thread", "Threads"],
  ] as const;
  const about: Record<string, string> = {
    "": "Runs at full speed. A wrong access may go unnoticed.",
    address:
      "Stops at the first access outside an array or to freed memory, and reports leaks and undefined arithmetic.",
    thread: "Reports two threads that touch the same data without a lock.",
  };
  // What is not as usual shows beside the button, so nobody wonders why a program behaves differently.
  const course = $derived(o.lesson || k.lesson);
  const signs = $derived(
    [
      o.lesson ? "lesson" : "",
      o.sanitize === "address" ? "memory" : o.sanitize === "thread" ? "threads" : "",
      o.opt && o.opt !== "-O0" ? o.opt.slice(1) : "",
      o.std && o.std !== usual ? o.std : "",
      o.flags ? "flags" : "",
      k.args ? "args" : "",
    ].filter(Boolean),
  );
  // The button says Stop only once a run has lasted long enough to be stopped; most are over before it could change.
  let long = $state(false);
  $effect(() => {
    if (!stops) {
      long = false;
      return;
    }
    const t = setTimeout(() => (long = true), 220);
    return () => clearTimeout(t);
  });
  function place() {
    sheet.showPopover();
    const a = chev.getBoundingClientRect();
    const r = sheet.getBoundingClientRect();
    sheet.style.left = Math.max(6, Math.min(a.right - r.width, innerWidth - r.width - 6)) + "px";
    sheet.style.top = Math.min(a.bottom + 6, innerHeight - r.height - 6) + "px";
  }
</script>

<div class="run">
  {#if long}<Button look="solid" size="s" icon={Square} onclick={() => runner.stop()} label="Stop" keys="Shift+F5">
      Stop
    </Button>{:else}<Button
      look="path"
      size="s"
      icon={Play}
      disabled={!path}
      onclick={() => run("run.go")}
      label={path ? `Run ${path.split("/").pop()}` : "Run"}
      keys="Mod+Enter"
    >
      Run
    </Button>{/if}
  <button
    class="how"
    bind:this={chev}
    aria-label="How this file is run"
    aria-expanded={open}
    disabled={!path}
    {@attach tip("How this file is run")}
    onclick={() => (open ? sheet.hidePopover() : place())}
  >
    {#each signs.slice(0, 2) as x}<span>{x}</span>{/each}<ChevronDown size={13} />
  </button>
</div>
<div
  bind:this={sheet}
  popover="auto"
  class="sheet opts"
  role="dialog"
  aria-label="How this file is run"
  ontoggle={(e) => {
    open = e.newState === "open";
  }}
>
  {#if open && path}
    <header>
      <b class="cut">{path.split("/").pop()}</b><span class="faint">
        {langName[lang] || ""}
      </span>{#if signs.length || k.box}<button
          class="reset"
          onclick={() => runner.keep({ args: "", box: false, options: {} })}
        >
          Back to usual
        </button>{/if}
    </header>
    {#if lang === "sql"}
      <p class="note">Runs in a PostgreSQL that belongs to this workspace. With text selected, only that runs.</p>
      <div class="acts">
        <Button
          onclick={() => {
            sheet.hidePopover();
            runner.database("bookshop");
          }}
        >
          Load the Bookshop
        </Button><Button
          onclick={() => {
            sheet.hidePopover();
            runner.database("empty");
          }}
        >
          Empty the database
        </Button>
      </div>
    {:else}
      {#if course}<label class="f check">
          <span>Exactly as in the lesson</span><input
            type="checkbox"
            checked={!!o.lesson}
            onchange={(e) => {
              runner.keep({ lesson: course });
              runner.option({ lesson: e.currentTarget.checked ? course : undefined });
            }}
          />
        </label>{#if o.lesson}<p class="note tight">
            The course's Python and environment, the same addresses, and no terminal. Turn it off to type input or see
            colors.
          </p>{/if}{/if}
      <label class="f">
        <span>Arguments</span><input
          class="text"
          spellcheck="false"
          value={k.args || ""}
          placeholder={'12 "two words"'}
          oninput={(e) => runner.keep({ args: e.currentTarget.value })}
        />
      </label>
      <div class="f">
        <span>Input</span>
        <div class="seg">
          {#each [[false, "Typed"], [true, "From a box"]] as [v, l]}<button
              aria-pressed={!!k.box === v}
              onclick={() => runner.keep({ box: v as boolean })}
            >
              {l}
            </button>{/each}
        </div>
      </div>
      {#if optimizes}<div class="f">
          <span>Optimization</span>
          <div class="seg mono">
            {#each levels as l}<button
                aria-pressed={(o.opt || "-O0") === l}
                onclick={() => runner.option({ opt: l === "-O0" ? undefined : l })}
              >
                {l.slice(1)}
              </button>{/each}
          </div>
        </div>{/if}
      {#if native}<div class="f">
          <span>Checks</span>
          <div class="seg">
            {#each checks as [v, l]}<button
                aria-pressed={(o.sanitize || "") === v}
                onclick={() => runner.option({ sanitize: v })}
              >
                {l}
              </button>{/each}
          </div>
        </div>
        <p class="note under">{about[o.sanitize || ""]}</p>{/if}
      {#if standards.length}<label class="f">
          <span>{lang === "rust" ? "Edition" : "Standard"}</span><select
            value={o.std || usual}
            onchange={(e) =>
              runner.option({ std: e.currentTarget.value === usual ? undefined : e.currentTarget.value })}
          >
            {#each standards as x}<option value={x}>
                {x.toUpperCase().replace("GNU", "GNU C").replace(/^(\d)/, "$1")}
              </option>{/each}
          </select>
        </label>{/if}
      <label class="f">
        <span>{native || lang === "rust" || lang === "zig" || lang === "go" ? "More flags" : "Flags"}</span><input
          class="text"
          spellcheck="false"
          value={o.flags || ""}
          placeholder={native ? "-Wconversion -lm" : ""}
          oninput={(e) => runner.option({ flags: e.currentTarget.value })}
        />
      </label>
      {#if native || lang === "asm" || lang === "rust" || lang === "zig"}<label class="f check">
          <span>Same addresses in every run</span><input
            type="checkbox"
            checked={!!o.fixed}
            onchange={(e) => runner.option({ fixed: e.currentTarget.checked })}
          />
        </label>{/if}
      {#if can("run.asm")}<div class="acts">
          <Button
            onclick={() => {
              sheet.hidePopover();
              void run("run.asm");
            }}
          >
            Show the assembly
          </Button>
        </div>{/if}
    {/if}
  {/if}
</div>

<style>
  .run {
    display: flex;
    align-items: center;
    margin-left: 4px;
  }
  .run :global(.b) {
    border-radius: var(--r-2) 0 0 var(--r-2);
    padding: 0 9px 0 8px;
  }
  .run :global(.b svg) {
    fill: currentColor;
  }
  .how {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 26px;
    padding: 0 5px;
    margin-left: 1px;
    border-radius: 0 var(--r-2) var(--r-2) 0;
    background: var(--path-soft);
    color: var(--path-strong);
  }
  .how:hover:not(:disabled) {
    background: var(--path-mid);
  }
  .how span {
    font: 500 10.5px/1 var(--mono);
  }
  .how span:first-child {
    padding-left: 3px;
  }
  .opts {
    position: fixed;
    inset: auto;
    margin: 0;
    width: 340px;
    max-height: 80vh;
    overflow: auto;
    padding: 14px 16px 16px;
  }
  header {
    display: flex;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 8px;
  }
  b {
    color: var(--ink);
    font: 600 13px/1.4 var(--sans);
  }
  .reset {
    margin-left: auto;
    color: var(--ink-3);
    font: 500 12px/1 var(--sans);
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-color: var(--line-3);
  }
  .reset:hover {
    color: var(--ink);
  }
  .f {
    display: grid;
    grid-template-columns: 96px minmax(0, 1fr);
    align-items: center;
    min-height: 38px;
    gap: 10px;
  }
  .f > span {
    color: var(--ink-3);
  }
  .check {
    grid-template-columns: minmax(0, 1fr) auto;
  }
  .note {
    color: var(--ink-4);
    font-size: 12px;
    line-height: 1.5;
  }
  .under {
    margin: -1px 0 6px 106px;
  }
  .tight {
    margin: -4px 0 8px;
  }
  .acts {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
  }
  .text,
  select {
    width: 100%;
    height: 28px;
    padding: 0 9px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    font: 400 12.5px/1 var(--mono);
    outline: none;
  }
  .text:focus,
  select:focus-visible {
    border-color: var(--path-mid);
    outline: none;
  }
  .text::placeholder {
    color: var(--ink-4);
  }
  .seg {
    display: flex;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .seg button {
    flex: 1;
    height: 23px;
    padding: 0 4px;
    border-radius: 5px;
    font: 500 12px/1 var(--sans);
    color: var(--ink-3);
    text-align: center;
    white-space: nowrap;
  }
  .mono button {
    font-family: var(--mono);
    font-size: 11.5px;
  }
  .seg button:hover {
    color: var(--ink);
  }
  .seg [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  input[type="checkbox"] {
    appearance: none;
    width: 30px;
    height: 18px;
    border-radius: 9px;
    background: var(--line-3);
    position: relative;
    transition: background var(--fast);
  }
  input[type="checkbox"]::after {
    content: "";
    position: absolute;
    left: 2px;
    top: 2px;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: #fff;
    transition: translate var(--fast) var(--ease);
  }
  input[type="checkbox"]:checked {
    background: var(--path);
  }
  input[type="checkbox"]:checked::after {
    translate: 12px 0;
  }
</style>
