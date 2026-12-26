<script lang="ts">
  // In the top bar while something is open that one can be asked about: be quizzed on it, or see how it went before.
  import { CircleQuestionMark, ListTree } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { quizzes } from "./quiz.svelte";
  const cut = (s: string) => (s.length > 44 ? s.slice(0, 42).trimEnd() + "…" : s);
  const items = (): Item[] => {
    const [now, ...others] = quizzes.scopes;
    const had = quizzes.lines.filter((l) => l.total).slice(0, 5);
    return [
      { heading: "Quiz me on" },
      {
        label: cut(now.title),
        icon: CircleQuestionMark,
        keys: "Alt+Shift+Q",
        run: () => void quizzes.start(now).catch(fail),
      },
      ...(others.length
        ? [{ label: "Something else in it", icon: ListTree, run: () => void run("quiz.choose") } as Item]
        : []),
      ...(had.length
        ? [
            { heading: "Asked before" } as Item,
            ...had.map((l): Item => ({
              label: cut(l.about.title),
              note: l.done < l.total ? `${l.done} of ${l.total} answered` : `${l.right} of ${l.total}`,
              run: () => void quizzes.open(l),
            })),
          ]
        : []),
    ];
  };
</script>

{#if quizzes.scopes.length}<Menu {items} align="end" width={320}>
    {#snippet button({ toggle, open })}<Button
        look="quiet"
        icon={CircleQuestionMark}
        label="Quiz me on this"
        keys="Alt+Shift+Q"
        pressed={open || desk.source?.kind === "quiz"}
        onpointerenter={() => void quizzes.load()}
        onclick={async (e) => {
          const at = { currentTarget: e.currentTarget } as unknown as Event;
          await quizzes.load();
          toggle(at);
        }}
      />{/snippet}
  </Menu>{/if}
