<script lang="ts">
  // Say what it will print before you look. Thinking it is enough; writing it down is checked against the truth.
  import { Check } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  let { truth, onshow }: { truth: string; onshow: () => void } = $props();
  let text = $state("");
  let shown = $state(false);
  const tidy = (s: string) =>
    s
      .split("\n")
      .map((l) => l.trim().replace(/\s+/g, " "))
      .join("\n")
      .trim();
  const right = $derived(tidy(text) === tidy(truth));
  function show() {
    shown = true;
    onshow();
  }
  const grow = (t: HTMLTextAreaElement) => {
    t.style.height = "0";
    t.style.height = Math.min(260, t.scrollHeight) + "px";
  };
</script>

{#if !shown}
  <div class="ask" data-ours>
    <textarea
      rows="1"
      bind:value={text}
      placeholder="What will it print? Write it, or only think it"
      aria-label="What will it print?"
      spellcheck="false"
      {@attach (t: HTMLTextAreaElement) => {
        void text;
        grow(t);
      }}
      onkeydown={(e) => {
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
          e.preventDefault();
          e.stopPropagation();
          show();
        }
      }}></textarea><Button size="s" onclick={show}>Show</Button>
  </div>
{:else if text.trim()}
  <div class="said" data-ours>
    <p>
      {#if right}<span class="ok"><Check size={12} strokeWidth={2.25} />You said exactly this</span>{:else}You said{/if}
    </p>
    {#if !right}<pre>{text}</pre>{/if}
  </div>
{/if}

<style>
  .ask {
    display: flex;
    align-items: flex-end;
    gap: 8px;
    padding: 4px 6px 6px 15px;
  }
  textarea {
    flex: 1;
    min-width: 0;
    min-height: 26px;
    padding: 3px 0;
    border: 0;
    background: none;
    outline: none;
    resize: none;
    color: var(--ink);
    font: 400 12.5px/1.6 var(--mono);
    scrollbar-width: none;
  }
  textarea::placeholder {
    color: var(--ink-4);
    font-family: var(--sans);
    font-size: 13px;
  }
  .said {
    padding: 0 16px 11px;
  }
  p {
    margin: 0;
    color: var(--ink-4);
    font: 500 11px/1.8 var(--mono);
  }
  .ok {
    display: flex;
    align-items: center;
    gap: 5px;
    color: var(--ok);
  }
  pre {
    margin: 0;
    color: var(--ink-3);
    font: 400 0.8em/1.6 var(--mono);
    white-space: pre-wrap;
  }
</style>
