<script lang="ts">
  import { command } from "../core/commands.svelte";
  import { prefs, setPref, type Prefs } from "../core/prefs.svelte";
  import { slots } from "../core/registry";
  import Choice from "../ui/Choice.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Step from "../ui/Step.svelte";

  let open = $state(false);
  let page = $state("look");
  const pages = $derived([
    ["look", "Look"],
    ["editor", "Editor"],
    ["keys", "Keys"],
    ...slots.filter((s) => s.place === "settings").map((s) => [s.id, s.title || s.id]),
  ]);
  const themes: { value: Prefs["theme"]; label: string }[] = [
    { value: "dark", label: "Dark" },
    { value: "light", label: "Light" },
    { value: "system", label: "Match laptop" },
  ];
  const flags: [keyof Prefs, string, string][] = [
    ["vim", "Vim keys", "Modal editing, with a line for commands"],
    ["inlay", "Hints in the code", "Parameter names and inferred types"],
    ["shapes", "Shapes of arrays", "After a run, what each line of a Python program made"],
    ["minimap", "Minimap", "A small view of the whole file"],
    ["wrap", "Wrap long lines", ""],
    ["ligatures", "Ligatures", "Draw != and -> as one sign"],
    ["formatOnSave", "Format when saving", "With the language's own formatter"],
    ["tidy", "Tidy when saving", "Removes spaces at line ends, never while you type"],
    ["sticky", "Keep headings in view", "The function you are in stays at the top"],
    ["relative", "Count lines from the cursor", "For jumping by number"],
  ];
  command(
    {
      id: "settings.open",
      title: "Settings",
      group: "Help",
      keys: "Mod+,",
      run: (p) => {
        page = typeof p === "string" ? p : page;
        open = true;
      },
    },
    {
      id: "look.theme",
      title: "Switch between dark and light",
      group: "View",
      also: "theme",
      run: () => setPref("theme", document.documentElement.dataset.theme === "dark" ? "light" : "dark"),
    },
  );
</script>

{#snippet number(key: "fontSize" | "readSize" | "tabSize", label: string, min: number, max: number, by: number)}<div
    class="row"
  >
    <span>{label}</span><Step {label} value={prefs[key]} {min} {max} {by} onset={(n) => setPref(key, n)} />
  </div>{/snippet}
<Dialog bind:open title="Settings" width={680}>
  <div class="cols">
    <nav aria-label="Settings">
      {#each pages as [id, label]}<!-- svelte-ignore a11y_autofocus --><button
          autofocus={page === id}
          aria-current={page === id ? "page" : undefined}
          onclick={() => (page = id)}
        >
          {label}
        </button>{/each}
    </nav>
    <div class="page">
      {#if page === "look"}<div class="row">
          <span>Theme</span>
          <Choice label="Theme" value={prefs.theme} options={themes} onpick={(v) => setPref("theme", v)} />
        </div>
        {@render number("readSize", "Reading size", 13, 21, 0.5)}
        <label class="row">
          <span>Dark pages<small>For PDFs and websites that only come in white</small></span><input
            type="checkbox"
            class="switch"
            checked={prefs.darkPages}
            onchange={(e) => setPref("darkPages", e.currentTarget.checked)}
          />
        </label><label class="row">
          <span>Pause videos while I type</span><input
            type="checkbox"
            class="switch"
            checked={prefs.pauseVideo}
            onchange={(e) => setPref("pauseVideo", e.currentTarget.checked)}
          />
        </label>
      {:else if page === "editor"}{@render number("fontSize", "Code size", 10, 22, 0.5)}{@render number(
          "tabSize",
          "Indent",
          2,
          8,
          2,
        )}{#each flags as [k, l, n]}<label class="row">
            <span>
              {l}{#if n}<small>{n}</small>{/if}
            </span><input
              class="switch"
              type="checkbox"
              checked={prefs[k]}
              onchange={(e) => setPref(k, e.currentTarget.checked)}
            />
          </label>{/each}
      {:else if page === "keys"}<Lazy load={() => import("../ide/Keys.svelte")} />
      {:else}{#each slots.filter((s) => s.place === "settings" && s.id === page) as s (s.id)}<Lazy
            load={s.load}
          />{/each}{/if}
    </div>
  </div>
</Dialog>

<style>
  .cols {
    display: grid;
    grid-template-columns: 132px minmax(0, 1fr);
    gap: 22px;
    height: min(430px, 60vh);
  }
  nav {
    display: grid;
    align-content: start;
    gap: 1px;
    margin-left: -10px;
  }
  nav button {
    height: 30px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-3);
  }
  nav button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  nav [aria-current] {
    background: var(--press);
    color: var(--ink);
  }
  .page {
    overflow: auto;
    scrollbar-gutter: stable; /* what stands at the right stays there from one page to the next */
  }
  .page :global(.row) {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    min-height: 46px;
    padding: 6px 0;
    border-bottom: 1px solid var(--line);
    color: var(--ink);
  }
  .page :global(.row small) {
    display: block;
    color: var(--ink-4);
    font-size: 12px;
  }
  .page :global(kbd) {
    font: 500 11.5px/1 var(--mono);
    color: var(--ink-3);
    white-space: nowrap;
  }
  @media (width < 600px) {
    .cols {
      grid-template: auto minmax(0, 1fr) / minmax(0, 1fr);
      gap: 8px;
      height: min(560px, 74vh);
    }
    nav {
      grid-auto-flow: column;
      justify-content: start;
      overflow-x: auto;
    }
    nav button {
      white-space: nowrap;
    }
  }
</style>
