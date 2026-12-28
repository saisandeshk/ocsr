// How the time of an answer grows with its input: what growth.py has measured, in sentences. Said is only what the numbers show. Times
// that jump about are left out, and where nothing is left there is no answer at all.
import type { Growth } from "../../../shared/practice.ts";
import type { Judging } from "../content/problem.ts";

export type Measured = {
  of: "ms" | "reads";
  /** The next size is twice as large, or larger by one. */ by: "double" | "one";
  /** Size, yours, the reference. */ points: [number, number, number][];
  /** The size at which yours was stopped. */ cut: number | null;
  what: "input" | "cells" | "n";
  /** Only one size grows. With two, n * m looks like n * n. */ single: boolean;
  /** The input is made of numbers that can be large. */ numbers: boolean;
  /** Where most of the time goes: how often it runs at two sizes, and the seconds it takes each time. */
  line?: { no: number; text: string; sizes: [number, number]; runs: [number, number]; each: [number, number] };
  /** The function that is called most often. */ calls?: {
    name: string;
    sizes: [number, number];
    runs: [number, number];
  };
};

const count = (n: number) => n.toLocaleString("en");
const some = (v: number) => (v >= 10 ? count(Math.round(v)) : v >= 0.095 ? v.toFixed(1).replace(/\.0$/, "") : "0.1");
const ms = (v: number) => (v < 0.1 ? "less than 0.1 ms" : `${some(v)} ms`);
const times = (r: number) => `${r >= 10 ? Math.round(r) : r.toFixed(1)} times`;

/** By what the values grow from one size to the next, over the last of them, and whether they do so evenly. */
export function pace(values: number[]): { by: number; even: boolean } | null {
  const v = values.slice(-5).map(Math.log2);
  const k = v.length;
  if (k < 2 || !v.every(Number.isFinite)) return null;
  const [mx, my] = [(k - 1) / 2, v.reduce((a, b) => a + b) / k];
  const slope = v.reduce((s, y, x) => s + (x - mx) * (y - my), 0) / v.reduce((s, _, x) => s + (x - mx) ** 2, 0);
  const off = Math.max(...v.map((y, x) => Math.abs(y - my - slope * (x - mx))));
  // Two points lie on every line. They are enough only where no noise makes such a step.
  return { by: 2 ** slope, even: k === 2 ? 2 ** slope >= 6 : off <= 0.3 };
}

/** What such a growth is called, where it can be told. */
function called(by: number, m: Measured): string {
  if (m.by === "one") return Math.abs(by - 2) < 0.12 ? "2^n" : Math.abs(by - 3) < 0.15 ? "3^n" : "";
  if (!m.single || m.what === "cells") return "";
  const p = Math.log2(by);
  return p > 0.4 && p < 0.6 ? "sqrt(n)" : p > 1.8 && p < 2.35 ? "n^2" : p > 2.8 && p < 3.3 ? "n^3" : "";
}

const sorts = (code: string) => /\bsorted\(|\.sort\(/.test(code.replace(/#.*$/gm, ""));

/** Where the time goes, for an answer that is slower than it has to be. */
function where({ line, calls, by }: Measured, path: string): Partial<Growth> {
  const at = (sizes: [number, number], runs: [number, number]) =>
    `${count(runs[0])} times for ${count(sizes[0])} and ${count(runs[1])} times for ${count(sizes[1])}`;
  const steps = by === "one" ? 1.3 : 1.7;
  if (calls && calls.runs[1] > 4 * calls.sizes[1] && calls.runs[1] / calls.runs[0] > steps)
    return { where: `\`${calls.name}\` is called ${at(calls.sizes, calls.runs)}.` };
  if (!line) return {};
  const [runs, each] = [line.runs[1] / line.runs[0], line.each[1] / line.each[0]];
  const place = { path, line: line.no };
  const most = `Most of the time goes into \`${line.text}\``;
  if (runs > 2.8 || (by === "one" && runs > steps))
    return { at: place, where: `${most}. It runs ${at(line.sizes, line.runs)}.` };
  if (each > 1.6 && line.runs[1] > 1)
    return {
      at: place,
      where: `${most}. It runs ${at(line.sizes, line.runs)}, but each time takes ${times(each)} as long for the larger one: there is a loop inside this line.`,
    };
  return { at: place, where: `${most}.` };
}

export function grown(
  m: Measured,
  { goal, solution }: Judging,
  code: string,
  path: string,
  slow: boolean,
): Growth | null {
  const { points, by: step, what, cut } = m;
  const out = { of: m.of, what, points, goal };
  const reference = goal ? `The reference, \`${goal}\`,` : "The reference";
  const mine = pace(points.map((p) => p[1]));
  const theirs = Math.min(...points.map((p) => p[2])) >= 0.02 ? pace(points.map((p) => p[2])) : null;
  const between = pace(points.map((p) => p[1] / p[2]));
  const last = points.at(-1);
  const more =
    step === "one"
      ? what === "n"
        ? "An n larger by one takes"
        : "One more in the input takes"
      : { input: "Twice the input takes", cells: "Twice as many cells take", n: "Twice as large an n takes" }[what];

  if (!last)
    return cut && slow
      ? {
          ...out,
          say: [
            what === "n"
              ? `For n = ${count(cut)} it was not done after 350 ms.`
              : `With ${cut <= 64 ? "only " : ""}${count(cut)} in the input it was not done after 350 ms.` +
                (m.numbers && cut <= 64
                  ? " So few are quickly gone through: what takes the time is how large the numbers are."
                  : ""),
            ...(goal ? [`The problem can be done in \`${goal}\`.`] : []),
          ],
        }
      : null;

  if (m.of === "reads") {
    if (points.length < 3 || !mine) return null;
    const each = (last[1] - points[0][1]) / (points.length - 1);
    if (mine.by > 1.5)
      return {
        ...out,
        say: [
          `Twice the list takes ${times(mine.by)} as many reads: ${count(last[1])} for a list of ${count(last[0])}.`,
          `${reference} reads ${count(last[2])} of them.`,
        ],
        ...where(m, path),
      };
    if (mine.by > 1.3) return null;
    return {
      ...out,
      say: [
        `In a list of ${count(last[0])} it reads ${count(last[1])} numbers${each >= 0.5 ? `, and about ${some(each)} more each time the list doubles. That is \`log n\`` : ""}.`,
        last[1] > 1.5 * last[2] ? `${reference} reads ${count(last[2])}.` : "",
      ].filter(Boolean),
    };
  }

  const enough = points.length > 2 || (mine?.by ?? 0) >= 6;
  // Both met the same inputs within the same seconds: what they have in common is not in this.
  const alike = !!between?.even && points.length > 2 && Math.abs(Math.log2(between.by)) <= 0.25;
  const far = last[1] / last[2];
  const steep = slow && far > 10 && points.length > 1 && last[1] > 2.8 * points.at(-2)![1];
  if (!mine || !((enough && (mine.even || alike)) || steep)) return null;
  const say: string[] = [];
  let slower = false;
  const its = !mine.even
    ? `From ${count(points.at(-2)?.[0] ?? 0)} to ${count(last[0])} it takes ${times(last[1] / (points.at(-2)?.[1] ?? 1))} as long.`
    : mine.by < 1.15
      ? `${more} hardly any longer.`
      : `${more} ${times(mine.by)} as long.`;
  if (alike) {
    say.push(
      !mine.even
        ? `On the same inputs its time grows as that of the reference${goal ? `, \`${goal}\`` : ""}.`
        : `${its} ${goal ? `The reference, \`${goal}\`, grows in the same way.` : "The reference grows in the same way."}`,
    );
    if (far >= 3) {
      say.push(
        `It takes about ${times(far)} as long as the reference, whatever the size: the difference is in what is done for each item.`,
      );
      slower = slow;
    } else if (goal && !/log|\^/.test(goal) && sorts(code) && !sorts(solution))
      say.push(
        `Yours sorts, though. Sorting all of the input takes \`n log n\`, which over these sizes looks much like \`n\`.`,
      );
  } else {
    const name = mine.even ? called(mine.by, m) : "";
    say.push(its.replace(/\.$/, name ? `: about \`${name}\`.` : "."));
    const wide = `For ${what === "n" ? "n = " : ""}${count(last[0])} it needs ${ms(last[2])}, and yours ${ms(last[1])}.`;
    slower = far > 2 && (!theirs || mine.by > theirs.by * 1.25);
    if (theirs?.even && (slower || far < 0.5)) say.push(`${reference} takes ${times(theirs.by)} as long. ${wide}`);
    else if (slower) say.push(`${reference} is far below that. ${wide}`);
    else if (goal) say.push(`The problem can be done in \`${goal}\`.`);
  }
  return { ...out, say, ...(slower ? where(m, path) : {}) };
}
