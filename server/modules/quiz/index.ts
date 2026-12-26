// "Quiz me": a few questions about whatever one has just read or watched. They are written one after the other, so that the first is there
// while the others are still being thought up. What was answered goes to Review, sooner when it was missed, with the way back to its place.
//   GET    /api/quiz/:workspace              what was asked here, a line for each
//   POST   /api/quiz/:workspace              { about, text }: begins one, and answers before the first question is there
//   GET    /api/quiz/:workspace/:id          as far as it is written; `quiz` tells the windows when there is more
//   POST   /api/quiz/:workspace/:id/more     further questions about the same
//   POST   /api/quiz/:workspace/:id/:n       { answer }: what was right in it, and what is missing
//   DELETE /api/quiz/:workspace/:id
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { sameOutput, type About, type Item, type Quiz, type QuizLine, type Verdict } from "../../../shared/quiz.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Mind } from "../../mind.ts";
import { wipe } from "../../plain.ts";
import type { Pythons } from "../../python.ts";
import type { Learn } from "../learn/index.ts";
import { launch } from "../run/guard.ts";
import { ASKS, READS } from "./words.ts";

const MOST = 60_000; // signs of material
const FEW = 4;
const box = join(import.meta.dirname, "../practice/box.py");

/** A question as it was written, if it is one. Nothing is mended: whoever cannot write four options has not thought about them. */
export function question(line: string): Item | null {
  let m: any;
  try {
    m = JSON.parse(line.trim().replace(/,$/, ""));
  } catch {
    return null;
  }
  const s = (x: unknown, most: number) => (typeof x === "string" && x.trim() ? x.trim().slice(0, most) : undefined);
  const q = s(m?.q, 1200);
  const a = s(m?.a, 1500);
  if (!q || !a) return null;
  const where = s(m.where, 40)?.replace(/^\[|\]$/g, "");
  const base = { q, a, ...(where ? { where } : {}) };
  if (m.kind === "say") return { kind: "say", ...base };
  if (m.kind === "pick") {
    const options = Array.isArray(m.options) ? m.options.map((o: unknown) => s(o, 400)) : [];
    if (options.length !== 4 || options.some((o: unknown) => !o) || new Set(options).size < 4) return null;
    return Number.isInteger(m.right) && m.right >= 0 && m.right < 4
      ? { kind: "pick", ...base, options, right: m.right }
      : null;
  }
  const code = s(m.code, 2000);
  return m.kind === "predict" && code && m.lang === "python"
    ? { kind: "predict", ...base, code, lang: "python" }
    : null;
}
/** What was said about an answer, if that can be read. */
export function verdict(text: string): { verdict: Verdict; have: string; missing: string } | null {
  try {
    const m = JSON.parse(/\{[\s\S]*\}/.exec(text)![0]);
    if (!["right", "partly", "missed"].includes(m.verdict)) return null;
    const s = (x: unknown) => (typeof x === "string" ? x.trim().slice(0, 800) : "");
    return { verdict: m.verdict, have: s(m.have), missing: s(m.missing) };
  } catch {
    return null;
  }
}
/** A long text made shorter: stretches of it, spread evenly from its beginning to its end. A whole lecture is asked about as a whole. */
export function thin(text: string, most = MOST) {
  if (text.length <= most) return text;
  const lines = text.split("\n");
  // Some eight passages of a page each say more than every fourth sentence.
  const parts = Math.max(4, Math.min(12, Math.round(most / 5000)));
  const each = Math.floor(most / parts) - 8;
  const out: string[] = [];
  for (let k = 0; k < parts; k++) {
    // The last one is taken from its end, so that the end is there.
    const from = Math.floor((lines.length * k) / parts);
    const to = Math.floor((lines.length * (k + 1)) / parts);
    const block = lines.slice(from, to);
    let size = block.reduce((s, x) => s + x.length + 1, 0);
    let [first, end] = [0, block.length];
    while (end - first > 1 && size > each) size -= block[k === parts - 1 ? first++ : --end].length + 1;
    out.push(block.slice(first, end).join("\n").slice(0, each));
  }
  return out.join("\n[…]\n");
}
const quote = (s: string) => s.replace(/["<>\n]/g, " ").slice(0, 200);

export default function (app: App) {
  const db = app.store.db;
  db.exec(
    "create table if not exists quizzes (id text primary key, workspace text not null, made integer not null, about text not null, items text not null, text text not null, error text) without rowid; create index if not exists quizzes_there on quizzes (workspace, made)",
  );
  const mind = app.use<Mind>("mind");
  /** What it is about, word for word: an exercise can be made of the same. */
  app.offer("quiz", {
    text: (id: string) => db.prepare("select text from quizzes where id=?").get(id)?.text as string,
  });
  /** Those that are being written now. */
  const making = new Map<string, AbortController>();
  app.onClose(() => making.forEach((m) => m.abort()));

  const row = (workspace: string, id: string) => {
    const r = db.prepare("select * from quizzes where workspace=? and id=?").get(workspace, id) as any;
    if (!r) throw new Fail(404, "These questions are gone.");
    return r;
  };
  const read = (r: any): Quiz => ({
    id: r.id,
    workspace: r.workspace,
    made: r.made,
    about: JSON.parse(r.about),
    items: JSON.parse(r.items),
    making: making.has(r.id),
    ...(r.error ? { error: r.error } : {}),
  });
  const keep = (q: Pick<Quiz, "id" | "items" | "error">) => {
    db.prepare("update quizzes set items=?, error=? where id=?").run(JSON.stringify(q.items), q.error ?? null, q.id);
    app.emit("quiz", { id: q.id });
  };
  /** One change after the other: questions arrive while the first is being answered. */
  const change = (workspace: string, id: string, f: (items: Item[]) => void, error?: string) => {
    const q = read(row(workspace, id));
    f(q.items);
    keep({ ...q, error });
  };

  /** What a little program really prints. Nothing when it may not run, fails, or says too much for a question. */
  async function printed(code: string) {
    const dir = mkdtempSync(join(tmpdir(), "ocsr-quiz-"));
    try {
      const { python } = await app.use<Pythons>("pythons").pick(dir, /\bnumpy\b/.test(code) ? ["numpy"] : []);
      const l = await launch(python, ["-I", box], { dir, stdin: code });
      const said = await new Promise<{ out: string; code: number | null }>((done) => {
        const p = spawn(l.file, l.args, { cwd: dir, env: l.env, stdio: ["ignore", "pipe", "ignore"], detached: true });
        let out = "";
        const late = setTimeout(() => p.kill("SIGTERM"), 8000);
        p.stdout.setEncoding("utf8").on("data", (d) => out.length < 4000 && (out += d));
        p.on("error", () => done({ out: "", code: -1 }));
        p.on("close", (code) => {
          clearTimeout(late);
          done({ out, code: l.report()?.code ?? code });
        });
      });
      const out = said.out.trimEnd();
      return said.code === 0 && out && out.split("\n").length <= 6 && out.length < 500 ? out : null;
    } finally {
      wipe(dir);
    }
  }

  function write(workspace: string, id: string, n = FEW) {
    const r = row(workspace, id);
    const about: About = JSON.parse(r.about);
    const had: Item[] = JSON.parse(r.items);
    const stop = new AbortController();
    making.set(id, stop);
    const text = [
      `<material title="${quote(about.title)}" from="${quote(about.of)}">\n${r.text}\n</material>`,
      had.length && `They were asked already, so ask about something else:\n${had.map((i) => "- " + i.q).join("\n")}`,
      `Write ${n} questions.`,
    ];
    let rest = "";
    let left = n + 1; // one more than asked for is no harm
    let got = 0;
    /** In their order, though a program has to be run first. */
    let line = Promise.resolve();
    const take = (l: string) => {
      const item = l.trim() && left > 0 ? question(l) : null;
      if (!item) return;
      left--;
      line = line.then(async () => {
        if (item.kind === "predict") {
          const out = await printed(item.code!).catch(() => null);
          if (!out) return;
          item.out = out;
        }
        got++;
        if (!stop.signal.aborted) change(workspace, id, (items) => items.push(item));
      });
    };
    void mind
      .think(
        { system: ASKS, text: text.filter(Boolean).join("\n\n"), signal: stop.signal },
        {
          text: (more) => {
            const lines = (rest + more).split("\n");
            rest = lines.pop()!;
            lines.forEach(take);
          },
        },
      )
      .catch((e) => ({ wrong: e.message as string }))
      .then(async ({ wrong }) => {
        take(rest);
        await line;
        making.delete(id);
        if (stop.signal.aborted) return;
        change(workspace, id, () => {}, wrong || (got ? undefined : "No questions came of it. Try a longer stretch."));
      })
      .catch(() => making.delete(id)); // it was thrown away meanwhile
  }

  app.route("GET", "/api/quiz/:workspace", (c): QuizLine[] =>
    (
      db
        .prepare("select * from quizzes where workspace=? order by made desc limit 200")
        .all(c.params.workspace) as any[]
    )
      .map(read)
      .map(({ id, made, about, items }) => ({
        id,
        made,
        about,
        total: items.length,
        done: items.filter((i) => i.verdict).length,
        right: items.filter((i) => i.verdict === "right").length,
      })),
  );
  app.route("POST", "/api/quiz/:workspace", async (c) => {
    const w = app.use("workspaces").get(c.params.workspace);
    const { about, text } = await c.json<{ about: About; text: string }>();
    if (typeof about?.title !== "string" || typeof about.scope !== "string") throw new Fail(400, "About what?");
    if (typeof text !== "string" || text.trim().length < 200)
      throw new Fail(422, "There is too little text here to ask about. Choose a longer stretch.");
    mind.ready();
    // Whoever presses twice before the first question is there gets one quiz, and pays for one.
    const all = db.prepare("select * from quizzes where workspace=?").all(w.id) as any[];
    const same = all.find((r) => making.has(r.id) && JSON.parse(r.about).scope === about.scope);
    if (same) return read(same);
    const id = randomUUID().slice(0, 12);
    db.prepare("insert into quizzes values (?,?,?,?,?,?,?)").run(
      id,
      w.id,
      Date.now(),
      JSON.stringify(about),
      "[]",
      thin(text),
      null,
    );
    write(w.id, id);
    return read(row(w.id, id));
  });
  app.route("GET", "/api/quiz/:workspace/:id", (c) => read(row(c.params.workspace, c.params.id)));
  app.route("POST", "/api/quiz/:workspace/:id/more", (c) => {
    const { workspace, id } = c.params;
    mind.ready();
    if (!making.has(id)) write(workspace, id);
    return read(row(workspace, id));
  });
  app.route("DELETE", "/api/quiz/:workspace/:id", (c) => {
    making.get(c.params.id)?.abort();
    db.prepare("delete from quizzes where workspace=? and id=?").run(c.params.workspace, c.params.id);
    return { ok: true };
  });
  app.route("POST", "/api/quiz/:workspace/:id/:n", async (c) => {
    const { workspace, id } = c.params;
    const n = Number(c.params.n);
    const q = read(row(workspace, id));
    const item = q.items[n];
    if (!item) throw new Fail(404, "There is no such question.");
    const given = String((await c.json()).answer ?? "").slice(0, 4000);
    const none = !given.trim();
    let said: { verdict: Verdict; have: string; missing: string };
    if (none) said = { verdict: "missed", have: "", missing: "" };
    else if (item.kind === "pick")
      said = { verdict: Number(given) === item.right ? "right" : "missed", have: "", missing: "" };
    else if (item.kind === "predict" && sameOutput(given, item.out!))
      said = { verdict: "right", have: "", missing: "" };
    else {
      const good = item.kind === "predict" ? `It prints:\n${item.out}\n${item.a}` : item.a;
      const about = item.kind === "predict" ? `${item.q}\n${item.code}` : item.q;
      const { answer, wrong } = await mind.think({
        system: READS,
        text: `<question>\n${about}\n</question>\n<good>\n${good}\n</good>\n<answer>\n${given}\n</answer>`,
      });
      const v = verdict(answer);
      if (!v) throw new Fail(502, wrong || "The answer could not be read. Try it once more.");
      // What a program prints is no matter of opinion.
      said = item.kind === "predict" && v.verdict === "right" ? { ...v, verdict: "partly" } : v;
    }
    // Into Review: what was missed comes back tomorrow, what was right in some days.
    const learn = app.use<Learn>("learn");
    const card = item.card ?? `own/quiz-${id}-${n}`;
    const code = item.code ? `\n\n\`\`\`python\n${item.code}\n\`\`\`` : "";
    const back = item.kind === "predict" ? `\`\`\`text\n${item.out}\n\`\`\`\n\n${item.a}` : item.a;
    learn.add(card, "", {
      front: item.q + code,
      back: item.kind === "pick" ? `**${item.options![item.right!]}**\n\n${back}` : back,
      about: { ...q.about, ...(item.where ? { where: item.where } : {}), workspace },
    });
    learn.grade(card, said.verdict === "right" ? 3 : said.verdict === "partly" ? 2 : 1);
    app.emit("reviews", learn.summary());
    change(workspace, id, (items) => Object.assign(items[n], { given, ...said, card }));
    return read(row(workspace, id)).items[n];
  });
}
