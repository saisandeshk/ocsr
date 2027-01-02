// What a question can take along from the right half of the desk: the file, what happened when it ran, what its tests
// said, and the moment the debugger or the time machine stands at.
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { sight } from "../../core/sights.svelte";
import { ide } from "../../ide/ide.svelte";
import { dbg } from "../debug/debugger.svelte";
import { checker } from "../practice/checker.svelte";
import { curved, num } from "../run/plot";
import { runner } from "../run/run.svelte";
import { hints } from "../shapes/shapes.svelte";
import { machine } from "../trace/machine.svelte";
import { said } from "../trace/say";
import { charts, type Table } from "../../../../shared/curves";
import { asks } from "../../../../shared/practice";
import type { Problem } from "../../../../shared/types";

const AROUND = 200;
const name = (path: string) => path.split("/").pop()!;
const problem = (p: Problem) => `${p.path}:${p.line}:${p.column} ${p.severity}: ${p.message}`;
const fence = (title: string, text?: string | null) => (text ? `${title}:\n${text.slice(0, 3000)}` : "");
/** How the first of its curves ended. */
const lastOf = (tables: Table[]) => {
  const l = charts(tables)[0]?.lines[0];
  return l ? `${l.name} ended at ${num(l.points.at(-1)?.[1], l.unit)}` : "no curve";
};
const join = (...l: (string | false | null | undefined)[]) => l.filter(Boolean).join("\n");

export function watch() {
  sight({
    id: "code",
    kind: "code",
    order: 20,
    title: () => !!ide.tab?.doc && !!ide.active && name(ide.active),
    get: async () => {
      const path = ide.active!;
      const lines: string[] = ((await ide.text(path)) ?? "").split("\n");
      const at = ide.cursor.line;
      const from = lines.length > 2 * AROUND + 100 ? Math.max(1, at - AROUND) : 1;
      const to = from > 1 || lines.length > 2 * AROUND + 100 ? Math.min(lines.length, at + AROUND) : lines.length;
      const width = String(to).length;
      const wrong = ide.problems.filter((p) => p.path === path && p.severity !== "hint").slice(0, 12);
      const pick = ide.selection();
      return join(
        `The file ${path}, ${ide.lang}. The cursor is on line ${at}.`,
        !!pick?.text.trim() && `Selected: lines ${pick!.startLine} to ${pick!.endLine}.`,
        from > 1 || to < lines.length ? `Lines ${from} to ${to} of ${lines.length}:` : "",
        lines
          .slice(from - 1, to)
          .map((l, i) => `${String(from + i).padStart(width)}  ${l}`)
          .join("\n"),
        wrong.length > 0 && `\nWhat the editor marks:\n${wrong.map(problem).join("\n")}`,
        fence("\nWhat the lines made when it ran last (shapes)", hints.told(path, from, to)),
      );
    },
    offers: () => (ide.selection()?.text.trim() ? ["Explain this", "Could it be simpler?"] : ["What could be better?"]),
  });
  sight({
    id: "output",
    kind: "output",
    order: 30,
    title: () => {
      const s = runner.state;
      return s?.phase === "done" && (s.path === ide.active || s.files?.includes(ide.active ?? "")) && "the last run";
    },
    get: async () => {
      const s = runner.state!;
      const { text } = await api.get<{ text: string }>(`/run/${desk.ws!.id}/said`).catch(() => ({ text: "" }));
      return join(
        `${s.path} ran. ${s.message ?? ""}`,
        s.crash &&
          join(
            `${s.crash.what}. ${s.crash.why ?? ""}`,
            s.crash.frames
              .slice(0, 8)
              .map((f) => `  in ${JSON.stringify(f)}`)
              .join("\n"),
          ),
        !!s.problems?.length && `Problems:\n${s.problems.slice(0, 12).map(problem).join("\n")}`,
        fence("What it printed", text),
        ...runner.charts.slice(0, 3).map((c) => fence(`${c.title} over ${c.x || "its lines"}, as a curve`, curved(c))),
        runner.charts.length > 0 &&
          !!runner.before.length &&
          `The runs of this program, the latest first, with what was changed for each:\n${runner.before
            .slice(0, 6)
            .map((b) => `  ${b.change ?? "the first"}: ${lastOf(b.tables)}`)
            .join("\n")}`,
      );
    },
    offers: () => [
      ...(runner.state?.ok === false ? ["What went wrong?"] : []),
      ...(runner.charts.length ? ["What does the curve tell me?"] : []),
    ],
  });
  const failing = () =>
    checker.now && !checker.busy && (checker.path === ide.active || checker.what?.lab)
      ? checker.now.results.filter((r) => r.ok === false)
      : [];
  sight({
    id: "tests",
    kind: "tests",
    order: 40,
    title: () => {
      const n = failing().length;
      return n > 0 && `${n} failing ${n === 1 ? "test" : "tests"}`;
    },
    get: () =>
      (checker.what?.lab ? `These are tests of ${checker.what.title}.\n\n` : "") +
      (checker.stale ? "They have changed the program since these tests ran.\n\n" : "") +
      failing()
        .slice(0, 5)
        .map((r) =>
          join(
            `Test: ${r.name}`,
            r.call && `Called: ${r.call}`,
            r.args !== undefined && `Arguments: ${r.args}`,
            fence("Input", r.stdin),
            fence("Got", r.got),
            fence(asks(r.op), r.want),
            r.error && `Error: ${r.error}`,
            r.message && r.message !== r.error && r.message.slice(0, 1500),
            r.own && `In their code: ${r.own.path}:${r.own.line}`,
          ),
        )
        .join("\n\n"),
    offers: () => ["Give me a hint", "What does this test want?"],
  });
  sight({
    id: "state",
    kind: "state",
    order: 35,
    title: () =>
      machine.front && machine.now
        ? `step ${machine.at + 1} of ${machine.count}`
        : dbg.stopped && dbg.frame
          ? "where it stopped"
          : null,
    get: () => {
      const now = machine.front ? machine.now : null;
      if (now)
        return join(
          `The recording of ${machine.path} stands before line ${now.line}, step ${machine.at + 1} of ${machine.count}.`,
          now.returned && `${now.returned.name} has just returned ${now.returned.text}.`,
          ...now.frames
            .slice(0, 8)
            .map((f) =>
              join(
                `${f.name}, ${f.path}:${f.line}`,
                ...f.vars.slice(0, 40).map((v) => `  ${v.type} ${v.name} = ${said(v, now, 300).text}`),
              ),
            ),
          now.objects.length > 0 &&
            `On the heap and elsewhere:\n${now.objects
              .slice(0, 40)
              .map((o) => `  ${o.name ?? ""} ${o.value.type} ${o.value.text.slice(0, 300)}`)
              .join("\n")}`,
        );
      const s = dbg.shot!;
      return join(
        `The debugger has stopped it. ${s.title}. ${s.detail ?? ""}`,
        ...s.frames.slice(0, 8).map((f) => `  ${JSON.stringify(f)}`),
        `Variables:\n${s.locals
          .slice(0, 40)
          .map((v) => `  ${JSON.stringify(v).slice(0, 400)}`)
          .join("\n")}`,
      );
    },
    offers: () => ["What just happened?"],
  });
}
