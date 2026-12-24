<script lang="ts">
  import { fly } from "svelte/transition";
  import { X } from "@lucide/svelte";
  import { dismiss, toasts } from "../core/toast.svelte";
</script>
<div class="toasts" role="status" aria-live="polite">
  {#each toasts as t (t.id)}<div class="toast {t.kind}" in:fly={{ y: 10, duration: 160 }} out:fly={{ y: 6, duration: 110 }}><span>{t.text}</span>{#if t.action}<button class="act" onclick={() => { t.action!.run(); dismiss(t.id); }}>{t.action.label}</button>{/if}<button aria-label="Dismiss" onclick={() => dismiss(t.id)}><X size={13} /></button></div>{/each}
</div>
<style>
  .toasts { position: fixed; z-index: 60; left: 50%; bottom: 34px; translate: -50% 0; display: grid; justify-items: center; gap: 6px; pointer-events: none; }
  .toast { display: flex; align-items: center; gap: 12px; max-width: min(560px, 92vw); padding: 8px 8px 8px 14px; border-radius: var(--r-3); background: var(--solid); color: var(--on-solid); font: 500 13px/1.45 var(--sans); box-shadow: var(--shadow); pointer-events: auto; }
  .bad { background: var(--bad); color: #fff; } button { display: grid; place-items: center; min-width: 22px; height: 22px; border-radius: 5px; opacity: .65; } button:hover { opacity: 1; background: rgb(128 128 128 / .22); } .act { padding: 0 8px; opacity: 1; font-weight: 650; text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1px; }
</style>
