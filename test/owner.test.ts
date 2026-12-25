// What an owner met in the first week, each thing once.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { App } from "../server/app.ts";
import { Pythons } from "../server/python.ts";
import { scratch } from "./lib/scratch.ts";

const has = (tool: string) => {
  try {
    execFileSync("sh", ["-c", `command -v ${tool}`]);
    return true;
  } catch {
    return false;
  }
};

test("news about something that has a name of its own arrives under the name of the news", () => {
  let join!: (ws: unknown) => void;
  const app = new App({} as any, { socket: (_: string, f: typeof join) => (join = f) } as any, {} as any);
  const heard: any[] = [];
  join({ readyState: 1, on: () => {}, send: (m: string) => heard.push(JSON.parse(m)) });
  app.emit("tool", { name: "rust", phase: "downloading" });
  assert.deepEqual(heard, [{ name: "tool", data: { name: "rust", phase: "downloading" } }]);
});

test("the first Python program runs while numpy and its friends are still on their way", async (t) => {
  if (!has("python3")) return t.skip("no python3");
  const python = execFileSync("sh", ["-c", "command -v python3"], { encoding: "utf8" }).trim();
  let asked = 0;
  const tools = {
    settled: false,
    quickPython: () => python,
    python: () => (asked++, tools.settled ? Promise.resolve("/full/python") : new Promise<string>(() => {})),
  };
  const pythons = new Pythons({
    use: (name: string) => {
      if (name === "tools") return tools;
      throw new Error("not here");
    },
  } as any);
  const dir = scratch("ocsr-first");
  assert.deepEqual(await pythons.pick(dir, ["json"], true), { python, missing: [] });
  assert.equal(asked, 1, "and the packages are asked for all the same");
  const needs = pythons.pick(dir, ["no_such_module_here"], true);
  assert.equal(await Promise.race([needs, new Promise((r) => setTimeout(r, 300, "waits"))]), "waits");
  tools.settled = true;
  assert.equal((await pythons.pick(dir, [], true)).python, "/full/python");
});
