// Opens the desk the way the laptop does: Brave, with the helper loaded and its own page in the window.
import { cpSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type RequestListener } from "node:http";
import { join } from "node:path";
import { chromium, type Frame } from "playwright-core";
import { HELPER_ORIGIN } from "../../shared/helper.ts";
import { findBrowser, ours, patience, root, type Desk } from "./desk.ts";
import { scratch } from "./scratch.ts";

export async function openHelped(
  d: Pick<Desk, "base" | "key">,
  o: { width?: number; height?: number; hash?: string; args?: string[]; change?: (dir: string) => void } = {},
) {
  const dir = scratch("ocsr-helper");
  const ext = join(dir, "helper");
  cpSync(join(root, "helper"), ext, { recursive: true });
  const setup = (c: object, file = "config.json") => writeFileSync(join(ext, file), JSON.stringify(c));
  setup({ origin: d.base, key: d.key });
  o.change?.(ext);
  const context = await chromium.launchPersistentContext(join(dir, "profile"), {
    executablePath: findBrowser(),
    headless: false,
    viewport: { width: o.width || 1536, height: o.height || 864 },
    args: [
      "--headless=new",
      "--no-sandbox",
      "--host-resolver-rules=MAP *.test 127.0.0.1",
      "--disable-features=DisableLoadExtensionCommandLineSwitch",
      `--disable-extensions-except=${ext}`,
      `--load-extension=${ext}`,
      ...(o.args || []),
    ],
  });
  context.setDefaultTimeout(8000 * patience);
  const page = context.pages()[0] || (await context.newPage());
  const errors: string[] = [];
  page.on("pageerror", (e) => ours(e) && errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error" && m.location().url.startsWith(d.base) && !m.text().startsWith("Blocked autofocusing"))
      errors.push(m.text());
  });
  await page.goto(`${HELPER_ORIGIN}/desk.html${o.hash || ""}`);
  const until = async <T>(f: () => T | Promise<T>, what: string, ms = 8000 * patience): Promise<NonNullable<T>> => {
    for (const end = Date.now() + ms; ;) {
      const v = await Promise.resolve()
        .then(f)
        .catch(() => null);
      if (v) return v as NonNullable<T>;
      if (Date.now() > end) {
        // What the window shows says more than that something did not come.
        const now = await app()
          ?.evaluate(() => ({
            address: [...document.querySelectorAll<HTMLInputElement>('input[aria-label="Address"]')].map(
              (x) => x.value,
            ),
            keys: document.activeElement?.outerHTML.slice(0, 120),
          }))
          .catch(() => null);
        throw new Error(`Waited in vain for ${what}\n${JSON.stringify(now)}\n${page.frames().map((f) => f.url().slice(0, 100)).join("\n")}`); // prettier-ignore
      }
      await new Promise((r) => setTimeout(r, 40));
    }
  };
  /** The app's own frame, and the frame showing a site whose address contains `part`. */
  const app = () =>
    page.frames().find((f) => f.parentFrame() === page.mainFrame() && f.url().startsWith(d.base)) as Frame;
  const site = (part: string) =>
    until(
      () =>
        page
          .frames()
          .find((f) => f.parentFrame() === page.mainFrame() && !f.url().startsWith(d.base) && f.url().includes(part)),
      "a site at " + part,
    );
  return {
    context,
    page,
    errors,
    app,
    site,
    until,
    setup /** Playwright tells every frame that it has the focus, and keys then stay with the outer page until something is clicked. */,
    ready: async () => {
      await until(() => app()?.$("header"), "the app", 15000 * patience);
      await app()
        .locator("header")
        .click({ position: { x: 4, y: 40 } });
    },
    close: async () => {
      await context.close();
      rmSync(dir, { recursive: true, force: true });
    },
  };
}
export type Helped = Awaited<ReturnType<typeof openHelped>>;

/** A small website of our own. */
export async function website(handle: RequestListener) {
  const s = createServer(handle);
  await new Promise<void>((done) => s.listen(0, "127.0.0.1", done));
  const port = (s.address() as any).port;
  return {
    port,
    // A name on the web. "localhost" would be the reader's own machine.
    url: `http://town.test:${port}`,
    close: () => {
      s.closeAllConnections();
      s.close();
    },
  };
}
