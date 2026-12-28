// Practice with an answer: tests for problems and exercises, and cases of your own for any program.
import { CircleCheck } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerPanel, registerSlot } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { checker } from "./checker.svelte";

registerPanel({
  id: "tests",
  title: "Tests",
  icon: CircleCheck,
  order: 30,
  load: () => import("./Tests.svelte"),
  when: () => !!checker.path && (checker.has || ide.panel === "tests"),
  badge: () => {
    const r = checker.stale ? undefined : checker.now;
    return r?.results.filter((x) => x.ok === false).length || null;
  },
});
registerSlot({
  place: "run",
  id: "check",
  order: 5,
  load: () => import("./CheckButton.svelte"),
  when: () => checker.has,
});
command(
  {
    id: "check",
    title: "Check against the tests",
    group: "Practice",
    keys: "Alt+T",
    icon: CircleCheck,
    when: () => !!desk.ws && !!checker.path,
    run: async () => {
      const { path } = checker;
      if (!checker.has) {
        ide.show("tests");
        await checker.find(path);
      }
      if (checker.has && checker.path === path) await checker.check();
    },
  },
  {
    id: "check.watch",
    title: "Check again whenever I save",
    group: "Practice",
    when: () => checker.has,
    run: () => {
      checker.watch = !checker.watch;
      if (checker.watch) void checker.check();
    },
  },
  {
    id: "check.trace",
    title: "Watch a test in the time machine",
    group: "Practice",
    when: () => checker.has && checker.traced,
    run: () => checker.trace(),
  },
  {
    id: "check.solution",
    title: "Compare with the reference solution",
    group: "Practice",
    when: () => !!checker.what?.solution,
    run: () => checker.solution(),
  },
);
checker.listen();
