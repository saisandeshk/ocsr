// The app on a real Windows, as its owner lives with it: the line is pasted, the password typed in the app's own window, a site opens
// beside the code, the connection is lost and comes back, a newer version takes the place of the older one, and uninstalling
// takes everything away. The installers are the ones that have just been built (.github/workflows/windows.yml), an older one and a
// newer one; a small server stands in GitHub's place. What is inside the window is reached through the app's debugging port.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { after, before, test } from "node:test";
import { chromium, type Browser, type Page } from "playwright-core";
import { releases } from "../lib/releases.ts";
import { Console, local, look, picture, place, running, titles, until, wait } from "./lib.ts";

const { OCSR_BUILT_OLD: old = "", OCSR_BUILT_NEW: fresh = "", VERSION = "" } = process.env;
const OLD = "0.9.0";
/** The machine has an address of its own, and its ports are not this laptop's (windows.yml): the desk is there only over SSH. */
const wsl = (...what: string[]) =>
  execFileSync("wsl.exe", ["-d", "Ubuntu-24.04", "-u", "root", "-e", ...what], { encoding: "utf8" });
const TO = `ada@${wsl("hostname", "-I").trim().split(" ")[0]}:2222`;
const programs = join(process.env.LOCALAPPDATA!, "Programs", "ocsr");
const app = join(programs, "ocsr.exe");
const entry = String.raw`HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\io.github.saisandeshk.ocsr`;
const kinds = String.raw`HKCU:\Software\Classes\ocsr`;

let from: Awaited<ReturnType<typeof releases>>;
let ps: Console;
const [was, is] = ["release-old", "release-new"].map((x) => resolve(x));
before(async () => {
  for (const [built, to, version] of [
    [old, was, OLD],
    [fresh, is, VERSION],
  ])
    execFileSync(process.execPath, ["app/release.js", built, to, version], { stdio: "ignore" });
  from = await releases(was);
  // The line, and every app that is opened from here on, look there instead of at GitHub.
  process.env.OCSR_RELEASES = from.url;
  ps = new Console();
});
after(async () => {
  await browser?.close().catch(() => {});
  ps?.shut();
  from?.close();
});

/** The app itself, without the processes that belong to it. */
const open = () => running(`$_.Name -eq 'ocsr.exe' -and $_.CommandLine -notlike '*--type=*'`);
const installed = () => look(`if (Test-Path '${entry}') { (Get-ItemProperty '${entry}').DisplayVersion }`);
const icon = (folder: string) => join(place(folder), "ocsr.lnk");
/** As the X of its window does. */
const close = async () => {
  await browser?.close().catch(() => {});
  browser = undefined;
  look(`Get-Process | Where-Object { $_.Name -eq 'ocsr' } | ForEach-Object { $null = $_.CloseMainWindow() }`);
  await until("the app to end", () => !open().length);
};

let browser: Browser | undefined;
let page: Page;
/** Opens the app so that this test can see into it. */
async function start(...words: string[]) {
  spawn(app, ["--remote-debugging-port=9229", ...words], { detached: true, stdio: "ignore" }).unref();
  browser = await until("the app to start", () => chromium.connectOverCDP("http://127.0.0.1:9229").catch(() => null));
  page = await until("its window", () => pages().find((p) => p.url().startsWith("ocsr://window/")));
}
const pages = () => browser!.contexts().flatMap((c) => c.pages());
const desk = () =>
  page.frames().find((f) => f.parentFrame() === page.mainFrame() && f.url().startsWith("http://127.0.0.1:"));
const ready = () =>
  until(
    "the desk",
    async () =>
      (await desk()
        ?.$("header")
        .catch(() => null)) && desk(),
    120,
  );
/** When a step fails, the picture says more than the words. */
const seen = async <T>(name: string, step: () => Promise<T>) => {
  try {
    return await step();
  } finally {
    picture(name);
  }
};

test("the line is pasted: the app is there, and opens by itself", { timeout: 300_000 }, async (t) => {
  await ps.hears(/PS .*>/);
  const began = Date.now();
  t.diagnostic(await ps.paste("ocsr.ps1", TO, /(opens now|could not be installed)[\s\S]*PS .*>/, 240));
  t.diagnostic(`It took ${Math.round((Date.now() - began) / 1000)} s.`);
  assert.equal(installed(), OLD);
  for (const folder of ["Programs", "Desktop"]) assert.ok(existsSync(icon(folder)), folder);
  assert.deepEqual(
    readdirSync(tmpdir()).filter((f) => /ocsr-setup/.test(f)),
    [],
    "the installer is gone",
  );
  await seen("app-1-first-window", () => until("the window", () => /^ocsr: .+/m.test(titles())));
  assert.equal(open().length, 1);
  assert.ok(!existsSync(join(local, "machines")), "nothing is written down before the machine has said yes");
});

test("the password is typed in its own window, and the desk is there", { timeout: 240_000 }, async () => {
  await close();
  await start("--", "ocsr://add?to=" + encodeURIComponent(TO));
  const word = page.locator("input[type=password]:visible"),
    yes = page.locator("button.go:visible");
  await seen("app-2-asks", () =>
    until("the question for the password", async () => {
      if (await word.count()) return true;
      if (await yes.count()) await yes.first().click(); // is this your machine?
      return false;
    }),
  );
  await word.fill("open sesame");
  await word.press("Enter");
  await seen("app-3-desk", () => ready());
  assert.equal(readdirSync(join(local, "machines")).length, 1);
});

test("a website opens beside the code, as a page of its own", { timeout: 120_000 }, async () => {
  const d = await ready();
  await seen("app-4-site", async () => {
    await d.getByRole("button", { name: "Linked lists" }).first().click();
    const site = await until("the site", () => pages().find((p) => /wikipedia\.org\/wiki\/Linked_list/.test(p.url())));
    await until("its text", () =>
      site.evaluate(() => document.body.innerText.includes("linked list")).catch(() => false),
    );
    assert.equal(await site.evaluate(() => window.top === window), true);
    await wait(3000);
  });
});

test("a second paste and the icon only bring the open window to the front", { timeout: 180_000 }, async () => {
  const [one] = open();
  const lies = () =>
    look(
      `$w = Add-Type -PassThru -Name W -Namespace Real -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr w, int how); [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr w);'; $w::IsIconic((Get-Process -Id ${one}).MainWindowHandle)`,
    ) === "True";
  look(
    `$w = Add-Type -PassThru -Name W -Namespace Real -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr w, int how);'; $null = $w::ShowWindow((Get-Process -Id ${one}).MainWindowHandle, 6)`,
  );
  await until("the window to lie in the taskbar", lies);
  from.asked.length = 0;
  await ps.paste("ocsr.ps1", TO, /opens now[\s\S]*PS .*>/);
  await until("the window to come back", () => !lies());
  assert.ok(!from.asked.some((a) => a.path.endsWith(".exe")), "nothing is fetched again");
  look(`Invoke-Item '${icon("Desktop")}'`);
  await wait(4000);
  assert.deepEqual(open(), [one], "it is one app, however often it is opened");
  assert.equal(readdirSync(join(local, "machines")).length, 1);
});

test("a lost connection comes back by itself", { timeout: 180_000 }, async () => {
  const there = async () =>
    (await desk()
      ?.evaluate(async () => (await fetch("/health", { signal: AbortSignal.timeout(2000) })).ok)
      .catch(() => false)) ?? false;
  await until("the desk to answer", there);
  const machine = (what: string) => wsl("bash", "-c", what);
  machine("systemctl stop ssh; pkill -x sshd; pkill -f '^sshd'; true");
  try {
    await seen("app-5-lost", () => until("it to notice", async () => !(await there()), 90));
  } finally {
    machine("systemctl start ssh");
  }
  await seen("app-6-back", () => until("the desk to answer again", there, 90));
});

test("a newer version is fetched while one works, and is there the next time", { timeout: 300_000 }, async () => {
  from.state.dir = is;
  const d = await ready();
  await seen("app-7-ready", () => d.getByRole("button", { name: "Restart the app" }).waitFor({ timeout: 120_000 }));
  assert.equal(installed(), OLD, "nothing changes while it is open");
  await close();
  await until("the newer version", () => installed() === VERSION, 120);
  await until("the installer to end", () => !running(`$_.Name -like 'ocsr-setup*'`).length);
  look(`Invoke-Item '${icon("Desktop")}'`);
  await seen("app-8-newer", () => until("the window", () => /^ocsr: .+/m.test(titles())));
  await close();
  // Nobody is asked for a password again.
  await start();
  await ready();
  assert.equal(await page.evaluate(() => (window as any).shell.about.version), VERSION);
  await until("nothing of the update to be left", () => !existsSync(join(local, "updates")));
});

/** What Windows runs for "Uninstall" in its settings, without the window that shows how far it is. */
const uninstall = async () => {
  look(`cmd /c (Get-ItemProperty '${entry}').QuietUninstallString`);
  await until("the app to be gone", () => !existsSync(app) && !installed());
};
const nothing = async () => {
  await until("its folder to be gone", () => !existsSync(programs) && !existsSync(local));
  for (const folder of ["Programs", "Desktop"]) assert.ok(!existsSync(icon(folder)), folder);
  assert.equal(look(`Test-Path '${kinds}'`), "False", "links that begin with ocsr:");
  for (const base of [process.env.LOCALAPPDATA!, process.env.APPDATA!])
    assert.deepEqual(
      readdirSync(base).filter((f) => /ocsr/i.test(f)),
      [],
    );
};
test("nothing is left after uninstalling", { timeout: 120_000 }, async () => {
  await close();
  await uninstall();
  await nothing();
});

test("without the line: the installer is opened, and the app asks for the machine", { timeout: 180_000 }, async () => {
  spawn(join(is, "ocsr-setup.exe"), { detached: true, stdio: "ignore" }).unref();
  await wait(3000);
  picture("app-9-installer");
  await until("the app", () => /^ocsr: .+/m.test(titles()), 120);
  await wait(3000);
  picture("app-10-asks-where");
  assert.equal(installed(), VERSION);
  // It is taken off while it is open.
  await uninstall();
  await nothing();
  assert.deepEqual(open(), []);
});
