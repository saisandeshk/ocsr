<script lang="ts">
  // A Markdown file as a page. It shows what is in the editor, also before that is saved, so it can stand beside its text.
  import { Check, Copy, PencilLine, SquareTerminal } from "@lucide/svelte";
  import { slug } from "../../../../shared/notebooks";
  import { langSign } from "../../../../shared/syntax";
  import { api, enc } from "../../core/api";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import Prose from "../cells/Prose.svelte";
  import { terminals } from "../terminal/terminals.svelte";
  let { path, at }: { path: string; at: number } = $props();
  let text = $state<string>();
  let box = $state<HTMLElement>();
  const folder = $derived(path.split("/").slice(0, -1).join("/"));

  /* ── Its text ────────────────────────────────────────────────────────────── */

  async function read() {
    const open = ide.docs.all.get(path);
    try {
      text = open ? open.text() : ((await api.get<{ text?: string }>(ide.docs.url(path))).text ?? "");
      // There is nothing to read yet: somebody is about to write it.
      if (!text.trim()) await ide.open(path, { as: "text" });
    } catch (e) {
      fail(e);
    }
  }
  $effect(() => {
    at;
    void read();
  });
  $effect(() => {
    let soon = 0;
    const off = ide.docs.onChange((p) => {
      if (p !== path) return;
      clearTimeout(soon);
      soon = window.setTimeout(() => (text = ide.docs.all.get(path)?.text() ?? text), 120);
    });
    return () => {
      clearTimeout(soon);
      off();
    };
  });
  // What a site makes of such a file (its title, its layout) stands above the text, between two lines.
  const page = $derived(text?.replace(/^---\r?\n[^]*?\n---\r?\n/, ""));

  /* ── What it leads to ────────────────────────────────────────────────────── */

  /** A path in the workspace, from a link as the file has it. Null when it leads out of it. */
  function resolve(href: string): string | null {
    let to = href.split(/[?#]/)[0];
    try {
      to = decodeURIComponent(to);
    } catch {}
    const out: string[] =
      to[0] === "/" ? [path.split("/")[0]].filter((x) => x !== path) : folder.split("/").filter(Boolean);
    for (const p of to.split("/")) {
      if (p === "..") {
        if (!out.length) return null;
        out.pop();
      } else if (p && p !== ".") out.push(p);
    }
    return out.join("/");
  }
  const picture = (src: string) => {
    if (/^(data|blob):/.test(src)) return src;
    // On GitHub, the page about a picture is not the picture.
    if (/^https?:/.test(src)) return src.replace(/^(https:\/\/github\.com\/[^/]+\/[^/]+)\/blob\//, "$1/raw/");
    const p = resolve(src);
    return p ? `/api/workspaces/${desk.ws!.id}/file/${enc(p)}?raw=1` : src;
  };
  function follow(href: string) {
    const [file, mark] = href.split("#");
    if (file) {
      const p = resolve(file);
      const e = p === null ? undefined : ide.known.get(p);
      if (!e) return void toast(`${file} is not in this workspace.`);
      if (e.dir) return void run("files.reveal", e.path);
      const line = Number(/^L(\d+)/.exec(mark ?? "")?.[1]);
      return void ide.open(e.path, { preview: true, ...(line ? { line } : {}) });
    }
    let name = mark ?? "";
    try {
      name = decodeURIComponent(name);
    } catch {}
    const to = [...(box?.querySelectorAll<HTMLElement>("[data-slug], [id], [name]") ?? [])].find(
      (x) => [x.dataset.slug, x.id, x.getAttribute("name")].includes(name) || x.dataset.slug === slug(name),
    );
    to?.scrollIntoView({ block: "start", behavior: "smooth" });
  }

  /* ── Code in it ──────────────────────────────────────────────────────────── */

  let near = $state.raw<{ el: HTMLElement; top: number; right: number } | null>(null);
  let copied = $state(false);
  const code = () => near!.el.innerText.replace(/\n$/, "");
  const shell = $derived(
    !!near && (langSign[near.el.dataset.lang ?? ""] === "SH" || /^\s*\$ /.test(near.el.innerText)),
  );
  function over(e: PointerEvent) {
    const el = (e.target as HTMLElement).closest?.<HTMLElement>("pre");
    if (!el || el === near?.el) return;
    copied = false;
    near = { el, top: el.offsetTop, right: el.offsetLeft + el.offsetWidth };
  }
  async function copy() {
    await navigator.clipboard.writeText(code());
    copied = true;
    setTimeout(() => (copied = false), 1200);
  }
  /** The commands without what stands before them in a terminal, in the folder this file is in. The owner starts them. */
  async function type() {
    const lines = code().split("\n");
    const told = lines.some((l) => /^\s*\$ /.test(l));
    const own = (told ? lines.filter((l) => /^\s*\$ /.test(l)) : lines).map((l) => l.replace(/^\s*\$ /, ""));
    const cd = folder ? `cd '${folder.replaceAll("'", "'\\''")}'` : "";
    await terminals.load();
    await terminals.open({ type: [cd, ...own].filter(Boolean).join(own.length > 1 ? "\n" : " && ") });
    ide.show("terminal");
  }
</script>

<div class="tool">
  <span class="cut faint">{folder.replaceAll("/", " / ")}</span><i></i><Button
    look="quiet"
    size="s"
    icon={PencilLine}
    keys="Mod+Shift+V"
    onclick={() => void ide.open(path, { as: "text" })}
  >
    Edit
  </Button>
</div>
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div class="room" role="document" aria-label={path} tabindex="0" bind:this={box} onpointerover={over}>
  {#if page !== undefined}<div class="leaf"><Prose text={page} {picture} {follow} /></div>{/if}
  {#if near?.el.isConnected}<div class="near" style:top="{near.top + 5}px" style:left="{near.right - 5}px">
      <Button
        look="quiet"
        size="s"
        icon={copied ? Check : Copy}
        label="Copy"
        onclick={() => copy().catch(fail)}
      />{#if shell}<Button
          look="quiet"
          size="s"
          icon={SquareTerminal}
          label="Into a terminal"
          onclick={() => type().catch(fail)}
        />{/if}
    </div>{/if}
</div>

<style>
  .tool {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    height: var(--h-tool);
    padding: 0 6px 0 14px;
    border-bottom: 1px solid var(--line);
    font: 12.5px/1 var(--sans);
  }
  .tool i {
    flex: 1;
  }
  .room {
    position: relative;
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline: none;
    background: var(--surface);
  }
  .leaf {
    box-sizing: border-box;
    max-width: 800px;
    margin: 0 auto;
    padding: 26px 32px 90px;
  }
  .near {
    position: absolute;
    display: flex;
    translate: -100% 0;
    border-radius: var(--r-2);
    background: var(--bg);
  }
  .leaf :global(:is([data-slug], [id])) {
    scroll-margin-top: 14px;
  }
  .leaf :global(.prose > h1) {
    padding-bottom: 0.3em;
  }
  .leaf :global(.prose > :is(h2, h3) + *) {
    margin-top: 0.5em;
  }
  .leaf :global(.prose > * + h2) {
    margin-top: 1.7em;
  }
  .leaf :global(.prose > * + h3) {
    margin-top: 1.4em;
  }
</style>
