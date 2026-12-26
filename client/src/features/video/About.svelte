<script lang="ts">
  // What the maker of a video wrote under it: first what one can use of it, the notebook, the code, the paper; then all of it.
  import { CodeXml, FileText, Globe, NotebookText, Play } from "@lucide/svelte";
  import { linksIn, type Linked } from "../../../../shared/web";
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { tip } from "../../ui/tip";
  let { about, onseek }: { about: string; onseek: (at: number) => void } = $props();
  const icons: Record<Linked["kind"], typeof Globe> = {
    notebook: NotebookText,
    code: CodeXml,
    paper: FileText,
    video: Play,
    page: Globe,
  };
  const links = $derived(linksIn(about));
  let all = $state(false);
  const shown = $derived(all ? links : links.slice(0, 8));
  const at = (u: string) => {
    const x = new URL(u);
    return x.hostname.replace(/^www\./, "") + (x.pathname.length > 1 ? x.pathname.replace(/\/$/, "") : "");
  };
  /** The text in pieces: words, addresses and moments. */
  const pieces = $derived(
    about
      .split(/(https?:\/\/[^\s<>"')\]]+|(?<![\d:])(?:\d{1,2}:)?\d{1,2}:\d{2}(?![\d:]))/g)
      .map((t) => ({ t, url: /^https?:/.test(t), time: /^[\d:]+$/.test(t) && t.includes(":") })),
  );
  const seconds = (t: string) => t.split(":").reduce((s, n) => s * 60 + Number(n), 0);
  const open = (url: string) => void openLink(url.replace(/[.,;:!?]+$/, "")).catch(fail);
</script>

<div class="about">
  {#if links.length}<ul>
      {#each shown as l (l.url)}{const Icon = $derived(icons[l.kind])}
        <li>
          <button onclick={() => open(l.url)} {@attach tip(l.url)}>
            <Icon size={15} strokeWidth={1.75} /><span class="cut">{l.title}</span><small class="cut">
              {at(l.url)}
            </small>
          </button>
        </li>{/each}
      {#if links.length > shown.length}<li>
          <button class="more" onclick={() => (all = true)}>{links.length - shown.length} more</button>
        </li>{/if}
    </ul>{/if}
  <p>
    {#each pieces as p}{#if p.url}<button class="link" onclick={() => open(p.t)}>{p.t}</button>{:else if p.time}<button
          class="link num"
          onclick={() => onseek(seconds(p.t))}
        >
          {p.t}
        </button>{:else}{p.t}{/if}{/each}
  </p>
</div>

<style>
  .about {
    height: 100%;
    overflow: auto;
    padding: 8px 16px 40px;
    overscroll-behavior: contain;
  }
  ul {
    margin: 0 -10px 14px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--line);
  }
  li button {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    height: 34px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    text-align: left;
  }
  li button:hover {
    background: var(--hover);
  }
  li button :global(svg) {
    flex: none;
  }
  li span {
    flex: 0 1 auto;
    color: var(--ink);
    font: var(--t-ui);
    font-size: 13.5px;
  }
  li small {
    flex: 0 4 auto;
    margin-left: auto;
    color: var(--ink-4);
    font: var(--t-ui);
    font-size: 12px;
  }
  li .more {
    padding-left: 35px;
    font: var(--t-ui);
  }
  p {
    max-width: 72ch;
    color: var(--ink-3);
    font: 400 13.5px/1.6 var(--sans);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .link {
    display: inline;
    color: var(--ink-2);
    font: inherit;
    text-align: left;
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
    overflow-wrap: anywhere;
  }
  .link:hover {
    color: var(--ink);
    text-decoration-color: var(--path);
  }
</style>
