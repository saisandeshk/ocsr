// What a lab says of itself: what it is judged by, line by line, and why it is not passed yet. labkit, the courses' own program, can end
// in many ways without a pass. Each that is known here has a reason in plain words, what to do next, and the line that it belongs to.
// What is not known keeps labkit's own words, and they are shown open.
import type { Attempt, Gate, LabAction, LabState } from "../../../../shared/labs";
import type { Doc, LabInfo } from "../../../../shared/types";

const NAMES: Record<string, string> = {
  fit_seconds: "Training",
  predict_seconds: "Prediction",
  cpu_seconds: "Processor time",
  gpu_seconds: "Time on the graphics card",
  wall_seconds: "Time",
  peak_rss_mb: "Memory",
  gpu_mem_mb: "Memory of the graphics card",
  artifact_mb: "What it saves",
  params: "Parameters",
  latency_ms: "Latency",
};
const nameOfBudget = (k: string) => NAMES[k] ?? worded(k);
const worded = (k: string) => k.charAt(0).toUpperCase() + k.slice(1).replaceAll("_", " ");
const amount = (k: string, v: number) =>
  /seconds$/.test(k)
    ? `${v < 10 ? v.toFixed(1) : Math.round(v).toLocaleString("en")} s`
    : /_mb$/.test(k)
      ? v < 1000
        ? `${v < 10 ? v.toFixed(1) : Math.round(v)} MB`
        : `${(v / 1000).toFixed(1)} GB`
      : /_ms$/.test(k)
        ? `${v.toLocaleString("en", { maximumSignificantDigits: 3 })} ms`
        : v.toLocaleString("en");
export const figure = (v: number) => String(Number(v.toPrecision(4)));
const count = (n: number) => n.toLocaleString("en");
/** "at least 0.5", "at most 3", "between 0.7 and 0.9". */
const range = (min?: number | null, max?: number | null) =>
  min != null && max != null
    ? `between ${figure(min)} and ${figure(max)}`
    : min != null
      ? `at least ${figure(min)}`
      : max != null
        ? `at most ${figure(max)}`
        : "";

type Target = NonNullable<LabState["target"]>;
const goal = ({ higher, threshold }: Target) => (higher ? range(threshold) : range(null, threshold));
const reaches = ({ higher, threshold }: Target, v: number) =>
  threshold === null || (higher ? v >= threshold : v <= threshold);

/** What is being done with it just now. Only a build and a fix have hidden tests. */
export const doing = (action: LabAction, kind?: LabInfo["kind"]) =>
  ({
    test: "Trying it",
    submit: kind === "metric" ? "Measuring it" : "The hidden tests are looking at it",
    final: "Scoring it on the hidden data",
    grade: "Checking the report",
  })[action];

/* ── Why it ended ── */

const OPEN = "Open tests";
const HIDDEN = "Hidden tests";
const OWN = "Your own tests";
const SCORE = "Score on open data";
const FINAL = "Score on hidden data";
const CHECKS = "Checks";
const SCORES = "Your own scores";

export type Share = { passed: number; total: number };
export type Verdict = {
  ok: boolean;
  /** One or two sentences, with `code` in them. */ text: string;
  /** What exactly, one by one. */ list?: string[];
  /** The line it belongs to, and what stands there instead of a number. */ row?: string;
  short?: string;
  /** This is not all: labkit's own words belong to it. */ more?: boolean;
};
type Why = Omit<Verdict, "ok">;

/** What can go wrong while something of the reader's runs by itself: `what` was it doing? */
function broke(what: string, why: string, s: LabState, o: { row: string; time: string }): Why {
  const limit = (k: string) => (s.budgets[k] === undefined ? "" : ` It may take ${amount(k, s.budgets[k])}.`);
  const time = [o.time, "cpu_seconds", "gpu_seconds", "fit_seconds"].find((k) => s.budgets[k] !== undefined) ?? "";
  const row = o.row;
  if (/wall-clock limit/.test(why))
    return {
      text: `${what} took too long and was stopped.${limit(time)} Look for work that is done again and again, or one by one where it could be done at once.`,
      row: time ? nameOfBudget(time) : row,
      short: "Stopped",
    };
  if (/memory limit|^MemoryError/.test(why))
    return {
      text: `${what} took too much memory and was stopped.${limit("peak_rss_mb")} Look for what is kept and not needed, or work on a part at a time.`,
      row: s.budgets.peak_rss_mb === undefined ? row : NAMES.peak_rss_mb,
      short: "Stopped",
    };
  if (/labkit: connecting/.test(why))
    return {
      text: `${what} tried to reach the network. A lab is judged without it: work with what the lab gives you.`,
      row,
      short: "No score",
    };
  if (/PermissionError: labkit:/.test(why))
    return {
      text: `${what} tried to write outside of its own folder. It may write to \`ctx.tmp\` and \`ctx.artifact\` only.`,
      row,
      short: "No score",
      more: true,
    };
  if (/gpu_exec|GPU-machine/.test(why))
    return {
      text: `The machine with the graphics card did not answer, so nothing was judged.${s.away ? ` The course calls it \`${s.away}\`, and ssh on this machine does not know that name.` : " See whether ssh reaches it."}`,
      row,
      short: "Not judged",
      more: !s.away,
    };
  const missing = /^(?:ModuleNotFoundError: )No module named '([\w.]+)'/.exec(why)?.[1];
  if (missing)
    return { text: `${what} failed: there is no module \`${missing}\`.`, row, short: "No score", more: true };
  if (/wrote no result/.test(why))
    return {
      text: `${what} ended in the middle, and the program is gone without a word.`,
      row,
      short: "No score",
      more: true,
    };
  const [, error, says = ""] = /^(?:\w+\.)*(\w+): ?(.*)/.exec(why) ?? [];
  return {
    text: error
      ? `${what} failed with \`${error}\`${says ? `: ${says.replace(/[.\s]*$/, "")}` : ""}.`
      : `${what} failed: ${why.replace(/[.\s]*$/, "")}.`,
    row,
    short: "No score",
    more: true,
  };
}

/** labkit's own words for an end without a judgment, and ours. */
const ENDS: [RegExp, (m: RegExpExecArray, s: LabState) => Why][] = [
  [/^interrupted before it finished/, () => ({ text: "It was stopped before it came to an end. Nothing was judged." })],
  [
    /^the (visible|heldback) suite went over its (\d+) s limit/,
    ([, which, n]) =>
      which === "visible"
        ? {
            text: `The open tests were stopped at their limit of ${count(+n)} seconds. Look for a loop that never ends.`,
            row: OPEN,
            short: "Stopped",
          }
        : {
            text: `The hidden tests were stopped at their limit of ${count(+n)} seconds. Their input can be much larger than that of the open ones, so look for work that grows faster than it has to.`,
            row: HIDDEN,
            short: "Stopped",
          },
  ],
  [
    /^the (visible|heldback) suite ran no tests/,
    ([, which]) => ({
      text: `There was no ${which === "visible" ? "open" : "hidden"} test to run. That is a fault of the lab, and not yours.`,
      row: which === "visible" ? OPEN : HIDDEN,
      short: "None",
      more: true,
    }),
  ],
  [
    /^no regression tests: (\S+?)\/? does not exist/,
    ([, folder], s) => ({
      text: `The folder for your own tests, \`${folder}\`, is not there.${s.own ? ` ${count(s.own.need)} are needed that fail on the original code and pass on yours.` : ""}`,
      row: OWN,
      short: "0",
    }),
  ],
  [
    /^regression run regression-\w+: (.*)/,
    ([, why]) => ({
      text: /went over its/.test(why)
        ? "Your own tests did not come to an end and were stopped. They run on the original code as well: a loop that never ends there needs a limit in the test."
        : "Your own tests could not be run.",
      row: OWN,
      short: "Not run",
      more: !/went over its/.test(why),
    }),
  ],
  [
    /^fit (?:did not finish|failed): (.*)/,
    ([, why], s) => broke("Training", why, s, { row: SCORE, time: "cpu_seconds" }),
  ],
  [
    /^loading the (?:saved )?artifact and predicting failed: (.*)/,
    ([, why], s) =>
      broke("It trains. Loading what it saved and predicting with it", why, s, { row: SCORE, time: "predict_seconds" }),
  ],
  [
    /^(?:the )?family (\S+): (.*)/,
    ([, name, why], s) =>
      broke(`Predicting the hidden data “${name}”`, why, s, { row: FINAL, time: "predict_seconds" }),
  ],
  [
    /^scoring (?:the visible predictions |family (\S+) )?failed: (\d+) predictions for (\d+)/,
    ([, name, n, all]) => ({
      text: `It gave ${count(+n)} ${+n === 1 ? "answer" : "answers"} for ${count(+all)} inputs${name ? ` of “${name}”` : ""}. Each input needs one, in the same order.`,
      row: name ? FINAL : SCORE,
      short: "No score",
    }),
  ],
  [
    /^scoring (?:the visible predictions |family (\S+) )?failed: (.*)/,
    ([, name, why]) => ({
      text: `Its answers could not be scored: ${why.replace(/[.\s]*$/, "")}.`,
      row: name ? FINAL : SCORE,
      short: "No score",
      more: true,
    }),
  ],
  [
    /^this lab sets a parameter budget/,
    () => ({
      text: "This lab counts the parameters of your model. Give it a method `num_parameters()` that says how many there are.",
      row: NAMES.params,
      short: "Not known",
    }),
  ],
  [
    /^num_parameters\(\) says (\d+), but the artifact is only (\d+) bytes/,
    ([, n]) => ({
      text: `\`num_parameters()\` says ${count(+n)}, and what was saved is too small to hold so many. Save the whole model, and count what is in it.`,
      row: NAMES.params,
      short: "Not right",
    }),
  ],
  [
    /^could not (?:build|read) .*/,
    () => ({
      text: "The data of this lab could not be made on this machine, so nothing was judged. That is not about your code.",
      more: true,
    }),
  ],
  [
    /^\S*labs\/\S+ does not exist/,
    () => ({
      text: "The folder of this lab is gone. Put its handout there again, from the menu beside the buttons.",
    }),
  ],
  [
    /^nothing registered/,
    () => ({
      text: "There is nothing to score yet. First say in a terminal what you expect of your predictor, with `lab register`, as the page describes it.",
      row: FINAL,
    }),
  ],
  // What is refused is not marked as an error.
  [
    /^no finals left .* allows (\d+)/,
    ([, n]) => ({ text: `All ${count(+n)} final scores are used, and there are no more.`, row: FINAL }),
  ],
  [/^no saved submission to score/, () => ({ text: "There is nothing to score yet. Submit it first." })],
  [
    /^attempt \d+ went over a budget/,
    () => ({
      text: "The last submission costs more than it may, so it cannot be scored. Make it cheaper and submit it again.",
    }),
  ],
  [
    /^the artifact of attempt \d+ is missing/,
    () => ({ text: "What the last submission saved is not there any more. Submit it again." }),
  ],
];
/** Why there is no judgment, from what labkit said. */
function ended(s: LabState, said: string): Why {
  // The first that is known is the one that the others follow from.
  for (const line of said.split("\n").filter((l) => s.refused || l.startsWith("error: ")))
    for (const [words, why] of ENDS) {
      const m = words.exec(line.replace(/^error: /, ""));
      if (m) return why(m, s);
    }
  const first = /^error: (.*)$/m.exec(said)?.[1];
  return { text: first ?? "It could not be judged.", more: said.trim() !== `error: ${first}` };
}

const sum = (c?: { passed: number; failed: number; errored: number }) =>
  c && { passed: c.passed, total: c.passed + c.failed + c.errored };
const last = (s: LabState, ...actions: string[]): Attempt | undefined =>
  s.attempts.find((a) => actions.includes(a.action) && a.status !== "error");
const names = (ids: string[]) => new Intl.ListFormat("en-GB").format(ids);

/** Why tests, or a score over them, are not enough. */
function short(a: Attempt, s: LabState): Why {
  const { visible: v, heldback: h } = a.counts;
  const failing = (v?.failed ?? 0) + (v?.errored ?? 0);
  const hidden = (h?.failed ?? 0) + (h?.errored ?? 0);
  if (v && failing) {
    const all = v.passed + failing;
    const unread = v.unloaded ?? a.failed.filter((f) => f.startsWith("collect:")).length;
    return unread
      ? { text: "The open tests cannot load your code yet. Check says what stops them.", row: OPEN }
      : {
          text:
            `${count(failing)} of ${count(all)} open tests ${failing === 1 ? "fails" : "fail"}` +
            (h && hidden
              ? `, and ${count(hidden)} of ${count(h.passed + hidden)} hidden ones. Begin with the open ${failing === 1 ? "one" : "ones"}: Check leads to the line.`
              : `. Once ${failing === 1 ? "it passes" : "they pass"}, the hidden ones are worth a try.`),
          row: OPEN,
        };
  }
  if (h && hidden)
    return h.unloaded
      ? {
          text: "All open tests pass, and the hidden ones cannot load your code: something they ask for is missing, or has another name. Compare your names with those on the page.",
          row: HIDDEN,
        }
      : {
          text: `All open tests pass, and ${count(hidden)} of ${count(h.passed + hidden)} hidden ones ${hidden === 1 ? "does" : "do"} not. They ask the same of harder input, and the page says what they look at.`,
          row: HIDDEN,
        };
  if (s.own && a.own != null && a.own < s.own.need) {
    const idle = Object.entries(a.idle ?? {});
    return {
      text: `${v ? "All open and hidden tests pass. What is missing are tests of your own" : "Tests of your own are missing"}: ${count(s.own.need)} are needed that fail on the original code and pass on yours, and ${a.own ? `${count(a.own)} ${a.own === 1 ? "does" : "do"}` : idle.length ? "none does yet" : "there is none yet"}. They belong in \`${s.own.folder}\`.`,
      list: idle.slice(0, 12).map(([name, why]) => `\`${name.split("::").pop()}\` ${why}`),
      row: OWN,
    };
  }
  const t = s.target;
  if (t && a.action === "final") return unscored(a, t, s);
  if (t && typeof a.visible === "number" && t.threshold !== null)
    return {
      text: `The score is ${figure(a.visible)}, and it has to be ${goal(t)}.`,
      row: SCORE,
    };
  const checks = a.checks ?? [];
  const bad = checks.filter((c) => !c.ok);
  if (bad.length)
    return {
      text: `${count(bad.length)} of ${count(checks.length)} checks ${bad.length === 1 ? "does" : "do"} not pass:`,
      list: bad.map((c) => c.name + (c.says ? `: ${c.says}` : "")),
      row: CHECKS,
    };
  const problems = a.problems ?? [];
  if (problems.length) {
    // What is said of many points of the rubric is said once.
    const by = new Map<string, string[]>();
    for (const p of problems) {
      const [, point, what] = /^(\S+): (.*)$/.exec(p) ?? [, "", p];
      by.set(what!, [...(by.get(what!) ?? []), ...(point ? [point] : [])]);
    }
    return {
      text: `Every check passes. What is missing are your own scores by the rubric${s.report ? `, in \`${s.report.file}\`` : ""}:`,
      list: [...by].map(([what, points]) =>
        what === "not scored"
          ? `${names(points)} ${points.length === 1 ? "has" : "have"} no score yet`
          : (points.length ? names(points) + ": " : "") + what,
      ),
      row: SCORES,
    };
  }
  return { text: "It is not passed yet. This is what its program says:", more: true };
}
/** Why the score that counts is not good enough. */
function unscored(a: Attempt, t: Target, s: LabState): Why {
  const left = s.finals - s.used;
  const next = left
    ? ` Work on the open data first: ${left === 1 ? "one final score is" : `${count(left)} final scores are`} left.`
    : " That was the last final score.";
  const value = a.heldback;
  if (a.claim && typeof value === "number")
    return {
      text: a.claim.inside
        ? `You said it would be between ${figure(a.claim.low)} and ${figure(a.claim.high)}, and it is ${figure(value)}. But that is a wider range than the rubric allows.${next}`
        : `You said it would be between ${figure(a.claim.low)} and ${figure(a.claim.high)}, and it is ${figure(value)}.${next}`,
      row: FINAL,
    };
  const parts = a.families.filter((f) => f.metric === t.metric);
  const worst = parts.toSorted((x, y) => (t.higher ? x.value - y.value : y.value - x.value))[0];
  const gates = t.gates.flatMap((g) => {
    const bad = a.families.filter((f) => f.metric === g.metric && !holds(g, f.value));
    const is = bad.map((f) => figure(f.value) + (g.each ? ` in “${f.name}”` : ""));
    return bad.length ? [`${worded(g.metric)} has to be ${range(g.min, g.max)}, and is ${names(is)}`] : [];
  });
  if (gates.length && (typeof value !== "number" || reaches(t, value)))
    return {
      text: `The score on the hidden data is good enough. Something else is not.${next}`,
      list: gates,
      row: worded(t.gates.find((g) => !met(g, a))!.metric),
    };
  return {
    text: `The score on the hidden data is ${figure(value ?? 0)}, and it has to be ${goal(t)}.${parts.length > 1 && worst ? ` “${worst.name}” is the worst part of it, with ${figure(worst.value)}.` : ""}${next}`,
    list: gates,
    row: FINAL,
  };
}
const holds = (g: Gate, v: number) => (g.min == null || v >= g.min) && (g.max == null || v <= g.max);
const met = (g: Gate, a: Attempt) => a.families.filter((f) => f.metric === g.metric).every((f) => holds(g, f.value));

/** What the last thing that was done with it has shown. `open`: what the desk's own check says about the code as it is now. */
export function verdict(s: LabState, open?: Share): Verdict | null {
  const [a] = s.attempts;
  const said = s.said ?? "";
  if (s.refused || !a) return said ? { ok: false, ...ended(s, said) } : null;
  if (a.status === "error") return { ok: false, ...ended(s, said) };
  const { visible: v, heldback: h } = a.counts;
  if (a.status === "budget") {
    const over = Object.entries(s.budgets).filter(([k, most]) => (a.budgets[k] ?? 0) > most);
    if (!over.length) return { ok: false, ...ended(s, said) };
    return {
      ok: false,
      text: `It works, and costs more than it may: ${names(over.map(([k, most]) => `${nameOfBudget(k).toLowerCase()} ${amount(k, a.budgets[k])}, where ${amount(k, most)} ${/seconds|_m[bs]$/.test(k) ? "is" : "are"} allowed`))}.`,
      row: nameOfBudget(over[0][0]),
    };
  }
  // That was about other code.
  if (a.status === "fail" && v && open && open.passed !== v.passed) return null;
  if (a.status === "fail") return { ok: false, ...short(a, s) };
  if (a.action === "final") return { ok: true, text: "Passed. The hidden data agrees with you." };
  // A grade below what the rubric asks for is a grade, too.
  if (a.action === "grade") {
    const p = a.points;
    const low = p && p.got < p.line;
    return {
      ok: true,
      text: low
        ? `Complete, and your own scores come to ${figure(p.got)} of ${figure(p.most)} points. The rubric asks for ${Math.ceil(p.line)}.`
        : `Complete. Every check passes, and your own scores come to ${p ? `${figure(p.got)} of ${figure(p.most)} points` : "a pass"}.`,
    };
  }
  if (a.action === "register")
    return {
      ok: true,
      text: "What you expect is written down. A final score on the hidden data shows whether it holds.",
    };
  // The score on the open data decides nothing, and shows whether a final one is worth it.
  const t = s.decides === "final" ? s.target : undefined;
  const settled = s.passed
    ? " The lab stays passed."
    : s.finals && s.used >= s.finals
      ? " No final score is left to decide about it."
      : "";
  if (t && typeof a.visible === "number" && !reaches(t, a.visible))
    return {
      ok: false,
      text: `${a.action === "submit" ? "It keeps to its budgets and is saved" : "It runs"}, and its score on the open data is ${figure(a.visible)}. A pass needs ${goal(t)} on the hidden data${a.action === "submit" && !settled ? ", so work on it before you use a final score" : ""}.${settled}`,
      row: SCORE,
    };
  if (a.action === "submit")
    return {
      ok: true,
      text:
        s.decides === "final"
          ? `It keeps to its budgets and is saved.${settled || " A final score on the hidden data decides."}`
          : v && h
            ? `Passed: ${count(v.passed)} of ${count(v.passed)} open tests and ${count(h.passed)} of ${count(h.passed)} hidden ones${a.own ? `, and ${count(a.own)} of your own` : ""}.`
            : "Passed.",
    };
  if (t) return { ok: true, text: "It runs. Submit it to have it measured and saved." };
  if (a.checks?.length || s.report)
    return { ok: true, text: "Every check passes. Grade it to have your own scores looked at, too." };
  return { ok: true, text: "All of the open part passes. Submit it to have the hidden part looked at." };
}

/* ── Where it stands ── */

export type Row = {
  name: string;
  value: string;
  of?: string;
  ok?: boolean;
  /** Where it is worked on: a file, or a folder in which none was written yet. */ at?: {
    file: string | null;
    folder?: string;
    says: string;
  };
};
/** Line by line what it is judged by, how far that is, and what has to be reached. `open`: what the desk's own check says now. */
export function rowsOf(d: Pick<Doc, "lab">, s: LabState, open?: Share): Row[] {
  const out: Row[] = [];
  const tried = last(s, "submit", "test");
  const given = last(s, "submit");
  const share = (name: string, c?: Share): Row => ({
    name,
    value: c ? count(c.passed) : "",
    of: c && `of ${count(c.total)}`,
    ok: c && c.passed === c.total,
  });
  if (d.lab?.kind === "build" || d.lab?.kind === "fix") {
    out.push(share(OPEN, open ?? sum(tried?.counts.visible)));
    out.push(share(HIDDEN, sum(given?.counts.heldback)));
  }
  if (s.own) {
    const { need, written, file, folder } = s.own;
    const n = given?.own ?? (written ? null : 0);
    out.push({
      name: OWN,
      value: n === null ? "" : count(n),
      of:
        n === null
          ? `${count(written)} written, ${count(need)} have to count`
          : `of ${count(need)}${written > n ? `, ${count(written)} written` : ""}`,
      // Nothing is wrong with what was not tried.
      ok: given?.own == null ? undefined : given.own >= need,
      at: { file, folder, says: file ? "Go to them" : "Write them" },
    });
  }
  if (d.lab?.kind === "open") {
    const c = last(s, "grade", "test")?.checks;
    out.push(share(CHECKS, c?.length ? { passed: c.filter((x) => x.ok).length, total: c.length } : undefined));
    if (s.report) {
      const { file, items, scored, points, most, line } = s.report;
      out.push({
        name: SCORES,
        value: figure(points),
        of: `of ${figure(most)} points, ${Math.ceil(line)} asked for`,
        ok: (scored === items && points >= line) || undefined,
        at: { file, says: "Go to them" },
      });
    }
  }
  const t = s.target;
  if (t) {
    const score = (name: string, v?: number | null): Row => ({
      name,
      value: typeof v === "number" ? figure(v) : "",
      of: t.threshold === null ? undefined : `has to be ${goal(t)}`,
      ok: typeof v === "number" ? reaches(t, v) : undefined,
    });
    const end = last(s, "final");
    if (d.lab?.kind !== "open") out.push(score(SCORE, tried?.visible), score(FINAL, end?.heldback));
    // Of a report only the score that was foretold is looked at, and it has to lie where that was said.
    else {
      const c = end?.claim;
      const of = c ? `you said ${range(c.low, c.high)}` : "has to lie in the range that you register";
      out.push({ ...score(FINAL, end?.heldback), of, ok: c ? c.inside && c.narrow : undefined });
    }
    for (const g of t.gates) {
      const all = (end?.families ?? []).filter((f) => f.metric === g.metric).map((f) => f.value);
      // At least nothing is no condition. Such a number only stands beside the score, once there is one.
      const free = (g.min ?? 0) <= 0 && g.max == null;
      if (free && !all.length) continue;
      // The one that is furthest from what it has to be stands for all.
      const far = all.toSorted((x, y) => off(g, y) - off(g, x))[0];
      out.push({
        name: worded(g.metric),
        value: far === undefined ? "" : figure(far),
        of: free ? undefined : `has to be ${range(g.min, g.max)}${g.each ? " in every part" : ""}`,
        ok: all.length && !free ? all.every((v) => holds(g, v)) : undefined,
      });
    }
  }
  const spent = given ?? tried;
  for (const [k, most] of Object.entries(s.budgets)) {
    const used = spent?.budgets[k];
    out.push({
      name: nameOfBudget(k),
      value: used === undefined ? "" : amount(k, used),
      of: `at most ${amount(k, most)}`,
      ok: used === undefined ? undefined : used <= most,
    });
  }
  if (s.finals) out.push({ name: "Final scores", value: String(s.used), of: `of ${s.finals} used` });
  // What stands in the way is to be seen in its line, too, when there is no number for it.
  const now = verdict(s);
  if (now && !now.ok && now.short)
    for (const r of out) {
      if (r.name !== now.row) continue;
      const word = /^\D/.test(now.short);
      // "Stopped of 3" is no sentence, and "No score, has to be at least 3" is one.
      const of = word && r.of?.startsWith("of ") ? undefined : r.of;
      Object.assign(r, { value: now.short + (word && of ? "," : ""), of, ok: false });
    }
  return out;
}
const off = (g: Gate, v: number) =>
  Math.max(g.min == null ? -Infinity : g.min - v, g.max == null ? -Infinity : v - g.max);
