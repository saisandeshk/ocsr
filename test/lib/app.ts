// Opens the desk in the application (app/), on a screen that nobody sees. What is inside is reached as in a browser, through its
// debugging port. OCSR_APP names a program that has been built; else it is Electron with the folder as it stands.
import { spawn, type ChildProcess } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { chromium, type Browser, type Frame, type Page } from "playwright-core";
import { APP_ORIGIN } from "../../shared/helper.ts";
import { type Desk, patience, root } from "./desk.ts";
import { scratch } from "./scratch.ts";

const libs = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "tools/libs/usr");
const electron = process.env.OCSR_APP || join(root, "app/node_modules/electron/dist/electron");
const xvfb = [...(process.env.PATH ?? "").split(delimiter), join(libs, "bin")]
  .map((p) => join(p, "Xvfb"))
  .find((p) => existsSync(p));
export const noApp =
  (!existsSync(electron) && "Electron is not here: npm install in app/") ||
  (!process.env.DISPLAY && !xvfb && process.platform === "linux" && "there is no screen, and no Xvfb");

let screen: Promise<string> | undefined;
let server: ChildProcess | undefined;
process.on("exit", () => server?.kill());
/** One for all tests of a file. */
const display = () =>
  (screen ??= new Promise((done, fail) => {
    if (process.env.DISPLAY || process.platform !== "linux") return done(process.env.DISPLAY ?? "");
    const own = xvfb!.startsWith(libs);
    server = spawn(xvfb!, ["-displayfd", "3", "-screen", "0", "1600x900x24", "-nolisten", "tcp"], {
      stdio: ["ignore", "ignore", "ignore", "pipe"],
      env: { ...process.env, ...(own ? { LD_LIBRARY_PATH: join(libs, "lib/x86_64-linux-gnu") } : {}) },
    });
    server.unref();
    (server.stdio[3] as NodeJS.ReadableStream).once("data", (d) => done(":" + String(d).trim()));
    server.once("exit", () => fail(new Error("Xvfb did not start")));
  }));

/** Starts the app beside a desk, and nothing more. `d`: the desk that this laptop knows already; without one it is a new laptop.
 *  `place`: where in the desk; `before`: what has to be on its screen first; `words`: what another program calls it with. */
export async function startApp(
  d: Pick<Desk, "base" | "key"> | null,
  o: {
    args?: string[];
    words?: string[];
    dir?: string;
    env?: Record<string, string>;
    place?: string;
    before?: (display: string) => unknown;
  } = {},
) {
  const dir = o.dir ?? join(scratch("ocsr-app"), "ocsr");
  if (d) {
    mkdirSync(join(dir, "machines"), { recursive: true });
    const port = new URL(d.base).port;
    writeFileSync(join(dir, "settings"), "use=here\n");
    writeFileSync(join(dir, "machines/here"), `to=here\nport=${port}\nlocal=${port}\nkey=${d.key}\n`);
  }
  if (o.place) writeFileSync(join(dir, "app.json"), JSON.stringify({ place: o.place }));
  const on = await display();
  await o.before?.(on);
  const env = { ...process.env, ...o.env, DISPLAY: on, OCSR_LAPTOP: dir, OCSR_FETCH: "never" };
  const args = [
    "--no-sandbox", // this machine may forbid it to programs that are not installed
    "--host-resolver-rules=MAP *.test 127.0.0.1",
    ...(o.args ?? []),
    ...(process.env.OCSR_APP ? [] : [join(root, "app")]),
    ...(o.words ?? []),
  ];
  const p = spawn(electron, args, { env, stdio: ["ignore", "pipe", "pipe"] });
  return {
    p,
    dir,
    display: on,
    env,
    close: async () => {
      if (p.exitCode !== null || p.signalCode) return;
      const gone = new Promise((done) => p.once("exit", done));
      p.kill();
      await gone;
    },
  };
}
/** The same, with what is inside in reach. */
export async function openInApp(d: Pick<Desk, "base" | "key"> | null, o: Parameters<typeof startApp>[1] = {}) {
  const { p, dir, env, close } = await startApp(d, { ...o, args: ["--remote-debugging-port=0", ...(o.args ?? [])] });
  const log: string[] = [];
  let at = "";
  for (const s of [p.stdout!, p.stderr!])
    s.on("data", (b) => {
      log.push(String(b));
      at ||= /DevTools listening on (ws:\S+)/.exec(String(b))?.[1] ?? "";
    });
  const until = async <T>(f: () => T | Promise<T>, what: string, ms = 10_000 * patience): Promise<NonNullable<T>> => {
    for (const end = Date.now() + ms; ;) {
      const v = await Promise.resolve()
        .then(f)
        .catch(() => null);
      if (v) return v as NonNullable<T>;
      if (Date.now() > end) throw new Error(`Waited in vain for ${what}\n${log.join("").slice(-2000)}`);
      await new Promise((r) => setTimeout(r, 40));
    }
  };
  await until(() => at, "the app to start");
  const browser: Browser = await chromium.connectOverCDP(at);
  const errors: string[] = [];
  const page: Page = await until(
    () =>
      browser
        .contexts()
        .flatMap((c) => c.pages())
        .find((x) => x.url().startsWith(APP_ORIGIN)),
    "the window",
  );
  page.setDefaultTimeout(10_000 * patience);
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on(
    "console",
    (m) => m.type() === "error" && !m.text().startsWith("Blocked autofocusing") && errors.push(m.text()),
  );
  const app = () =>
    page
      .frames()
      .find((f) => f.parentFrame() === page.mainFrame() && f.url().startsWith(d?.base ?? "http://127.0.0.1")) as Frame;
  return {
    p,
    /** Starts it once more, as an icon or a link does. */
    again: async (...words: string[]) => {
      const args = ["--no-sandbox", ...(process.env.OCSR_APP ? [] : [join(root, "app")]), ...words];
      const second = spawn(electron, args, { env, stdio: "ignore" });
      await new Promise((done) => second.once("exit", done));
    },
    dir,
    browser,
    page,
    errors,
    log,
    app,
    until,
    /** The page of a site whose address contains `part`. */
    site: (part: string) =>
      until(
        () =>
          browser
            .contexts()
            .flatMap((c) => c.pages())
            .find((x) => x !== page && x.url().includes(part)),
        "a site at " + part,
      ),
    ready: () => until(() => app()?.$("header"), "the desk", 15_000 * patience),
    close: async () => {
      await browser.close().catch(() => {});
      await close();
    },
  };
}
