// What an owner met in the first week, each thing once.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { search } from "../client/src/features/map/search.ts";
import { App } from "../server/app.ts";
import { said } from "../server/modules/library/download.ts";
import { unended } from "../server/modules/lsp/servers.ts";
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
  assert.deepEqual(await pythons.pick(dir, ["json"], dir, true), { python, missing: [], above: [] });
  assert.equal(asked, 1, "and the packages are asked for all the same");
  const needs = pythons.pick(dir, ["no_such_module_here"], dir, true);
  assert.equal(await Promise.race([needs, new Promise((r) => setTimeout(r, 300, "waits"))]), "waits");
  tools.settled = true;
  assert.equal((await pythons.pick(dir, [], dir, true)).python, "/full/python");
});

test("three letters in the middle of a word do not find a station", () => {
  const atlas = {
    paths: [],
    topics: Object.fromEntries(
      ["Digital Logic Design", "Version Control with Git", "Deep Learning with PyTorch"].map((title, i) => [
        i,
        { id: String(i), title, scope: "", paths: ["x"] },
      ]),
    ),
  } as any;
  assert.deepEqual(
    search(atlas, "git", 5).map((m) => m.title),
    ["Version Control with Git"],
  );
  assert.deepEqual(
    search(atlas, "torch", 5).map((m) => m.title),
    ["Deep Learning with PyTorch"],
  );
});

test("a server that never answered is not a download that broke off", async () => {
  const nobody = Object.assign(new AggregateError([]), { code: "ETIMEDOUT" });
  assert.equal(said(nobody, "https://far.example/a.zip").message, "far.example does not answer.");
  assert.match(said(new Error("short"), "https://far.example/a.zip").message, /^The download stopped/);
});

test("a missing semicolon is missing at the end of its line, not at the word that follows it", () => {
  const text = "int main(void)\n{\n    int a = 1  // one, see http://x\n\n    // and then\n    return a;\n}\n";
  const found = (line: number, character: number, message = "Expected ';' at end of declaration") =>
    unended({ message, range: { start: { line, character } } }, text)?.start;
  assert.deepEqual(found(5, 4), { line: 2, character: 13 });
  assert.equal(found(5, 11), undefined, "it is on the line itself");
  assert.equal(found(5, 4, "Expected expression"), undefined);
});

test("the map finds a language by its whole name first, however short that is", () => {
  const station = (id: string, title: string) => ({ id, title, scope: "", paths: ["core"] });
  const atlas = {
    paths: [{ id: "core", name: "Core Computer Science", short: "Core CS", tagline: "" }],
    topics: [station("causal", "Causal Inference"), station("c", "Programming II: C"), station("cpp", "Modern C++")],
  };
  const first = (q: string) => search(atlas as any, q, 8)[0].title;
  assert.equal(first("C"), "Programming II: C");
  assert.equal(first("c++"), "Modern C++");
  assert.equal(first("caus"), "Causal Inference");
});
