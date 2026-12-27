// The app is made of many parts, and each brings its own keys. Two commands may share one only when it is clear which is meant.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { root } from "./lib/desk.ts";

type Found = {
  id: string;
  key: string;
  /** Wins where the focus is, or gives way to all others. */ here: boolean;
  file: string;
};
const found: Found[] = [];
for (const file of readdirSync(join(root, "client/src"), { recursive: true }) as string[]) {
  if (!/\.(ts|svelte)$/.test(file)) continue;
  const text = readFileSync(join(root, "client/src", file), "utf8");
  const starts = [...text.matchAll(/\{\s*id: "([\w.-]+)",\s*title: /g)];
  starts.forEach((m, i) => {
    const body = text.slice(m.index, starts[i + 1]?.index ?? m.index + 1500);
    const keys = /\bkeys: "([^"]+)"/.exec(body);
    for (const key of keys?.[1].split(" ") ?? [])
      found.push({ id: m[1], key, here: /\bhere: true|\bwhere: "code"|\blast: true/.test(body), file });
  });
}
// Only one of these stands on the reading side at a time.
const reading = new Set(["site", "pdf", "read", "video", "stage"]);
const side = (id: string) => (reading.has(id.split(".")[0]) ? "reading" : id);
// These never apply at the same time: what the first needs excludes the second.
const never = [
  ["debug.stop", "run.stop"],
  ["debug.pause", "source.focus"],
  ["notes.thought", "notes.follow"],
  // On to the next one: of the route, or else of what is in front, or else, with no workspace open, of the last course.
  ["route.on", "read.on", "hunt.on", "courses.on"],
];

test("a key means one thing at a time", () => {
  assert.ok(found.length > 80, `only ${found.length} keys were found, so this test no longer reads the commands`);
  const clashes: string[] = [];
  for (const [key, list] of Map.groupBy(found, (x) => x.key)) {
    const wide = new Map(list.filter((x) => !x.here).map((x) => [side(x.id), x.id]));
    if (wide.size > 1 && !never.some((pair) => [...wide.values()].every((id) => pair.includes(id))))
      clashes.push(`${key}: ${[...wide.values()].join(", ")}`);
  }
  assert.deepEqual(clashes, []);
});
