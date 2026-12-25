// The app as it is built: how the line for Linux puts it on a laptop, and how it becomes a newer one. It needs two versions of the
// AppImage: OCSR_BUILT_OLD (0.9.0) and OCSR_BUILT_NEW (VERSION) name the folders electron-builder has put them in, as
// .github/workflows/app.yml does. On Windows test/windows/app.ts does the same.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { openInApp } from "./lib/app.ts";
import { type Desk, patience, root, startDesk } from "./lib/desk.ts";
import { releases } from "./lib/releases.ts";
import { scratch } from "./lib/scratch.ts";
import { run, script } from "./lib/setup.ts";

const { OCSR_BUILT_OLD: old = "", OCSR_BUILT_NEW: fresh = "", VERSION = "1.0.7" } = process.env;
const NAME = `ocsr-${process.arch === "arm64" ? "arm64" : "x86_64"}.AppImage`;
const sum = (f: string) => createHash("sha512").update(readFileSync(f)).digest("hex");
/** What runs out of an AppImage, wherever it was started. */
const running = () =>
  readdirSync("/proc")
    .filter((n) => /^\d+$/.test(n))
    .flatMap((n) => {
      try {
        const line = readFileSync(`/proc/${n}/cmdline`, "utf8");
        return line.includes(".mount_ocsr") ? [{ pid: Number(n), line }] : [];
      } catch {
        return []; // it has just ended
      }
    });

describe("the built app", { skip: !old && "two versions of the app are not here" }, () => {
  let d: Desk;
  let from: Awaited<ReturnType<typeof releases>>;
  let h: Awaited<ReturnType<typeof openInApp>>;
  const dir = scratch("ocsr-update");
  const image = join(dir, NAME);
  const [was, is] = [join(old, NAME), join(fresh, NAME)].map((f) => (old ? sum(f) : ""));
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
    execFileSync(process.execPath, [join(root, "app/release.js"), fresh, to, VERSION], { stdio: "ignore" });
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
      assert.equal(await about(), VERSION);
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
    try {
      const seen = await h.until(
        () =>
          /No usable sandbox|Rather than run without sandboxing/.test(said)
            ? "refused"
            : running().some((p) => p.line.includes("--type=renderer")) && "runs",
        "it to start or to refuse",
      );
      if (seen === "runs") for (const p of running()) assert.doesNotMatch(p.line, /--no-sandbox/);
    } finally {
      try {
        process.kill(-p.pid!);
      } catch {} // it has ended by itself
    }
  });
  test(
    "the line puts it on a laptop: one file, its icon, and an entry in the menu",
    { timeout: 60_000 * patience },
    async () => {
      const [home, bin] = [join(dir, "home"), join(dir, "bin")];
      for (const f of [home, bin]) mkdirSync(f);
      // This system may forbid it. Then the app says so itself when it is opened, and the line passes that on.
      script(join(bin, "unshare"), "exit 0");
      const free = (await run(process.env as Record<string, string>, "unshare", ["-Ur", "true"], dir)).code === 0;
      from.state.broken = 0;
      const r = await run(
        {
          HOME: home,
          PATH: `${bin}:${process.env.PATH}`,
          DISPLAY: h.display,
          OCSR_RELEASES: from.url,
          OCSR_FETCH: "never",
        },
        "bash",
        ["-c", `bash -s add you@machine <'${root}/laptop/ocsr.sh'`],
      );
      try {
        assert.match(r.out, free ? /is on this laptop and opens now/ : /It ends as soon as it starts/, r.all);
        const share = join(home, ".local/share");
        assert.equal(sum(join(share, "ocsr/ocsr.AppImage")), is);
        assert.match(readFileSync(join(share, "ocsr/ocsr.png")).subarray(1, 4).toString(), /PNG/);
        const entry = readFileSync(join(share, "applications/ocsr.desktop"), "utf8");
        assert.match(entry, new RegExp(`^Exec="${share}/ocsr/ocsr.AppImage" -- %u$`, "m"));
        assert.match(entry, /^MimeType=x-scheme-handler\/ocsr;$/m);
        if (free) await h.until(() => running().some((p) => p.line.includes("--type=renderer")), "its window");
      } finally {
        for (const p of running()) process.kill(p.pid);
      }
    },
  );
});
