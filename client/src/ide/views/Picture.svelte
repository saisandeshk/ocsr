<script lang="ts">
  // A picture file. It is drawn again whenever the file changes, so a plot appears as soon as a program has written it.
  import { desk } from "../../core/desk.svelte";
  import { enc } from "../../core/api";
  import Button from "../../ui/Button.svelte";
  import { ide } from "../ide.svelte";
  import { size } from "../views";
  let { path, at }: { path: string; at: number } = $props();
  let src = $state("");
  let bytes = $state(0);
  let wide = $state(0);
  let high = $state(0);
  let error = $state("");
  let zoom = $state(0);
  let box = $state<HTMLElement>();
  const types: Record<string, string> = { svg: "image/svg+xml", jpg: "image/jpeg", ico: "image/x-icon" };
  const kind = $derived(path.split(".").pop()!.toLowerCase());
  $effect(() => {
    at;
    let live = true;
    let made = "";
    const k = kind;
    fetch(`/api/workspaces/${desk.ws!.id}/file/${enc(path)}?raw=1`)
      .then(async (r) => {
        if (!r.ok) throw 0;
        const b = await r.arrayBuffer();
        if (!live) return;
        made = URL.createObjectURL(
          /^p[pgb]m$/.test(k) ? await netpbm(new Uint8Array(b)) : new Blob([b], { type: types[k] || "image/" + k }),
        );
        if (live) {
          src = made;
          bytes = b.byteLength;
          error = "";
        }
      })
      .catch(() => live && (error = "This picture could not be read. The file may be unfinished or damaged."));
    return () => {
      live = false;
      if (made) setTimeout(() => URL.revokeObjectURL(made), 1000);
    };
  });
  // PPM, PGM and PBM: the formats programs write first, and the ones browsers do not know.
  async function netpbm(b: Uint8Array) {
    let i = 2;
    const type = b[1] - 48;
    const word = () => {
      for (;;) {
        while (b[i] <= 32) i++;
        if (b[i] !== 35) break;
        while (b[i] !== 10 && i < b.length) i++;
      }
      let n = 0;
      if (!(b[i] >= 48 && b[i] <= 57)) throw 0;
      while (b[i] >= 48 && b[i] <= 57) n = n * 10 + b[i++] - 48;
      return n;
    };
    const w = word();
    const h = word();
    const top = type === 1 || type === 4 ? 1 : word();
    const out = new ImageData(w, h);
    const channels = type === 3 || type === 6 ? 3 : 1;
    if (type > 3) i++;
    for (let y = 0, p = 0; y < h; y++)
      for (let x = 0; x < w; x++, p += 4)
        for (let c = 0; c < channels; c++) {
          const v =
            type === 4
              ? 1 - ((b[i + y * Math.ceil(w / 8) + (x >> 3)] >> (7 - (x & 7))) & 1)
              : type === 1
                ? 1 - word()
                : type < 4
                  ? word()
                  : top > 255
                    ? (b[i++] << 8) | b[i++]
                    : b[i++];
          out.data[p + c] = (v / top) * 255;
          if (channels === 1) out.data[p + 1] = out.data[p + 2] = out.data[p];
          out.data[p + 3] = 255;
        }
    const canvas = new OffscreenCanvas(w, h);
    canvas.getContext("2d")!.putImageData(out, 0, 0);
    return canvas.convertToBlob();
  }
  const fitted = $derived(box && wide ? Math.min(1, (box.clientWidth - 48) / wide, (box.clientHeight - 48) / high) : 1);
  const scale = $derived(zoom || fitted);
  const step = (by: number) => (zoom = Math.max(0.05, Math.min(32, scale * by)));
</script>

<div class="tool">
  <span class="num">
    {#if wide}{wide} × {high}{/if}
  </span><span class="num">
    {#if bytes}{size(bytes)}{/if}
  </span><i></i>
  {#if kind === "svg"}<Button look="quiet" size="s" onclick={() => ide.open(path, { as: "text" })}>
      Open as text
    </Button>{/if}<Button look="quiet" size="s" label="Smaller" onclick={() => step(1 / 1.25)}>−</Button><button
    class="num at"
    onclick={() => (zoom = zoom ? 0 : 1)}
  >
    {Math.round(scale * 100)}%
  </button><Button look="quiet" size="s" label="Larger" onclick={() => step(1.25)}>+</Button>
</div>
{#if error}<p class="faint">{error}</p>{:else}
  <div
    class="room"
    bind:this={box}
    {@attach (n) => {
      const f = (e: WheelEvent) => {
        if (e.ctrlKey) {
          e.preventDefault();
          step(e.deltaY < 0 ? 1.12 : 1 / 1.12);
        }
      };
      n.addEventListener("wheel", f, { passive: false });
      return () => n.removeEventListener("wheel", f);
    }}
  >
    {#if src}<img
        {src}
        alt={path}
        class={[{ sharp: scale >= 2 }]}
        style:width={wide ? wide * scale + "px" : undefined}
        onload={(e) => {
          const i = e.currentTarget as HTMLImageElement;
          wide = i.naturalWidth;
          high = i.naturalHeight;
        }}
        onerror={() => (error = "This picture could not be read. The file may be unfinished or damaged.")}
        draggable="false"
      />{/if}
  </div>{/if}

<style>
  .tool {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: none;
    height: var(--h-tool);
    padding: 0 5px 0 14px;
    border-bottom: 1px solid var(--line);
  }
  i {
    flex: 1;
  }
  .tool :global(.b) {
    margin-left: -8px;
  }
  .at {
    min-width: 46px;
    height: 26px;
    margin-left: -8px;
    border-radius: var(--r-2);
    text-align: center;
    color: var(--ink-3);
  }
  .at:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .room {
    flex: 1;
    min-height: 0;
    display: grid;
    place-items: safe center;
    overflow: auto;
    padding: 24px;
    background: radial-gradient(var(--dot) 1px, transparent 1px) 0 0 / 16px 16px;
  }
  img {
    max-width: none;
  }
  .sharp {
    image-rendering: pixelated;
  }
  p {
    padding: 24px;
  }
</style>
