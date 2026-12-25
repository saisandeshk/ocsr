<script lang="ts">
  // Markdown as it reads: a text cell, or a result that is one.
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import "./cells.css";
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
  /** Drawings are made for white paper, and most can be seen through. On a dark page they get some to stand on; small signs and
   *  photographs need none. */
  const paper = (node: HTMLElement) => {
    const came = ({ target: i }: Event) => {
      if (i instanceof HTMLImageElement && i.naturalWidth > 90 && i.naturalHeight > 50 && !/\.jpe?g\b/i.test(i.src))
        i.classList.add("drawn");
    };
    node.addEventListener("load", came, true);
    return () => node.removeEventListener("load", came, true);
  };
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
<div class="prose cells-prose" onclick={click} {@attach paper}>{@html shown}</div>
