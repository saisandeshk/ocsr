// How long the app takes from the click on its icon until a letter that is typed stands in the code: with a real SSH connection over
// lines of every kind (test/lib/line.ts), on the first day and on every other. And what it takes of the laptop's memory.
//
//   npm run build && node test/tools/start.ts [here|campus|home|train …]
//   node test/tools/start.ts --memory          six sites and two videos open, seen for a minute
//
// The first number of a line is with an empty cache, as after the installation, the others after the app was closed and opened again.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { openInApp } from "../lib/app.ts";
import { startDesk } from "../lib/desk.ts";
import { kinds, line } from "../lib/line.ts";
import { machine } from "../lib/machine.ts";
import { scratch } from "../lib/scratch.ts";
import { free } from "../lib/setup.ts";

const words = process.argv.slice(2);
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const d = await startDesk();
const m = await machine({ password: "right" });
await m.down();
m.desk = { port: d.port, key: d.key, asked: [], close: async () => {} } as any;
m.socket = join(d.home, "desk.sock");
Object.assign(m.is, { key: d.key, port: d.port });
m.note();
const way = await line(m.port, "here");
const home = scratch("ocsr-laptop"),
  dir = join(home, "ocsr"),
  env = { HOME: home, SSH_AUTH_SOCK: "" };
mkdirSync(join(home, ".ssh"));
mkdirSync(join(dir, "machines"), { recursive: true });
writeFileSync(join(dir, "machines/atlas"), `key=${d.key}\nlocal=${await free()}\n`);
const ws = (await d.api("POST", "/workspaces", { name: "Start" })).data.id;
await d.api("POST", `/workspaces/${ws}/files`, { do: "write", path: "", files: { "a.c": "int first;\n" } });
await d.api("PATCH", "/workspaces/" + ws, { side: "code", view: "code", ide: { tabs: ["a.c"], active: "a.c" } });

/** The laptop meets the machine, as when the line is pasted. */
async function meet() {
  const a = await openInApp(null, { dir, env, words: [`ocsr://add?to=ada@127.0.0.1:${new URL(way.base).port}`] });
  await a.page.locator("button.go:visible").click();
  await a.page.locator("input[type=password]:visible").fill("right");
  await a.page.keyboard.press("Enter");
  await a.ready();
  await a.app().evaluate((h) => void (location.hash = h), "#/w/" + ws);
  await wait(1500);
  await a.close();
}
async function start() {
  const from = performance.now();
  const past = () => Math.round(performance.now() - from);
  const a = await openInApp(null, { dir, env });
  const window = past();
  await a.until(() => a.app()?.$("header"), "the desk", 60_000);
  const desk = past();
  await a.until(() => a.app().$(".view-line"), "the code", 60_000);
  const code = past();
  // The keyboard is where it was left, and nobody has clicked.
  await a.until(
    async () => {
      await a.page.keyboard.type("x");
      return a.app().evaluate(() => /x/.test(document.querySelector(".view-line")!.textContent!));
    },
    "a letter",
    20_000,
  );
  const letter = past();
  await wait(1500); // what is kept in the cache has to get there
  await a.close();
  await d.api("PUT", `/workspaces/${ws}/file/a.c`, { text: "int first;\n", force: true });
  return { window, desk, code, letter };
}
async function memory() {
  const s = createServer((q, r) => {
    r.setHeader("content-type", "text/html");
    const rows = Array.from({ length: 400 }, (_, i) => `<p>${q.url} ${i} ${"words of a page ".repeat(20)}</p>`);
    r.end(`<!doctype html><title>${q.url}</title><h1>${q.url}</h1>${rows.join("")}`);
  }).listen(0, "127.0.0.1");
  await new Promise((r) => s.once("listening", r));
  const sites = Array.from({ length: 6 }, (_, i) => ({
    ...{ id: "s" + i, kind: "site", title: "Site " + i },
    url: `http://site${i}.test:${(s.address() as AddressInfo).port}/`,
  }));
  const videos = ["aircAruvnKk", "IHZwWFHWa-w"].map((v) => ({
    ...{ id: v, kind: "video", title: v, url: "https://www.youtube.com/watch?v=" + v },
  }));
  const a = await openInApp(null, { dir, env });
  await a.until(() => a.app()?.$("header"), "the desk", 60_000);
  /** Of the app and all its processes. What they share is counted once for each. */
  const sum = () => {
    const all = execFileSync("ps", ["-eo", "pid=,ppid=,args="], { encoding: "utf8" })
      .trim()
      .split("\n")
      .map((l) => /^\s*(\d+)\s+(\d+)\s+(.*)$/.exec(l)!);
    const mine = new Set([a.p.pid!]);
    for (let n = 0; n !== mine.size;) {
      n = mine.size;
      for (const [, pid, parent] of all) if (mine.has(+parent)) mine.add(+pid);
    }
    const parts = [...mine].map((pid) => {
      try {
        const kb = Number(/^Pss:\s+(\d+)/m.exec(readFileSync(`/proc/${pid}/smaps_rollup`, "utf8"))?.[1] ?? 0);
        const what = /--type=(\S+)/.exec(all.find((x) => +x[1] === pid)?.[3] ?? "")?.[1] ?? "main";
        return [what, Math.round(kb / 1024)] as const;
      } catch {
        return ["gone", 0] as const;
      }
    });
    return `${parts.reduce((n, [, mb]) => n + mb, 0)} MB in ${parts.length} processes: ${parts.map((p) => p.join(" ")).join(", ")}`;
  };
  await wait(3000);
  console.log("the code alone:   ", sum());
  await d.api("PATCH", "/workspaces/" + ws, { view: "both", sources: [...sites, ...videos], active: "s0" });
  await a.app().evaluate(() => location.reload());
  await a.until(() => a.app()?.$(".pane [role=tab]"), "the tabs", 30_000);
  for (let i = 0; i < 8; i++) {
    await a.app().locator(".pane [role=tab]").nth(i).click();
    await wait(1500);
  }
  await a.app().locator(".pane [role=tab]").nth(0).click();
  console.log("all of them open: ", sum());
  await wait(60_000);
  console.log("a minute later:   ", sum());
  await a.close();
  s.close();
  s.closeAllConnections();
}

try {
  await meet();
  if (words.includes("--memory")) await memory();
  else
    for (const name of (words.length ? words : ["here", "home", "train"]) as (keyof typeof kinds)[]) {
      way.set(name);
      rmSync(join(dir, "app/Cache"), { recursive: true, force: true });
      rmSync(join(dir, "app/Code Cache"), { recursive: true, force: true });
      for (const n of [1, 2, 3]) {
        const s = await start();
        console.log(
          `${name.padEnd(7)} ${n}  window ${s.window}  desk ${s.desk}  code ${s.code}  letter ${s.letter} ms`,
        );
      }
    }
} finally {
  way.close();
  await m.close();
  await d.stop();
}
process.exit(0);
