// The app renews itself, the desk does not, and the page of the app's window comes from the desk. So an app that is out there has to
// open a desk that is newer: at its first start with the page it came with, and at the next with what the desk has sent it.
// OCSR_PAST_APP is the program of the last release (.github/workflows/app.yml).
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { openInApp } from "./lib/app.ts";
import { patience, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
import { town } from "./lib/town.ts";

const past = process.env.OCSR_PAST_APP ?? "";
test(
  "the app that is out there opens this desk, today and tomorrow",
  {
    skip: !past && "no app of the last release is here",
    timeout: 120_000 * patience,
  },
  async () => {
    const d = await startDesk(),
      t = await town(),
      dir = join(scratch("ocsr-app"), "ocsr");
    const ws = (await d.api("POST", "/workspaces", { name: "Reading" })).data.id;
    await d.api("PATCH", "/workspaces/" + ws, {
      sources: [{ id: "one", kind: "site", title: "One", url: t.url + "/" }],
      active: "one",
    });
    try {
      for (const start of ["the first", "the next"]) {
        const h = await openInApp(d, { dir, program: past });
        try {
          await h.ready();
          await h.app().evaluate((id) => void (location.hash = "#/w/" + id), ws);
          const site = await h.site(t.url + "/");
          await h.until(async () => (await site.locator("h1").innerText()) === "First", `a website at ${start} start`);
          // What the desk has sent is put in place at the next start, if this app can carry it.
          if (start === "the first")
            await h.until(() => existsSync(join(dir, "next/version")), "the page of this desk");
          assert.deepEqual(h.errors, [], start);
        } finally {
          await h.close();
        }
      }
      assert.ok(readFileSync(join(dir, "version"), "utf8").trim(), "it was put in place");
    } finally {
      t.close();
      await d.stop();
    }
  },
);
