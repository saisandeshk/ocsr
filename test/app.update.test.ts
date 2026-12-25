// The app as it is built, and how it becomes a newer one. It needs two versions of the AppImage: OCSR_BUILT_OLD and OCSR_BUILT_NEW name
// the folders electron-builder has put them in (.github/workflows/app.yml). On Windows test/windows/app.ts does the same.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { copyFileSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { noApp, openInApp } from "./lib/app.ts";
import { type Desk, patience, root, startDesk } from "./lib/desk.ts";
import { releases } from "./lib/releases.ts";
import { scratch } from "./lib/scratch.ts";

const { OCSR_BUILT_OLD: old = "", OCSR_BUILT_NEW: fresh = "" } = process.env;
const NAME = `ocsr-${process.arch === "arm64" ? "arm64" : "x86_64"}.AppImage`;
const missing = !existsSync(join(old, NAME)) || !existsSync(join(fresh, NAME));
const sum = (f: string) => createHash("sha512").update(readFileSync(f)).digest("hex");

describe("the built app", { skip: noApp || (missing && "two versions of the app are not here") }, () => {
  let d: Desk;
  let from: Awaited<ReturnType<typeof releases>>;
  let h: Awaited<ReturnType<typeof openInApp>>;
  const dir = scratch("ocsr-update");
  const image = join(dir, NAME);
  const [was, is] = [join(old, NAME), join(fresh, NAME)].map((f) => (missing ? "" : sum(f)));
  const about = () => h.page.evaluate(() => (window as any).shell.about.version as string);
  const waiting = () => (existsSync(join(dir, "ocsr/updates")) ? readdirSync(join(dir, "ocsr/updates")) : []);
  const open = async () => {
    h = await openInApp(d, {
      program: image,
      dir: join(dir, "ocsr"),
      env: { OCSR_RELEASES: from.url, HOME: dir, XDG_CONFIG_HOME: join(dir, "config") },
    });
    await h.ready();
  };
  before(async () => {
    d = await startDesk();
    copyFileSync(join(old, NAME), image);
    const to = join(dir, "release");
    execFileSync(process.execPath, [join(root, "app/release.js"), fresh, to, "1.0.7"], { stdio: "ignore" });
    from = await releases(to);
  });
  after(async () => {
    await h?.close();
    from?.close();
    await d?.stop();
  });

  test("without a way to GitHub it opens as ever, and says nothing", { timeout: 60_000 * patience }, async () => {
    from.state.away = true;
    await open();
    assert.equal(await about(), "0.9.0");
    await h.until(() => from.asked.length > 1, "it to look twice");
    assert.equal(await h.app().getByRole("button", { name: "Restart the app" }).count(), 0);
    assert.deepEqual(waiting(), []);
  });
  test("a file that is not the one it should be is never used", { timeout: 60_000 * patience }, async () => {
    const list = join(from.state.dir, "latest.json");
    const good = readFileSync(list, "utf8");
    writeFileSync(list, good.replaceAll(is, was));
    from.asked.length = 0;
    from.state.away = false;
    const whole = () => from.asked.filter((a) => a.path === "/there/" + NAME).length;
    await h.until(() => whole() > 0 && waiting().length === 0, "the file to be thrown away");
    assert.equal(sum(image), was);
    writeFileSync(list, good);
  });
  test(
    "when the line drops it goes on from there, and then the new one is in place",
    {
      timeout: 60_000 * patience,
    },
    async () => {
      await h.close();
      // It may have come already, as soon as the list was good again.
      rmSync(join(dir, "ocsr/updates"), { recursive: true, force: true });
      rmSync(image);
      copyFileSync(join(old, NAME), image);
      from.asked.length = 0;
      from.state.broken = 60_000_000;
      await open();
      // What was on its way when the line dropped may be lost, no more.
      const goesOn = (a: { range?: string }) => Number(/\d+/.exec(a.range ?? "")?.[0]) > 50_000_000;
      await h.until(() => from.asked.some(goesOn), "it to go on", 30_000 * patience);
      const button = h.app().getByRole("button", { name: "Restart the app" });
      await button.waitFor({ timeout: 30_000 * patience });
      assert.equal(sum(image), is);
      assert.equal(await about(), "0.9.0", "the one that is open stays as it is");
      if (process.env.OCSR_PICTURES) await h.page.screenshot({ path: join(process.env.OCSR_PICTURES, "ready.png") });
      await h.close();
      await open();
      assert.equal(await about(), "1.0.7");
      assert.deepEqual(waiting(), [], "nothing is left of the update");
    },
  );
  test("it never does without its sandbox by itself", { timeout: 30_000 * patience }, async () => {
    await h.close();
    // Where the system allows it a sandbox it runs with it, and where not Chromium says so and ends.
    const p = spawn(image, [], {
      env: { ...process.env, DISPLAY: h.display, OCSR_LAPTOP: join(dir, "bare"), OCSR_FETCH: "never" },
      detached: true,
      stdio: ["ignore", "ignore", "pipe"],
    });
    let said = "";
    p.stderr.on("data", (b) => (said += b));
    const lines = () =>
      readdirSync("/proc")
        .filter((n) => /^\d+$/.test(n))
        .map((n) => {
          try {
            return readFileSync(`/proc/${n}/cmdline`, "utf8");
          } catch {
            return "";
          }
        })
        .filter((l) => l.includes(".mount_ocsr"));
    try {
      const seen = await h.until(
        () =>
          /No usable sandbox|Rather than run without sandboxing/.test(said)
            ? "refused"
            : lines().some((l) => l.includes("--type=renderer")) && "runs",
        "it to start or to refuse",
      );
      if (seen === "runs") for (const l of lines()) assert.doesNotMatch(l, /--no-sandbox/);
    } finally {
      try {
        process.kill(-p.pid!);
      } catch {} // it has ended by itself
    }
  });
});
