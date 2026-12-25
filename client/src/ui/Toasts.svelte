<script lang="ts">
  import { prefersReducedMotion } from "svelte/motion";
  import { fly } from "svelte/transition";
  import { X } from "@lucide/svelte";
  import { dismiss, hold, release, toasts, type Toast } from "../core/toast.svelte";
  import { pretty } from "./tip";
  let back: HTMLElement | null = null;
  // Animated by script, so the rule in base.css for less motion does not reach it.
  const move = (y: number, duration: number) => ({ y, duration: prefersReducedMotion.current ? 0 : duration });
  // Its buttons do not take the keyboard from where the reader is writing. They are gone after the click, and it with them.
  const leave = (e: MouseEvent) => e.preventDefault();
  // The field gives the focus back to wherever it came from, with Enter and with Esc.
  function key(e: KeyboardEvent & { currentTarget: HTMLInputElement }, t: Toast) {
    if (e.isComposing || !["Enter", "Escape"].includes(e.key)) return;
    e.preventDefault();
    e.stopPropagation();
    const v = e.currentTarget.value.trim();
    if (e.key === "Enter" && v) t.field!.save(v);
    const to = back;
    dismiss(t.id);
    to?.focus({ preventScroll: true });
  }
</script>

<div class="toasts" role="status" aria-live="polite">
  {#each toasts as t (t.id)}<div
      class="toast {t.kind}"
      role="group"
      in:fly={move(10, 220)}
      out:fly={move(6, 120)}
      onpointerenter={() => hold(t.id)}
      onpointerleave={(e) => !e.currentTarget.contains(document.activeElement) && release(t.id)}
      onfocusin={() => hold(t.id)}
      onfocusout={() => release(t.id)}
    >
      <span>{t.text}</span>{#if t.field}<label>
          <input
            placeholder={t.field.placeholder}
            aria-label={t.field.placeholder}
            spellcheck="false"
            autocomplete="off"
            onfocus={(e) => {
              const from = e.relatedTarget as HTMLElement | null;
              if (from) back = from;
            }}
            onkeydown={(e) => key(e, t)}
          />{#if t.field.keys}<kbd>{pretty(t.field.keys)}</kbd>{/if}
        </label>{/if}{#if t.action}<button
          class="act"
          onmousedown={leave}
          onclick={() => {
            t.action!.run();
            dismiss(t.id);
          }}
        >
          {t.action.label}
        </button>{/if}{#if t.stay}{#if t.share !== undefined}<i style:scale="{t.share} 1"></i>{/if}{:else}<button
          aria-label="Dismiss"
          onmousedown={leave}
          onclick={() => dismiss(t.id)}
        >
          <X size={13} />
        </button>{/if}
    </div>{/each}
</div>

<style>
  .toasts {
    position: fixed;
    z-index: 60;
    left: 50%;
    bottom: 34px;
    translate: -50% 0;
    width: max-content; /* from the middle there would be half a window for it */
    display: grid;
    justify-items: center;
    gap: 6px;
    pointer-events: none;
  }
  .toast {
    position: relative;
    overflow: clip;
    display: flex;
    align-items: center;
    gap: 12px;
    max-width: min(560px, 92vw);
    padding: 8px 8px 8px 14px;
    border-radius: var(--r-3);
    background: var(--solid);
    color: var(--on-solid);
    font: 500 13px/1.45 var(--sans);
    box-shadow: var(--shadow);
    pointer-events: auto;
  }
  /* A long name breaks, and leaves the buttons their room. */
  .toast span {
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .toast i {
    position: absolute;
    left: 0;
    bottom: 0;
    width: 100%;
    height: 2px;
    background: var(--path);
    transform-origin: left;
    transition: scale 0.2s linear;
  }
  .bad {
    background: var(--bad);
    color: var(--on-path);
  }
  button {
    display: grid;
    place-items: center;
    flex: none;
    min-width: 22px;
    height: 22px;
    border-radius: 5px;
    opacity: 0.75;
  }
  button:hover {
    opacity: 1;
    background: color-mix(in srgb, currentColor 18%, transparent);
  }
  .act {
    padding: 0 8px;
    opacity: 1;
    white-space: nowrap;
    font-weight: 650;
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  label {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 270px;
    height: 26px;
    padding: 0 8px 0 10px;
    border-radius: 5px;
    background: color-mix(in srgb, currentColor 9%, transparent);
    transition: background var(--fast);
  }
  label:focus-within {
    background: color-mix(in srgb, currentColor 15%, transparent);
  }
  input {
    flex: 1;
    min-width: 0;
    border: 0;
    background: none;
    outline: none;
    font: 400 13px var(--sans);
  }
  input::placeholder {
    color: currentColor;
    opacity: 0.75;
  }
  kbd {
    font: 500 11px/1 var(--mono);
    opacity: 0.75;
    white-space: nowrap;
  }
  label:focus-within kbd {
    display: none;
  }
</style>
