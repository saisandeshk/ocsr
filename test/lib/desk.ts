// Starts a real server on a scratch home and, when asked, a real browser in front of it.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { createServer } from "node:net";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { chromium, type Locator, type Page } from "playwright-core";
import { scratch } from "./scratch.ts";

export const root = resolve(import.meta.dirname, "../..");
/** A port that nobody has just now. */
export const free = () =>
  new Promise<number>((done) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const p = (s.address() as any).port;
      s.close(() => done(p));
    });
  });

/** A browser to test with: OCSR_BROWSER, Brave from the build cache, or Playwright's Chromium. */
export function findBrowser() {
  if (process.env.OCSR_BROWSER) return process.env.OCSR_BROWSER;
  const own = join(homedir(), ".cache/ocsr-work/brave/brave");
  if (existsSync(own)) return own;
  const pw = join(homedir(), ".cache/ms-playwright");
  if (existsSync(pw))
    for (const d of readdirSync(pw).sort().reverse())
      for (const f of ["chrome-linux64/chrome", "chrome-linux/chrome"])
        if (existsSync(join(pw, d, f))) return join(pw, d, f);
  for (const f of ["/usr/bin/chromium", "/usr/bin/google-chrome", "/usr/bin/brave-browser"])
    if (existsSync(f)) return f;
  throw new Error("No browser found. Set OCSR_BROWSER to one.");
}

type Wish = { env?: Record<string, string>; home?: string };
export async function startDesk(o: Wish = {}) {
  for (let n = 1; ; n++) {
    const d = await start(o, await free());
    if (d) return d;
    if (n === 3) throw new Error("Every port that was free is taken a moment later");
  }
}
/** Null: a test beside this one has got the same port meanwhile. */
async function start(o: Wish, port: number) {
  const home = o.home || scratch("ocsr-test");
  let log = "";
  // Tests can be killed too, and then nobody would be left to end their desks.
  const tied = existsSync("/usr/bin/setpriv") ? ["/usr/bin/setpriv", "--pdeathsig", "TERM"] : [];
  const [run, ...args] = [...tied, process.execPath, join(root, "server/main.ts")];
  const p = spawn(run, args, {
    env: {
      ...process.env,
      OCSR_CACHE: process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"),
      OCSR_FETCH: "later",
      HISTFILE: "", // what is typed into a shell here stays out of the history of whoever runs this
      ...o.env,
      OCSR_HOME: home,
      OCSR_PORT: String(port),
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  for (const s of [p.stdout, p.stderr]) s.on("data", (d) => (log += d));
  process.once("exit", () => p.kill());
  const base = `http://127.0.0.1:${port}`;
  const mine = () => {
    try {
      return JSON.parse(readFileSync(join(home, "config.json"), "utf8")).key as string;
    } catch {
      return ""; // not written yet
    }
  };
  let key = "";
  for (let i = 0; ; i++) {
    // The desk of another test could answer here as well. Only ours takes our key.
    key = mine();
    const headers = { Authorization: "Bearer " + key };
    if (key && (await fetch(base + "/api/about", { headers }).catch(() => null))?.ok) break;
    if (p.exitCode !== null && /is in use/.test(log)) return null;
    if (i > 150 || p.exitCode !== null) throw new Error("The server did not start:\n" + log);
    await new Promise((r) => setTimeout(r, 100));
  }
  const api = async (method: string, path: string, body?: unknown) => {
    const r = await fetch(base + "/api" + path, {
      method,
      headers: { Authorization: "Bearer " + key },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const t = await r.text();
    return {
      status: r.status,
      data: (() => {
        try {
          return JSON.parse(t);
        } catch {
          return t;
        }
      })() as any,
    };
  };
  return {
    base,
    key,
    home,
    port,
    pid: p.pid!,
    api,
    log: () => log,
    stop: async () => {
      p.kill();
      await new Promise((r) => (p.exitCode !== null || p.signalCode ? r(0) : p.once("exit", r)));
      if (!o.home) rmSync(home, { recursive: true, force: true });
    },
  };
}
export type Desk = Awaited<ReturnType<typeof startDesk>>;

/** Whether the exercises are here. A desk in a test downloads nothing by itself, so where they are missing it is asked to. */
export async function exercises(d: Desk) {
  const here = (r: { data: any }) => r.data.sources.find((s: { id: string }) => s.id === "oser").here as boolean;
  return here(await d.api("GET", "/content")) || here(await d.api("POST", "/content/refresh"));
}

/** A machine that is shared and slow gets more time before a test gives up on it. */
export const patience = process.env.CI ? 5 : 1;
/** A player from YouTube has errors of its own, which are nobody's here. */
export const ours = (e: Error) => !/\bhttps:\/\/(?!svelte\.dev\/e\/)/.test(e.stack ?? "");

/** Waits for something in the window. When it does not come, says what stands there instead, and leaves a picture. */
export async function shown(page: Page, what: Locator) {
  try {
    await what.waitFor();
  } catch (e) {
    const said = await page
      .evaluate(() => `${document.body.innerText}\nMessages: ${JSON.stringify((window as any).messages)}`)
      .catch(() => "");
    const pictures = process.env.OCSR_PICTURES;
    if (pictures) {
      mkdirSync(pictures, { recursive: true });
      await page.screenshot({ path: join(pictures, `${Date.now()}.png`) }).catch(() => {});
    }
    throw new Error(`${(e as Error).message}\nThe window says:\n${said.replace(/\n+/g, "\n").slice(-1500)}`);
  }
}

/** Opens the built app (run `npm run build` first). `errors` collects page errors and console errors. */
export async function openApp(
  d: Desk,
  o: { width?: number; height?: number; theme?: "dark" | "light"; args?: string[] } = {},
) {
  const browser = await chromium.launch({
    executablePath: findBrowser(),
    headless: false,
    args: ["--headless=new", "--no-sandbox", ...(o.args || [])],
  });
  const context = await browser.newContext({ viewport: { width: o.width || 1536, height: o.height || 864 } });
  const page: Page = await context.newPage();
  const errors: string[] = [];
  page.setDefaultTimeout(30_000);
  page.on("pageerror", (e) => ours(e) && errors.push(String(e)));
  page.on("console", (m) => {
    // The browser says that something could not be loaded, but not what.
    const what = m.text().startsWith("Failed to load") ? " " + m.location().url.replace(/^http:\/\/[^/]+/, "") : "";
    if (m.type() === "error") errors.push(m.text() + what);
  });
  if (o.theme) await d.api("PATCH", "/prefs", { theme: o.theme });
  // Messages leave by themselves. A test that fails wants to know what they said.
  await page.addInitScript(() => {
    const all: string[] = ((window as any).messages = []);
    const look = (l: MutationRecord[]) => {
      for (const m of l)
        for (const n of m.addedNodes) {
          const it = n instanceof Element && (n.matches(".toast") ? n : n.querySelector(".toast"));
          if (it) all.push(it.textContent!.trim());
        }
    };
    new MutationObserver(look).observe(document, { childList: true, subtree: true });
  });
  await page.goto(`${d.base}/?key=${d.key}`);
  await page.waitForSelector("header");
  return {
    browser,
    context,
    page,
    errors,
    /** Goes to another screen, and waits until the page has turned to it. */
    go: async (hash: string) => {
      await page.evaluate(async (h) => {
        location.hash = h;
        await new Promise((r) => setTimeout(r));
      }, hash);
      // While it turns, a picture of the page lies above it and takes the clicks.
      await page.waitForFunction(
        () =>
          !document.querySelector("header .coming") &&
          !document
            .getAnimations()
            .some((m) => (m.effect as KeyframeEffect).pseudoElement?.startsWith("::view-transition")),
      );
    },
  };
}

/** Where something is, once it stands still. The editor draws its lines anew now and then, so that one that was there a moment
 *  ago is another by now; and what is above it may still be getting its height. */
export async function placed(page: Page, what: Locator) {
  let b: Awaited<ReturnType<Locator["boundingBox"]>> = null;
  for (let last = -1; !b || b.y !== last;) {
    last = b?.y ?? -1;
    if (b) await page.waitForTimeout(60);
    await shown(page, what);
    b = await what.boundingBox();
  }
  return b;
}
