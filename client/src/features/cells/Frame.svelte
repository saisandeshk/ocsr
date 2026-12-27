<script lang="ts">
  // A result that brings scripts runs in a frame without rights (server/modules/cells/frame.ts). It says how high it is.
  import type { Shown } from "../../../../shared/cells";
  import { look } from "../../core/prefs.svelte";
  import { textOf, type Host } from "./results";
  let { o, host }: { o: Shown; host: Host } = $props();
  let frame = $state<HTMLIFrameElement>();
  let high = $state(0);
  // A figure of plotly is drawn in the colors of the page. Everything else was made for white paper.
  const drawn = $derived(!!o.data["application/vnd.plotly.v1+json"]);
  const colors = $derived.by(() => {
    look.dark;
    const s = getComputedStyle(document.documentElement);
    const v = (n: string) => s.getPropertyValue(n).trim();
    return encodeURIComponent(JSON.stringify({ ink: v("--ink-3"), line: v("--line"), more: v("--line-3") }));
  });
  // The first colors are in the address; later ones only change its end, and nothing is loaded again.
  const src = $derived(`/api/cells/frame/${o.live!.ref}#${drawn ? colors : ""}`);
  function hear(e: MessageEvent) {
    if (e.source !== frame?.contentWindow || typeof e.data?.cells !== "object") return;
    const m = e.data.cells;
    if (typeof m.high === "number") high = Math.min(4000, Math.max(0, m.high));
    else if (Array.isArray(m.wheel)) host.scroll?.(Number(m.wheel[0]) || 0, Number(m.wheel[1]) || 0);
    else if (m.needs === "script")
      void (o.script ? textOf(o.script) : Promise.resolve(null))
        .catch(() => null)
        .then((script) => frame?.contentWindow?.postMessage({ script }, "*"));
  }
</script>

<svelte:window onmessage={hear} />
<iframe
  bind:this={frame}
  {src}
  title={typeof o.data["text/plain"] === "string" ? o.data["text/plain"].slice(0, 80) : "A result"}
  sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox allow-downloads"
  allow="focus-without-user-activation 'none'"
  class={{ sheet: !drawn && look.dark }}
  style:height={(high || (drawn ? 440 : 60)) + "px"}
></iframe>

<style>
  iframe {
    display: block;
    width: 100%;
    border: 0;
    color-scheme: light;
  }
  .sheet {
    border-radius: var(--r-1);
    background: var(--paper);
  }
</style>
