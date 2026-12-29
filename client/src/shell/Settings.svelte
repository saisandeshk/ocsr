<script lang="ts">
  import { SlidersHorizontal } from "@lucide/svelte";
  import { tick } from "svelte";
  import { command } from "../core/commands.svelte";
  import { prefs, setPref, type Prefs } from "../core/prefs.svelte";
  import { registerFinder, slots } from "../core/registry";
  import { arrows } from "../ui/arrows";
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
  /** Its name, what it means, and the other words it is looked for with. */
  const flags: [keyof Prefs, string, string, string][] = [
    ["vim", "Vim keys", "Modal editing, with a line for commands", "mode modal vi"],
    [
      "inlay",
      "Types in the code, always",
      "And the names of parameters. Else you see them while you hold Ctrl+Alt",
      "inlay hints inferred",
    ],
    ["shapes", "Shapes of arrays", "After a run, what each line of a Python program made", ""],
    ["minimap", "Minimap", "A small view of the whole file", "mini map"],
    ["wrap", "Wrap long lines", "They go on below, and nothing runs out of the window", "word wrap fold"],
    ["ligatures", "Ligatures", "Draw != and -> as one sign", "font"],
    ["formatOnSave", "Format when saving", "With the language's own formatter", "format on save"],
    ["tidy", "Tidy when saving", "Removes spaces at line ends, never while you type", "trailing whitespace on save"],
    ["sticky", "Keep headings in view", "The function you are in stays at the top", "sticky scroll"],
    ["relative", "Count lines from the cursor", "For jumping by number", "relative line numbers"],
  ];
  const letters: { value: Prefs["letters"]; label: string }[] = [
    { value: "sans", label: "Plain" },
    { value: "serif", label: "With serifs" },
  ];
  const ease: [keyof Prefs, string, string, string][] = [
    ["airy", "More room in the text", "Between lines, words and letters", "line spacing height dyslexia"],
    ["contrast", "More contrast", "Brighter text and clearer lines. Your laptop's own setting counts as well", "high"],
    ["calm", "Less motion", "Nothing glides or fades. Your laptop's own setting counts as well", "animation reduced"],
  ];
  // Whoever types "vim" or "font size" into the palette is after a setting, and is brought to it.
  registerFinder({
    id: "settings",
    heading: "Settings",
    order: 62,
    find: (q) => {
      const t = q.toLowerCase().split(/\s+/).join(" ");
      if (t.length < 3) return [];
      const all: [page: string, title: string, about: string, also: string][] = [
        ["look", "Reading size", "", "font size text"],
        ["look", "Letters of a page", "", "font serif typeface family"],
        ...ease.map(([, l, n, a]): [string, string, string, string] => ["look", l, n, a]),
        ["look", "Dark pages", "For PDFs and websites that only come in white", ""],
        ["look", "Pause videos while I type", "", ""],
        ["editor", "Code size", "", "font size text"],
        ["editor", "Indent", "", "tab size tabs spaces"],
        ...flags.map(([, l, n, a]): [string, string, string, string] => ["editor", l, n, a]),
        ["keys", "Keys", "", "shortcuts keybindings hotkeys keyboard"],
        ...slots
          .filter((s) => s.place === "settings")
          .map((s): [string, string, string, string] => [s.id, s.title || s.id, "", s.also ?? ""]),
      ];
      const name = new Map(pages.map(([id, label]) => [id, label]));
      return all
        .filter(([, title, , also]) => {
          const words = ` ${title} ${also} `.toLowerCase();
          return title.toLowerCase().startsWith(t) || t.split(" ").every((w) => words.includes(` ${w} `));
        })
        .map(([id, title, about]) => ({
          title,
          text: about || undefined,
          note: name.get(id) === title ? undefined : name.get(id),
          also: [t],
          icon: SlidersHorizontal,
          run: () => show(id, title),
        }));
    },
  });
  let el = $state<HTMLElement>();
  async function show(id: string, title: string) {
    page = id;
    open = true;
    await tick();
    const row = [...(el?.querySelectorAll(".row") ?? [])].find((r) => r.textContent!.trim().startsWith(title));
    row?.querySelector<HTMLElement>("[aria-pressed=true], input, button:last-of-type")?.focus();
  }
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
      also: "theme light dark color",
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
    <nav aria-label="Settings" {@attach arrows(true)}>
      {#each pages as [id, label]}<!-- svelte-ignore a11y_autofocus --><button
          autofocus={page === id}
          aria-current={page === id ? "page" : undefined}
          onclick={() => (page = id)}
        >
          {label}
        </button>{/each}
    </nav>
    <div class="page" bind:this={el}>
      {#if page === "look"}<div class="row">
          <span>Theme</span>
          <Choice label="Theme" value={prefs.theme} options={themes} onpick={(v) => setPref("theme", v)} />
        </div>
        {@render number("readSize", "Reading size", 13, 21, 0.5)}
        <div class="row">
          <span>Letters of a page</span>
          <Choice
            label="Letters of a page"
            value={prefs.letters}
            options={letters}
            onpick={(v) => setPref("letters", v)}
          />
        </div>
        {#each ease as [k, l, n]}<label class="row">
            <span>{l}<small>{n}</small></span><input
              type="checkbox"
              class="switch"
              checked={prefs[k]}
              onchange={(e) => setPref(k, e.currentTarget.checked)}
            />
          </label>{/each}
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
    padding-right: 4px; /* for the ring around a switch */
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
