// Why a lab is not passed yet: every end that the courses' own program knows has a reason in plain words, and a line that it belongs to.
import assert from "node:assert/strict";
import { test } from "node:test";
import { blankLab, type Attempt, type LabState } from "../shared/labs.ts";
import { rowsOf, verdict } from "../client/src/features/labs/says.ts";

const tried = (o: Partial<Attempt>): Attempt => ({
  id: 1,
  action: "submit",
  status: "fail",
  started: "2026-01-02T03:04:05Z",
  seconds: 1,
  visible: null,
  heldback: null,
  counts: {},
  budgets: {},
  failed: [],
  families: [],
  ...o,
});
const lab = (o: Partial<LabState>, ...attempts: Partial<Attempt>[]): LabState => ({
  ...blankLab,
  begun: true,
  ...o,
  attempts: attempts.map(tried),
});
const counts = (passed: number, failed = 0, errored = 0, unloaded?: number) => ({
  passed,
  failed,
  errored,
  skipped: 0,
  ...(unloaded === undefined ? {} : { unloaded }),
});
const lines = (kind: string, s: LabState, open?: { passed: number; total: number }) =>
  rowsOf({ lab: { kind } as any }, s, open).map((r) =>
    [r.name, [r.value, r.of].filter(Boolean).join(" ") || "-", ...(r.ok === undefined ? [] : [r.ok])].join(" | "),
  );
const own = { need: 6, folder: "labs/01C/regression_tests", written: 0, file: null };
const light = { metric: "light", threshold: 0.5, higher: true, families: [], gates: [] };

test("what ends without a judgment says what stopped it, what to do, and stands in its line", () => {
  const budgets = { cpu_seconds: 120, predict_seconds: 5, peak_rss_mb: 2000, params: 1000 };
  const ends: [said: string, text: RegExp, row: string | undefined, short: string | undefined, more?: true][] = [
    ["interrupted before it finished", /stopped before it came to an end/, undefined, undefined],
    [
      "the visible suite went over its 60 s limit and was stopped",
      /open tests were stopped .* 60 seconds.* loop/,
      "Open tests",
      "Stopped",
    ],
    [
      "the heldback suite went over its 1200 s limit and was stopped",
      /hidden tests were stopped .* 1,200 seconds.* larger/,
      "Hidden tests",
      "Stopped",
    ],
    ["the heldback suite ran no tests", /a fault of the lab/, "Hidden tests", "None", true],
    [
      "no regression tests: labs/01C/regression_tests/ does not exist",
      /`labs\/01C\/regression_tests`, is not there\. 6 are needed/,
      "Your own tests",
      "0",
    ],
    [
      "regression run regression-original: the regression-original suite went over its 60 s limit and was stopped",
      /Your own tests did not come to an end/,
      "Your own tests",
      "Not run",
    ],
    [
      "regression run regression-fixed: pytest ended with status 4",
      /could not be run/,
      "Your own tests",
      "Not run",
      true,
    ],
    [
      "fit did not finish: wall-clock limit of 120 s reached",
      /^Training took too long.* It may take 120 s\./,
      "Processor time",
      "Stopped",
    ],
    ["fit did not finish: memory limit: 2100 MB used", /^Training took too much memory.* 2\.0 GB/, "Memory", "Stopped"],
    [
      "fit failed: PermissionError: labkit: connecting to the network is not allowed here",
      /tried to reach the network/,
      "Score on open data",
      "No score",
    ],
    [
      "fit failed: PermissionError: labkit: writing to /x is not allowed here",
      /outside of its own folder.*`ctx\.tmp`/,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "fit failed: ValueError: no lamp.",
      /^Training failed with `ValueError`: no lamp\.$/,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "fit failed: ModuleNotFoundError: No module named 'lamps'",
      /there is no module `lamps`/,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "fit did not finish: the child ended with status -11 and wrote no result",
      /ended in the middle/,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "fit failed: tools/gpu_exec.py not found",
      /machine with the graphics card did not answer/,
      "Score on open data",
      "Not judged",
      true,
    ],
    [
      "loading the saved artifact and predicting failed: KeyError: 'w'",
      /^It trains\. .* failed with `KeyError`: 'w'\.$/,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "family dim: wall-clock limit of 5 s reached",
      /hidden data “dim” took too long.* 5\.0 s/,
      "Prediction",
      "Stopped",
    ],
    [
      "scoring the visible predictions failed: 1 predictions for 2000 inputs",
      /^It gave 1 answer for 2,000 inputs\. Each input needs one/,
      "Score on open data",
      "No score",
    ],
    [
      "scoring family dim failed: 3 predictions for 4 inputs",
      /3 answers for 4 inputs of “dim”/,
      "Score on hidden data",
      "No score",
    ],
    [
      "scoring the visible predictions failed: could not convert",
      /could not be scored: could not convert\./,
      "Score on open data",
      "No score",
      true,
    ],
    [
      "this lab sets a parameter budget, so the predictor needs num_parameters()",
      /Give it a method `num_parameters\(\)`/,
      "Parameters",
      "Not known",
    ],
    [
      "num_parameters() says 1200, but the artifact is only 40 bytes",
      /says 1,200, and what was saved is too small/,
      "Parameters",
      "Not right",
    ],
    ["could not build the visible data: no space", /That is not about your code/, undefined, undefined, true],
  ];
  for (const [said, text, row, short, more] of ends) {
    const s = lab({ said: `error: ${said}\nresult: error`, budgets, own, target: light }, { status: "error" });
    const v = verdict(s)!;
    assert.match(v.text, text, said);
    assert.deepEqual([v.ok, v.row, v.short, v.more || undefined], [false, row, short, more], said);
    if (row) {
      const line = lines(/fit|family|scor|param|predict/.test(said) ? "metric" : "fix", s).find((x) =>
        x.startsWith(row + " |"),
      );
      assert.match(line ?? "", new RegExp(`^${row} \\| ${short}.* \\| false$`), said);
    }
  }
});

test("what is not known keeps its own words, and they are shown", () => {
  const v = verdict(lab({ said: "error: the moon is in the way\n  at night\nresult: error" }, { status: "error" }))!;
  assert.deepEqual([v.text, v.more], ["the moon is in the way", true]);
  assert.deepEqual(
    [verdict(lab({ said: "Something else" }, { status: "error" }))!].map((x) => [x.text, x.more]),
    [["It could not be judged.", true]],
  );
  // A word in the place of a number, with what has to be reached behind it.
  const counted = { visible: counts(3, 1) };
  const failing = (said: string) => lab({ said, target: light }, { status: "error" }, { counts: counted });
  assert.equal(
    lines("metric", failing("error: fit failed: KeyError: 1"))[0],
    "Score on open data | No score, has to be at least 0.5 | false",
  );
  assert.equal(
    lines("fix", failing("error: the visible suite went over its 60 s limit and was stopped"))[0],
    "Open tests | Stopped | false",
  );
  // A kind of failing that no rule here is about.
  assert.equal(verdict(lab({ said: "result: fail" }, {}))!.more, true);
  assert.equal(verdict(lab({})), null, "nothing was done yet");
});

test("what was refused says why, whatever the attempt before it was", () => {
  const refused = (said: string) =>
    verdict(lab({ said, refused: true, finals: 2, used: 2 }, { status: "pass", action: "submit" }))!;
  assert.match(refused("no finals left for 01B: this lab allows 2").text, /^All 2 final scores are used/);
  assert.match(refused("no saved submission to score: run `lab submit 01B` first").text, /Submit it first/);
  assert.match(refused("attempt 3 went over a budget, so it cannot be scored").text, /Make it cheaper/);
  assert.match(refused("the artifact of attempt 3 is missing").text, /Submit it again/);
  assert.match(refused("error: labs/01B does not exist").text, /Put its handout there again/);
  assert.equal(refused("No such thing").more, true);
});

test("tests that fail are told apart from code that cannot be loaded, and hidden ones are only counted", () => {
  const say = (o: Partial<Attempt>) => verdict(lab({}, o))!;
  assert.match(say({ counts: { visible: counts(1, 2) } }).text, /^2 of 3 open tests fail/);
  assert.equal(
    say({ counts: { visible: counts(1, 2), heldback: counts(1, 3) } }).text,
    "2 of 3 open tests fail, and 3 of 4 hidden ones. Begin with the open ones: Check leads to the line.",
  );
  assert.match(say({ counts: { visible: counts(0, 0, 1, 1) } }).text, /cannot load your code/);
  // A labkit that does not count them names them.
  assert.match(
    say({ counts: { visible: counts(0, 0, 1) }, failed: ["collect: test_a.py"] }).text,
    /cannot load your code/,
  );
  assert.match(
    say({ counts: { visible: counts(0, 0, 1) }, failed: ["test_a.py::test_a"] }).text,
    /^1 of 1 open tests fails\. Once it passes/,
  );
  const hidden = say({ counts: { visible: counts(3), heldback: counts(4, 1) } });
  assert.match(hidden.text, /^All open tests pass, and 1 of 5 hidden ones does not/);
  assert.deepEqual([hidden.row, hidden.list], ["Hidden tests", undefined]);
  assert.match(
    say({ counts: { visible: counts(3), heldback: counts(0, 0, 1, 1) } }).text,
    /hidden ones cannot load your code/,
  );
  // The code has changed since, as the desk's own check shows: what was said about it is over.
  const past = lab({}, { counts: { visible: counts(1, 2) } });
  assert.equal(verdict(past, { passed: 3, total: 3 }), null);
  assert.equal(verdict(past, { passed: 1, total: 3 })!.row, "Open tests");
  assert.equal(
    verdict(lab({}, { status: "pass", counts: { visible: counts(3), heldback: counts(1) }, own: 2 }))!.text,
    "Passed: 3 of 3 open tests and 1 of 1 hidden ones, and 2 of your own.",
  );
});

test("one's own tests are counted from the beginning, and each that does not count says why", () => {
  const all = { visible: counts(3), heldback: counts(5) };
  assert.deepEqual(lines("fix", lab({ own })), ["Open tests | -", "Hidden tests | -", "Your own tests | 0 of 6"]);
  assert.equal(lines("fix", lab({ own: { ...own, written: 2 } }))[2], "Your own tests | 2 written, 6 have to count");
  const s = lab(
    { own: { ...own, written: 3 } },
    { counts: all, own: 1, idle: { "test_a.py::test_dim": "passes on the original too" } },
  );
  const v = verdict(s)!;
  assert.match(
    v.text,
    /^All open and hidden tests pass\. What is missing are tests of your own: 6 are needed .* and 1 does\./,
  );
  assert.deepEqual([v.row, v.list], ["Your own tests", ["`test_dim` passes on the original too"]]);
  assert.equal(lines("fix", s)[2], "Your own tests | 1 of 6, 3 written | false");
  // A labkit that gives no reasons.
  assert.match(
    verdict(lab({ own }, { counts: all, own: 0 }))!.text,
    /and there is none yet\. They belong in `labs\/01C/,
  );
  // First things first: a hidden test that fails comes before tests that are missing. The line of each is red.
  const both = lab({ own }, { counts: { visible: counts(3), heldback: counts(4, 1) }, own: 0 });
  assert.equal(verdict(both)!.row, "Hidden tests");
  assert.deepEqual(lines("fix", both), [
    "Open tests | 3 of 3 | true",
    "Hidden tests | 4 of 5 | false",
    "Your own tests | 0 of 6 | false",
  ]);
});

test("a score says what it is, what it has to be, which part is the worst, and what else has to hold", () => {
  const target = { ...light, families: ["dim", "far"], gates: [{ metric: "gap_share", max: 0.1, each: true }] };
  const s = (o: Partial<Attempt>) => lab({ target, decides: "final", finals: 3, used: 1 }, { action: "final", ...o });
  const part = (name: string, metric: string, value: number) => ({ name, metric, value });
  assert.deepEqual(lines("metric", lab({ target, finals: 3 })), [
    "Score on open data | has to be at least 0.5",
    "Score on hidden data | has to be at least 0.5",
    "Gap share | has to be at most 0.1 in every part",
    "Final scores | 0 of 3 used",
  ]);
  // The open score alone: no pass and no fail, and it says what is still asked for.
  const open = (action: "test" | "submit", visible: number) =>
    verdict(lab({ target, decides: "final", finals: 3 }, { action, status: "pass", visible, checks: [] }))!;
  assert.deepEqual(
    [open("test", 0.3), open("submit", 0.3), open("test", 0.6), open("submit", 0.6)].map((v) => [v.ok, v.text]),
    [
      [false, "It runs, and its score on the open data is 0.3. A pass needs at least 0.5 on the hidden data."],
      [
        false,
        "It keeps to its budgets and is saved, and its score on the open data is 0.3. A pass needs at least 0.5 on the hidden data, so work on it before you use a final score.",
      ],
      [true, "It runs. Submit it to have it measured and saved."],
      [true, "It keeps to its budgets and is saved. A final score on the hidden data decides."],
    ],
  );
  const last = (o: Partial<LabState>) =>
    verdict(
      lab({ target, decides: "final", finals: 3, used: 3, ...o }, { action: "submit", status: "pass", visible: 0.6 }),
    )!.text;
  assert.deepEqual(
    [last({}), last({ passed: true })],
    [
      "It keeps to its budgets and is saved. No final score is left to decide about it.",
      "It keeps to its budgets and is saved. The lab stays passed.",
    ],
  );
  const low = s({ heldback: 0.4, families: [part("dim", "light", 0.4), part("far", "light", 0.7)] });
  assert.match(
    verdict(low)!.text,
    /^The score on the hidden data is 0\.4, and it has to be at least 0\.5\. “dim” is the worst part of it, with 0\.4\. .* 2 final scores are left\.$/,
  );
  const gap = s({ heldback: 0.8, families: [part("dim", "gap_share", 0.05), part("far", "gap_share", 0.3)] });
  assert.match(verdict(gap)!.text, /good enough\. Something else is not/);
  assert.deepEqual(
    [verdict(gap)!.row, verdict(gap)!.list],
    ["Gap share", ["Gap share has to be at most 0.1, and is 0.3 in “far”"]],
  );
  assert.equal(lines("metric", gap)[2], "Gap share | 0.3 has to be at most 0.1 in every part | false");
  // A number that only stands beside the score, and is no condition, comes with it.
  const beside = { target: { ...light, gates: [{ metric: "cost", min: 0, each: true }] } };
  assert.equal(lines("metric", lab(beside)).length, 2);
  assert.equal(
    lines(
      "metric",
      lab(beside, { action: "final", status: "pass", heldback: 1, families: [part("dim", "cost", 7)] }),
    )[2],
    "Cost | 7",
  );
  const claim = (inside: boolean) => s({ heldback: 0.8, claim: { low: 0.1, high: 0.9, inside, narrow: false } });
  assert.match(verdict(claim(true))!.text, /wider range than the rubric allows/);
  assert.match(verdict(claim(false))!.text, /^You said it would be between 0\.1 and 0\.9, and it is 0\.8\./);
});

test("what costs too much says how much, and how much it may", () => {
  const s = lab(
    { budgets: { fit_seconds: 3, params: 1000 } },
    { status: "budget", budgets: { fit_seconds: 2, params: 1200 } },
  );
  assert.equal(verdict(s)!.text, "It works, and costs more than it may: parameters 1,200, where 1,000 are allowed.");
  assert.deepEqual(lines("metric", lab({ budgets: { latency_ms: 21300 } })), ["Latency | at most 21,300 ms"]);
  assert.deepEqual(lines("metric", lab({ budgets: { latency_ms: 0.267 } })), ["Latency | at most 0.267 ms"]);
  assert.deepEqual(lines("metric", s), [
    "Training | 2.0 s at most 3.0 s | true",
    "Parameters | 1,200 at most 1,000 | false",
  ]);
});

test("a report says which checks do not pass, and then which scores are missing", () => {
  const report = { file: "labs/01E/scores.toml", items: 3, scored: 1, points: 2, most: 6, line: 4.2 };
  const checks = [
    { name: "a title", ok: true, says: "" },
    { name: "length", ok: false, says: "it has less than six words" },
  ];
  const bad = lab({ report, decides: "grade" }, { action: "grade", checks, problems: ["R1: not scored"] });
  assert.deepEqual(
    [verdict(bad)!.text, verdict(bad)!.list],
    ["1 of 2 checks does not pass:", ["length: it has less than six words"]],
  );
  assert.deepEqual(lines("open", bad), ["Checks | 1 of 2 | false", "Your own scores | 2 of 6 points, 5 asked for"]);
  const fine = checks.map((c) => ({ ...c, ok: true }));
  const scores = lab(
    { report },
    {
      action: "grade",
      checks: fine,
      problems: ["R1: not scored", "R2: no file", "R3: not scored", "R4: no file", "no such point"],
    },
  );
  assert.match(
    verdict(scores)!.text,
    /^Every check passes\. What is missing are your own scores by the rubric, in `labs\/01E\/scores\.toml`:$/,
  );
  const done = (got: number) =>
    verdict(lab({ report }, { action: "grade", status: "pass", checks: fine, points: { got, most: 6, line: 4.2 } }))!;
  assert.equal(done(5).text, "Complete. Every check passes, and your own scores come to 5 of 6 points.");
  assert.equal(done(3).text, "Complete, and your own scores come to 3 of 6 points. The rubric asks for 5.");
  // One whose score on hidden data was foretold. It has no score on open data, and no submit.
  const target = { ...light, threshold: 0 };
  const claim = { low: 0.4, high: 0.6, inside: true, narrow: true };
  const foretold = (...a: Partial<Attempt>[]) => lab({ report, target, finals: 3 }, ...a);
  assert.match(verdict(foretold({ action: "register", status: "pass" }))!.text, /^What you expect is written down/);
  assert.equal(lines("open", foretold())[2], "Score on hidden data | has to lie in the range that you register");
  assert.equal(
    lines("open", foretold({ action: "final", status: "pass", heldback: 0.5, claim }))[2],
    "Score on hidden data | 0.5 you said between 0.4 and 0.6 | true",
  );
  assert.deepEqual(verdict(scores)!.list, ["R1 and R3 have no score yet", "R2 and R4: no file", "no such point"]);
});
