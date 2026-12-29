<script lang="ts">
  // One quiet line under everything: where the cursor is, how the file is written, and what other features have to say.
  // Anything ordinary (UTF-8, Unix line ends, everything saved) is not mentioned.
  import { GitBranch } from "@lucide/svelte";
  import { langName } from "../../../shared/syntax";
  import { run } from "../core/commands.svelte";
  import { prefs } from "../core/prefs.svelte";
  import { slots } from "../core/registry";
  import { fail } from "../core/toast.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { tip } from "../ui/tip";
  import { git } from "./git.svelte";
  import { ide } from "./ide.svelte";
  const doc = $derived(ide.tab?.shows ? null : (ide.tab?.doc ?? null));
  const c = $derived(ide.cursor);
  const here = $derived(git.repos.find((r) => !r.root || ide.active?.startsWith(r.root + "/")) ?? git.repos[0]);
  const changed = $derived(Object.keys(git.changes).length);
  const told = $derived(
    [
      changed ? `${changed} changed ${changed === 1 ? "file" : "files"}` : "Nothing changed since the last commit",
      here?.ahead && `${here.ahead} to push`,
      here?.behind && `${here.behind} to pull`,
    ]
      .filter(Boolean)
      .join(", "),
  );
  let indent = $state({ size: 4, spaces: true });
  $effect(() => {
    const m = doc?.model;
    if (!m) return;
    const f = () => {
      const o = m.getOptions();
      indent = { size: o.indentSize, spaces: o.insertSpaces };
    };
    f();
    const d = m.onDidChangeOptions(f);
    return () => d.dispose();
  });
  const set = (spaces: boolean, size: number) =>
    doc?.model.updateOptions({ insertSpaces: spaces, tabSize: size, indentSize: size });
  const act = (id: string) => void ide.editor?.getAction(id)?.run();
  const indents = (): Item[] => [
    { heading: "Indent with" },
    ...[2, 4, 8].map((n) => ({
      label: `${n} spaces`,
      checked: indent.spaces && indent.size === n,
      run: () => set(true, n),
    })),
    { label: "Tabs", checked: !indent.spaces, run: () => set(false, indent.size) },
    "line",
    { label: "Change the file to spaces", run: () => act("editor.action.indentationToSpaces") },
    { label: "Change the file to tabs", run: () => act("editor.action.indentationToTabs") },
  ];
  let known = $state.raw<string[]>([]);
  const langs = (): Item[] => {
    const own = ide.langOf(ide.active || "");
    return known.map((l) => ({
      label: title(l),
      checked: l === doc?.lang,
      note: l === own ? "by its name" : "",
      run: () => ide.setLang(l),
    }));
  };
  const title = (l: string) =>
    langName[l] ??
    ({
      yaml: "YAML",
      toml: "TOML",
      html: "HTML",
      css: "CSS",
      docker: "Dockerfile",
      xml: "XML",
      diff: "Diff",
      jsx: "JavaScript, JSX",
      tsx: "TypeScript, TSX",
      svelte: "Svelte",
    }[l] ||
      l);
  const pick = async (toggle: (e?: Event) => void, e: Event) => {
    const at = e.currentTarget;
    if (!known.length)
      known = [...(await import("./monaco")).languages, "text"].sort((a, b) => title(a).localeCompare(title(b)));
    toggle({ currentTarget: at } as any);
  };
  const names: Record<string, string> = {
    latin1: "Latin-1",
    "utf-8-bom": "UTF-8 with mark",
    "utf-16le": "UTF-16",
    "utf-16be": "UTF-16 BE",
  };
  const save = () => ide.docs.push(doc!, true).catch(fail);
</script>

<footer aria-label="Status">
  {#if prefs.vim && ide.tab && ide.group.vim}{#key ide.group.vim}<span
        class="vim"
        {@attach (n) => {
          n.append(ide.group.vim!);
        }}
      ></span>{/key}{/if}
  {#if here}<button class="branch" onclick={() => run("git.branch")} {@attach tip(told)}>
      <GitBranch size={12} strokeWidth={1.75} /><span class="cut">{here.branch || "No branch"}</span>
      {#if here.ahead}<span class="num">↑{here.ahead}</span>{/if}{#if here.behind}<span class="num">
          ↓{here.behind}
        </span>{/if}
    </button>{/if}
  {#if ide.docs.late}<span
      class="late"
      {@attach tip("Your machine is not answering. What you type is kept on this laptop until it does.")}
    >
      Kept on this laptop
    </span>{/if}
  <i></i>
  {#each slots.filter((s) => s.place === "status" && (s.when?.() ?? true)) as s (s.id)}<Lazy load={s.load} />{/each}
  {#if doc}
    <button onclick={() => run("go.line")} {@attach tip(["Go to a line", "Mod+G"])}>
      {#if c.cursors > 1}{c.cursors} cursors{:else if c.selected}{c.lines > 1
          ? `${c.lines} lines, `
          : ""}{c.selected.toLocaleString("en")} selected{:else}{c.line}:{c.column}{/if}
    </button>
    <button
      class="wide"
      aria-pressed={prefs.wrap}
      onclick={() => run("ide.wrap")}
      {@attach tip([prefs.wrap ? "Long lines go on below" : "Long lines run out of the window", "Alt+Z"])}
    >
      Wrap {prefs.wrap ? "on" : "off"}
    </button>
    <span class="wide">
      <Menu items={indents} align="end" width={220}>
        {#snippet button({ toggle })}<button onclick={toggle} {@attach tip("Indentation")}>
            {indent.spaces ? `${indent.size} spaces` : "Tabs"}
          </button>{/snippet}
      </Menu>
    </span>
    {#if doc.eol === "CRLF"}<Menu
        align="end"
        width={250}
        items={[
          {
            label: "Change to Unix line ends (LF)",
            run: () => {
              ide.docs.lineEnds(doc!, "LF");
              void save();
            },
          },
        ]}
      >
        {#snippet button({ toggle })}<button onclick={toggle} {@attach tip("Lines end the Windows way")}>
            CRLF
          </button>{/snippet}
      </Menu>{/if}
    {#if doc.encoding !== "utf-8" && doc.encoding !== "notebook"}<Menu
        align="end"
        width={220}
        items={[
          {
            label: "Save as UTF-8",
            run: () => {
              doc!.encoding = "utf-8";
              void save();
            },
          },
        ]}
      >
        {#snippet button({ toggle })}<button onclick={toggle} {@attach tip("How the letters are stored")}>
            {names[doc.encoding] ?? doc.encoding}
          </button>{/snippet}
      </Menu>{/if}
    <Menu items={langs} align="end" width={230}>
      {#snippet button({ toggle })}<button onclick={(e) => pick(toggle, e)} {@attach tip("Language")}>
          {title(doc.lang)}
        </button>{/snippet}
    </Menu>
  {/if}
</footer>

<style>
  footer {
    display: flex;
    align-items: center;
    gap: 2px;
    flex: none;
    height: var(--h-status);
    padding: 0 6px 0 10px;
    border-top: 1px solid var(--line);
    background: var(--bg);
    font: 400 11.5px/1 var(--sans);
    color: var(--ink-4);
    white-space: nowrap;
    overflow: hidden;
    container-type: inline-size;
  }
  i {
    flex: 1;
  }
  footer :global(button) {
    height: 20px;
    padding: 0 7px;
    border-radius: 4px;
    color: var(--ink-4);
    font: 400 11.5px/1 var(--sans);
    font-feature-settings: "tnum";
  }
  footer :global(button:hover) {
    background: var(--hover);
    color: var(--ink);
  }
  footer .branch {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
    max-width: 200px;
    margin: 0 4px 0 -5px;
  }
  .cut {
    line-height: 1.4;
  }
  .late {
    color: var(--warn);
  }
  .vim {
    flex: 0 1 auto;
    min-width: 0;
    overflow: hidden;
    margin-right: 10px;
  }
  .vim :global {
    .vimline {
      display: inline-flex !important;
      align-items: center;
      gap: 8px;
      font: 400 11.5px/20px var(--mono);
      color: var(--ink-3);
    }
    .mode {
      color: var(--ink-2);
      font-weight: 600;
      font-size: 11px;
    }
    input {
      width: 190px;
      border: 0;
      background: none;
      outline: none;
      color: var(--ink);
      font: 400 12px/20px var(--mono);
    }
    .vim-notification {
      color: var(--bad);
    }
  }
  @container (max-width: 440px) {
    .wide,
    .branch {
      display: none;
    }
  }
</style>
