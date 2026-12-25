// The page of the app's window in a browser, with a stand-in for the app behind it: it says what it is told, and writes down what
// it is asked. So every state of the first screen can be had at once, also those that take a broken machine.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Browser } from "playwright-core";
import type { Adding, Link, Machine, Status } from "../../shared/link.ts";
import { ours, root } from "./desk.ts";

const types: Record<string, string> = {
  html: "text/html",
  js: "text/javascript",
  css: "text/css",
  woff2: "font/woff2",
};
type Said = { [K in keyof Link]: [K, ...Parameters<Link[K]>] }[keyof Link];

export const adding = (a: Partial<Adding> = {}): Adding => ({
  ...{ to: "ada@atlas.cs.example.edu", called: "atlas", near: false, done: [], sets: false, said: [] },
  ...a,
});

export async function firstScreen(
  browser: Browser,
  {
    status = { state: "none" } as Status,
    machines = [] as Machine[],
    light = false,
    width = 1280,
    height = 800,
    scale = 1,
  } = {},
) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
  const errors: string[] = [];
  page.on("pageerror", (e) => ours(e) && errors.push(String(e)));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.route("http://window.test/**", (r) => {
    const name = new URL(r.request().url()).pathname.slice(1),
      file = name === "host.js" ? "app/window/host.js" : "helper/" + name;
    return r.fulfill({ body: readFileSync(join(root, file)), contentType: types[name.split(".").at(-1)!] });
  });
  await page.addInitScript(
    ({ status, machines, light }) => {
      if (light) localStorage.look = JSON.stringify({ dark: false, colors: { bg: "#fafafa", "ink-2": "#33333a" } });
      const said: any[] = [],
        ears: ((s: any) => void)[] = [],
        news: (() => void)[] = [],
        tell =
          (name: string) =>
          (...a: any[]) =>
            void said.push([name, ...a]);
      const w = window as any;
      w.app = {
        ...{ said, status, machines, config: null },
        say(s: any) {
          w.app.status = s;
          ears.forEach((f) => f(s));
          news.forEach((f) => f());
        },
      };
      w.shell = {
        about: { helper: "3.0", version: "1.0.0", platform: "win32", level: 1 },
        known: async () => w.app.config,
        news: async () => w.app.status,
        knock: async () => {
          throw new Error("nobody");
        },
        onNews: (f: any) => news.push(f),
        link: {
          on: (f: any) => ears.push(f),
          status: async () => w.app.status,
          machines: async () => w.app.machines,
          ...Object.fromEntries(["add", "answer", "retry", "anew", "use", "forget"].map((n) => [n, tell(n)])),
        },
        ...Object.fromEntries(
          [
            "onPage",
            "post",
            "onAsked",
            "answer",
            "onView",
            "go",
            "look",
            "mind",
            "app",
            "onDesk",
            "opened",
            "onLogin",
          ].map((n) => [n, tell(n)]),
        ),
      };
      w.app.asked = () => said.filter(([n]) => n in w.shell.link);
    },
    { status, machines, light },
  );
  await page.goto("http://window.test/desk.html");
  await page.addStyleTag({ path: join(root, "app/window/app.css") }); // as app/main.js does
  return {
    page,
    errors,
    say: (s: Status) => page.evaluate((s) => (window as any).app.say(s), s),
    /** What the person has asked of the app since the last time. */
    async asked(): Promise<Said[]> {
      return page.evaluate(() => {
        const all = (window as any).app.asked();
        (window as any).app.said.length = 0;
        return all;
      });
    },
  };
}
