<script lang="ts">
  // One thing a cell showed: the richest of the forms it came in.
  import type { Ref, Shown } from "../../../../shared/cells";
  import { look } from "../../core/prefs.svelte";
  import Frame from "./Frame.svelte";
  import Html from "./Html.svelte";
  import Printed from "./Printed.svelte";
  import Prose from "./Prose.svelte";
  import { kindOf, textNow, textOf, urlOf, type Host } from "./results";
  let { o, host }: { o: Shown; host: Host } = $props();
  const kind = $derived(o.live ? "live" : kindOf(o.data));
  const data = $derived(kind && kind !== "live" ? o.data[kind] : undefined);
  const alt = $derived(typeof o.data["text/plain"] === "string" ? o.data["text/plain"] : "");
  let came = $state.raw<string>();
  let missing = $state("");
  const words = $derived(data === undefined ? undefined : (textNow(data) ?? came));
  $effect(() => {
    const d = data;
    came = undefined;
    missing = "";
    if (d === undefined || typeof d === "string" || !/^text|json|svg/.test(kind!)) return;
    textOf(d).then(
      (t) => d === data && (came = t),
      (e) => (missing = e.message),
    );
  });
  const json = (t: string) => {
    try {
      return JSON.stringify(JSON.parse(t), null, 2);
    } catch {
      return t;
    }
  };
  // sympy and others send their formula with its signs, some without.
  const formula = (t: string) => (/^\s*(\$|\\begin|\\\[)/.test(t) ? t : `$$${t}$$`);
  /** A picture made for white paper stands on some; one that has a twin for dark pages is shown as that. */
  const twin = $derived(look.dark ? o.dark : undefined);
  const src = $derived(
    kind === "image/svg+xml"
      ? words && `data:image/svg+xml,${encodeURIComponent(words)}`
      : data && urlOf(twin ?? (data as Ref)),
  );
</script>

{#if missing}<p>{missing}</p>
{:else if kind === "live"}<Frame {o} {host} />
{:else if kind?.startsWith("image/")}{#if src}<img
      {src}
      {alt}
      width={o.size?.[0]}
      height={o.size?.[1]}
      class={{ sheet: look.dark && !twin, ink: !look.dark && !!o.dark }}
      onerror={() => (missing = "This picture is no longer kept. Run the cell again.")}
    />{/if}
{:else if kind?.startsWith("video/")}<!-- svelte-ignore a11y_media_has_caption --><video
    controls
    src={urlOf(data as Ref)}
  ></video>
{:else if kind?.startsWith("audio/")}<audio controls src={urlOf(data as Ref)}></audio>
{:else if words === undefined}<span class="room"></span>
{:else if kind === "text/html"}<Html text={words} counted={!!o.table && !!host.table} />
{:else if kind === "text/markdown"}<Prose text={words} />
{:else if kind === "text/latex"}<Prose text={formula(words)} />
{:else if words}<Printed
    o={{ t: "text", lines: (kind === "application/json" ? json(words) : words).replace(/\n+$/, "").split("\n") }}
  />{/if}

<style>
  img {
    display: block;
    max-width: 100%;
    height: auto;
    border-radius: var(--r-1);
  }
  .sheet {
    background: var(--paper);
  }
  .ink {
    mix-blend-mode: multiply;
  }
  video {
    display: block;
    max-width: 100%;
    max-height: 480px;
  }
  audio {
    display: block;
    height: 36px;
  }
  .room {
    display: block;
    height: 40px;
  }
  p {
    color: var(--ink-4);
  }
</style>
