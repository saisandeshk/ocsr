<script lang="ts">
  // In the top bar while something is open that one can learn from: be quizzed on it, get an exercise for it, see how it went before.
  import { CircleQuestionMark, GraduationCap, Hammer } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { makings } from "../made/made.svelte";
  import { quizzes } from "./quiz.svelte";
  const cut = (s: string, most = 44) => (s.length > most ? s.slice(0, most - 2).trimEnd() + "…" : s);
  /** What was done with what is open here, the newest first. */
  const before = (): Item[] => {
    const here = new Set(desk.sources.map((s) => s.title));
    return [
      ...quizzes.lines
        .filter((l) => l.total)
        .map((l) => ({
          at: l.made,
          item: {
            label: cut(l.about.title, 34),
            icon: CircleQuestionMark,
            note: l.done < l.total ? `${l.done} of ${l.total} answered` : `${l.right} of ${l.total}`,
            run: () => void quizzes.open(l),
          },
        })),
      ...makings.all
        .filter((m) => here.has(m.about.of))
        .map((m) => ({
          at: m.made,
          item: { label: cut(m.title), icon: Hammer, run: () => void makings.open(m).catch(fail) },
        })),
    ]
      .sort((a, b) => b.at - a.at)
      .slice(0, 6)
      .map((x) => x.item);
  };
  const items = (): Item[] => {
    const [now, ...others] = quizzes.scopes;
    const had = before();
    return [
      { heading: cut(now.title, 36) },
      {
        label: "Quiz me",
        icon: CircleQuestionMark,
        keys: "Alt+Shift+Q",
        run: () => void quizzes.start(now).catch(fail),
      },
      { label: "Give me an exercise", icon: Hammer, keys: "Alt+P", run: () => void makings.start(now).catch(fail) },
      "line",
      ...(others.length ? [{ label: "Quiz me on another part", run: () => void run("quiz.choose") } as Item] : []),
      { label: "An exercise about something else", run: () => void run("made.choose") },
      ...(had.length ? [{ heading: "Before" } as Item, ...had] : []),
    ];
  };
  const near = () => Promise.all([quizzes.load(), makings.load()]);
</script>

{#if quizzes.scopes.length}<Menu {items} align="end" width={320}>
    {#snippet button({ toggle, open })}<Button
        look="quiet"
        icon={GraduationCap}
        label="Check yourself: questions and exercises for this"
        pressed={open}
        onpointerenter={near}
        onclick={async (e) => {
          const at = { currentTarget: e.currentTarget } as unknown as Event;
          await near();
          toggle(at);
        }}
      />{/snippet}
  </Menu>{/if}
