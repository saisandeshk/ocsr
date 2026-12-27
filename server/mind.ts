// Whoever thinks along: the `claude` command on this machine, with the plan it is signed in to, or a program of the reader's own
// (`ask.command` in config.json) that reads a text and writes one. It is off until somebody has chosen, gets no tools, sees nothing but the
// text it is given, and keeps nothing. Questions go through it (modules/ask), and so does what is made of something one reads (modules/quiz, modules/made).
import { spawn } from "node:child_process";
import { accessSync, constants, mkdirSync, readdirSync } from "node:fs";
import { basename, delimiter, join } from "node:path";
import type { Answerers, How } from "../shared/ask.ts";
import type { App } from "./app.ts";
import { cache } from "./config.ts";
import { Fail } from "./http.ts";

const MODEL: Record<How, string[]> = {
  quick: ["--model", "haiku"],
  balanced: ["--model", "sonnet", "--effort", "low"],
  thorough: ["--model", "opus", "--effort", "medium"],
};
const LONGEST = 5 * 60_000;

/** The commands this machine has: `claude`, and others of that name for other accounts, such as `claude-work`. */
export function commands(path = process.env.PATH ?? "") {
  const found = new Set<string>();
  for (const dir of path.split(delimiter)) {
    let names: string[];
    try {
      names = readdirSync(dir);
    } catch {
      continue;
    }
    for (const n of names)
      if (/^claude(-[\w.]+)?$/.test(n) && !found.has(n))
        try {
          accessSync(join(dir, n), constants.X_OK);
          found.add(n);
        } catch {}
  }
  return [...found].sort();
}

/** What a program that could not answer said, as a sentence that helps. */
const trouble = (said: string, name: string) =>
  /not logged in|\/login|authentication|invalid api key|oauth/i.test(said)
    ? `${name} is not signed in on this machine. Open a terminal, run ${name} once and sign in.`
    : /limit/i.test(said)
      ? said.replace(/\s+/g, " ").trim().slice(0, 200)
      : `${name} could not answer. ${said.replace(/\s+/g, " ").trim().slice(-300)}`.trim();

export type Thought = {
  /** Who is asked, and how thoroughly. Where it is missing, what the settings say. */ using?: string;
  how?: string;
  /** What it is there for, and the text it gets. */ system: string;
  text: string;
  /** Whoever closes the window, or presses Stop, wants no more of it. */ signal?: AbortSignal;
};
export class Mind {
  private app: App;
  private own: string[] | null;
  private running = new Set<ReturnType<typeof spawn>>();
  constructor(app: App) {
    this.app = app;
    const own = app.config.ask?.command;
    this.own = Array.isArray(own) ? own.map(String) : typeof own === "string" ? own.split(" ") : null;
    app.onClose(() => this.running.forEach((p) => p.kill()));
  }
  get people(): Answerers {
    return { found: commands(), ...(this.own ? { own: basename(this.own[0]) } : {}) };
  }
  /** Who answers this, and how. Refuses when nobody has been chosen. */
  private who(t: Pick<Thought, "using" | "how">) {
    const prefs = this.app.store.get<any>("prefs", "main")?.ask ?? {};
    const using = String(t.using ?? prefs.using ?? "");
    const how = [t.how, prefs.how].find((h): h is How => !!h && Object.hasOwn(MODEL, h)) ?? "balanced";
    const mine = using === "own" && !!this.own;
    if (!mine && !commands().includes(using))
      throw new Fail(409, "Nobody is chosen to answer. Settings, Asking, has the choice.");
    return { using, how, mine };
  }
  /** Says no at once when there is nobody to ask. */
  ready(t: Pick<Thought, "using" | "how"> = {}) {
    this.who(t);
  }
  /** Asks, and hears the answer as it comes. `wrong`: why there is none, or why it broke off, in a sentence. */
  async think(t: Thought, on: { text?: (more: string) => void; thinking?: () => void } = {}) {
    const { using, how, mine } = this.who(t);
    const [command, args] = mine
      ? [this.own![0], this.own!.slice(1)]
      : [
          using,
          // No tools, nothing of the account's own setup, nothing kept: a question goes out and an answer comes back.
          ["-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--tools", ""].concat(
            ["--strict-mcp-config", "--no-session-persistence", "--setting-sources", "", "--system-prompt", t.system],
            MODEL[how],
          ),
        ];
    const cwd = join(cache, "ask");
    mkdirSync(cwd, { recursive: true });
    const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^CLAUDE(CODE$|_CODE_)/.test(k)));
    const p = spawn(command, args, { cwd, env, stdio: ["pipe", "pipe", "pipe"] });
    this.running.add(p);
    let answer = "";
    let wrong = "";
    let rest = "";
    let said = "";
    /** What went wrong where the answer is taken in: the disk is full, say. It ends this answer, and nothing else. */
    let failed: unknown;
    const hear = (f: () => void) => {
      if (failed) return;
      try {
        f();
      } catch (e) {
        failed = e;
        p.kill();
      }
    };
    const more = (text: string) => {
      answer += text;
      on.text?.(text);
    };
    const line = (l: string) => {
      let m: any;
      try {
        m = JSON.parse(l);
      } catch {
        return;
      }
      const d = m.type === "stream_event" ? m.event?.delta : undefined;
      if (d?.type === "text_delta") more(d.text);
      else if (d?.type === "thinking_delta" && !answer) on.thinking?.();
      else if (m.type === "result") {
        if (m.is_error || (m.subtype && m.subtype !== "success")) wrong = trouble(String(m.result ?? said), using);
        // A program that does not stream says it all at the end.
        else if (!answer && m.result) more(String(m.result));
      }
    };
    p.stdout.setEncoding("utf8").on("data", (d: string) =>
      hear(() => {
        if (mine) return more(d);
        const lines = (rest + d).split("\n");
        rest = lines.pop()!;
        lines.forEach(line);
      }),
    );
    p.stderr.setEncoding("utf8").on("data", (d: string) => (said = (said + d).slice(-4000)));
    p.stdin.on("error", () => {});
    p.stdin.end(mine ? `${t.system}\n\n${t.text}` : t.text);
    const stop = () => p.kill();
    t.signal?.addEventListener("abort", stop);
    if (t.signal?.aborted) stop();
    const late = setTimeout(() => {
      wrong = "It took longer than five minutes, so it was stopped.";
      p.kill();
    }, LONGEST);
    await new Promise<void>((done) => {
      p.on("error", (e) => {
        wrong = `${basename(command)} could not be started. ${e.message}`;
        done();
      });
      p.on("close", (code) => {
        if (rest) hear(() => line(rest));
        if (!wrong && !t.signal?.aborted && (code || !answer.trim()))
          wrong = trouble(said || `It ended with status ${code}.`, using);
        done();
      });
    });
    clearTimeout(late);
    t.signal?.removeEventListener("abort", stop);
    this.running.delete(p);
    if (failed) throw failed;
    return { answer: answer.trim(), wrong };
  }
}
export default (app: App) => app.offer("mind", new Mind(app));
