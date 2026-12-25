<script lang="ts">
  // Markdown as it reads: a text cell, or a result that is one.
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import { html, onColors } from "./prose";
  let {
    text,
    picture = (h) => h,
    follow,
  }: {
    text: string;
    /** Where a picture of it is. */ picture?: (href: string) => string;
    /** A link that does not lead to the web: a file beside it, a heading. */ follow?: (href: string) => void;
  } = $props();
  // Formulas and colors need something that is fetched with the first of them.
  let again = $state(0);
  $effect(() => {
    const off = [onMath(() => again++), onColors(() => again++)];
    return () => off.forEach((f) => f());
  });
  const shown = $derived.by(() => {
    again;
    return html(text, picture);
  });
  function click(e: MouseEvent) {
    const a = (e.target as HTMLElement).closest("a");
    const href = a?.getAttribute("href");
    if (!href) return;
    e.preventDefault();
    if (/^https?:/.test(href)) void openLink(href).catch(fail);
    else follow?.(href);
  }
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
<div class="prose cells-prose" onclick={click}>{@html shown}</div>
