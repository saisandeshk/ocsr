// The line that people paste to get the app. The scripts really run, the Windows one under PowerShell for Linux; a small server stands
// in GitHub's place, and what it offers are scripts that write down how they were started. The real ones: test/app.update.test.ts for
// Linux, test/windows/app.ts for Windows.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, beforeEach, describe, test } from "node:test";
import { root } from "./lib/desk.ts";
import { releases } from "./lib/releases.ts";
import { scratch } from "./lib/scratch.ts";
import { patience, place, pwsh, run, script } from "./lib/setup.ts";

const read = (f: string) => (existsSync(f) ? readFileSync(f, "utf8") : "");
const dir = scratch("ocsr-paste");
const big = "\n# " + "x".repeat(3_000_000); // so that the line can drop in the middle
let from: Awaited<ReturnType<typeof releases>>;
before(async () => {
  const built = join(dir, "built");
  mkdirSync(built);
  // What it installs is a script too.
  const app = `printf '%s\\n' "$@" >"$HOME/opened"; exit $(cat "$HOME/ends" 2>/dev/null || echo 0)`;
  const windows = `echo "$*" >"$HOME/installed"; [ ! -e "$HOME/refuses" ] || exit 2; d="$HOME/.local/share/Programs/ocsr"; mkdir -p "$d"; cat >"$d/ocsr.exe" <<'END'\n#!/bin/bash\n${app}\nEND\nchmod +x "$d/ocsr.exe"; exit`;
  const image = `if [ "$1" = --appimage-extract ]; then mkdir -p "squashfs-root/$(dirname "$2")"; printf '[Desktop Entry]\\nName=ocsr\\nExec=AppRun --what %%U\\nIcon=ocsr-app\\nMimeType=x-scheme-handler/ocsr;\\n' >"squashfs-root/$2"; exit; fi\n${app}`;
  for (const a of ["x64", "arm64"]) script(join(built, `ocsr-setup-${a}.exe`), windows + big);
  for (const a of ["x86_64", "arm64"]) script(join(built, `ocsr-${a}.AppImage`), `${image}\nexit${big}`);
  for (const a of ["amd64", "arm64"]) writeFileSync(join(built, `ocsr-${a}.deb`), "a package" + big);
  const to = join(dir, "release");
  execFileSync(process.execPath, [join(root, "app/release.js"), built, to, "1.0.7"], { stdio: "ignore" });
  from = await releases(to);
});
after(() => from?.close());

/** A laptop as it comes from the shop. */
let n = 0;
const laptop = () => {
  const l = place(join(dir, `Jürgen Ø ${++n}`), "uname id od sha512sum");
  const tmp = join(l.home, "tmp");
  mkdirSync(tmp);
  mkdirSync(join(l.home, ".local/share"), { recursive: true });
  return { ...l, tmp, env: { ...l.env, TMPDIR: tmp, OCSR_RELEASES: from.url }, file: (f: string) => join(l.home, f) };
};
let l: ReturnType<typeof laptop>;
beforeEach(() => {
  l = laptop();
  from.asked.length = 0;
  Object.assign(from.state, { broken: 0, away: false });
});
const fetched = () => from.asked.filter((a) => a.path.startsWith("/there/ocsr-"));
/** Puts one character in the place of another: as long as before, but not the same. */
function damaged(name: string, then: () => Promise<void>) {
  const f = join(from.state.dir, name),
    good = readFileSync(f);
  writeFileSync(f, Buffer.concat([good.subarray(0, -1), Buffer.from("y")]));
  return then().finally(() => writeFileSync(f, good));
}

describe("the line for Windows", { skip: !pwsh && "pwsh is not here", timeout: 120_000 * patience }, () => {
  const setup = () => join(l.tmp, "1.0.7-ocsr-setup.exe");
  const app = () => l.file(".local/share/Programs/ocsr/ocsr.exe");
  /** `runs`: here a file has to be made a program before it can be started. */
  const paste = (o: { runs?: boolean; version?: string; to?: string } = {}) => {
    if (o.runs ?? true) script(setup(), "");
    if (o.runs ?? true) writeFileSync(setup(), "");
    const registry = `function global:Get-ItemProperty { if ("$args" -like '*Uninstall*') { [pscustomobject]@{ DisplayVersion = '${o.version ?? ""}' } } }`;
    return run({ ...l.env, POWERSHELL_TELEMETRY_OPTOUT: "1", DOTNET_SYSTEM_GLOBALIZATION_INVARIANT: "1" }, pwsh, [
      "-NoProfile",
      "-Command",
      `${registry}\n$ocsr='${o.to ?? "you@machine.example.org:2222"}'; Get-Content -Raw '${root}/laptop/ocsr.ps1' | iex; 'still here'`,
    ]);
  };
  const offers = /irm https:\/\/raw\.githubusercontent\.com\/saisandeshk\/ocsr\/main\/laptop\/browser\.ps1 \| iex/;

  test("it fetches the installer, runs it silently, and opens the app with the address", async () => {
    const r = await paste();
    assert.match(r.out, /ocsr is on this laptop and opens now/, r.all);
    assert.match(r.out, /Fetching ocsr, 3 of 3 MB/);
    assert.match(r.out, /still here/, "the window it was pasted in stays open");
    assert.doesNotMatch(r.out, offers);
    assert.equal(read(l.file("installed")).trim(), "/S");
    assert.equal(read(l.file("opened")), "--\nocsr://add?to=you%40machine.example.org%3A2222\n");
    assert.deepEqual(
      readdirSync(l.tmp).filter((f) => f.includes("ocsr")),
      [],
      "the installer is gone",
    );
  });
  test("pasted again it only opens the app, also without a way to GitHub", async () => {
    await paste();
    from.asked.length = 0;
    rmSync(l.file("opened"));
    assert.match((await paste({ version: "1.0.7" })).out, /opens now/);
    assert.equal(fetched().length, 0);
    assert.match(read(l.file("opened")), /ocsr:/);
    rmSync(l.file("opened"));
    from.state.away = true;
    assert.match((await paste({ version: "1.0.3" })).out, /opens now/);
    assert.match(read(l.file("opened")), /ocsr:/);
  });
  test("an older one is replaced", async () => {
    await paste();
    rmSync(l.file("installed"));
    await paste({ version: "1.0.3" });
    assert.equal(read(l.file("installed")).trim(), "/S");
  });
  test("when the line drops it goes on from there", async () => {
    from.state.broken = 2_000_000;
    const r = await paste();
    assert.match(r.out, /opens now/, r.all);
    assert.ok(
      fetched().some((a) => Number(/\d+/.exec(a.range ?? "")?.[0]) > 1_000_000),
      JSON.stringify(fetched()),
    );
  });
  test("a damaged file is not run; the other way is offered", () =>
    damaged("ocsr-setup.exe", async () => {
      const r = await paste();
      assert.match(r.out, /could not be installed\. What arrived is damaged/, r.all);
      assert.match(r.out, offers);
      assert.match(r.out, /\$ocsr='you@machine\.example\.org:2222'/);
      assert.equal(read(l.file("installed")), "");
      assert.ok(!existsSync(setup()));
    }));
  test("what goes wrong is said in a sentence, and the window stays", async () => {
    from.state.away = true;
    let r = await paste();
    assert.match(r.out, /could not be installed\. .*503.*\n.*Brave or Edge[^]*still here/, r.all);
    from.state.away = false;
    rmSync(setup());
    r = await paste({ runs: false });
    assert.match(r.out, /could not be installed\. .*Permission denied/, r.all);
    writeFileSync(l.file("refuses"), "");
    r = await paste();
    assert.match(r.out, /could not be installed\. The installer gave up \(2\)/, r.all);
    rmSync(l.file("refuses"));
    writeFileSync(l.file("ends"), "7");
    r = await paste();
    assert.match(r.out, /It ends as soon as it starts \(7\)/, r.all);
  });
  test("it takes the place of an ocsr that opened in a browser, but not while that is open", async () => {
    const old = l.file(".local/share/ocsr/ocsr.ps1");
    mkdirSync(join(old, ".."));
    writeFileSync(old, "'its window is open'");
    let r = await paste();
    assert.match(r.out, /The ocsr of before is still open\. Close its window, then paste the line again/, r.all);
    assert.equal(read(l.file("installed")), "");
    writeFileSync(old, `Set-Content '${l.file("said")}' "$args"; Remove-Item $PSCommandPath`);
    r = await paste();
    assert.match(r.out, /opens now/, r.all);
    assert.equal(read(l.file("said")).trim(), "uninstall");
    assert.ok(existsSync(app()));
  });
  test("a folder that the app has worked in is the app's, whatever lies in it", async () => {
    const own = l.file(".local/share/ocsr");
    mkdirSync(join(own, "app"), { recursive: true });
    writeFileSync(join(own, "key"), "the way in");
    writeFileSync(join(own, "ocsr.ps1"), `Remove-Item -Recurse '${own}'`);
    assert.match((await paste({ version: "1.0.3" })).out, /opens now/);
    assert.equal(read(l.file("installed")).trim(), "/S");
    assert.equal(read(join(own, "key")), "the way in");
  });
  test("an address stays an address, whatever is in it", async () => {
    await paste({ to: 'a b" --x=1 & calc @ü' });
    assert.equal(read(l.file("opened")), "--\nocsr://add?to=a%20b%22%20--x%3D1%20%26%20calc%20%40%C3%BC\n");
    assert.match((await paste({ to: "" })).out, /opens now/);
    assert.equal(read(l.file("opened")), "--\nocsr://open\n");
  });
});

describe("the line for Linux", { timeout: 60_000 * patience }, () => {
  const share = () => l.file(".local/share/ocsr");
  const menu = () => l.file(".local/share/applications/ocsr.desktop");
  const paste = (to = "you@machine.example.org:2222") =>
    run(l.env, "bash", ["-c", `bash -s add '${to}' <'${root}/laptop/ocsr.sh'`]);
  const offers =
    /curl -fsSL https:\/\/raw\.githubusercontent\.com\/saisandeshk\/ocsr\/main\/laptop\/browser\.sh \| bash -s add you@/;
  /** Whether a program may shut websites in without being installed for everyone. */
  const allows = (yes: boolean) => {
    script(join(l.bin, "unshare"), yes ? "exit 0" : "exit 1");
    script(join(l.bin, "fusermount3"), "");
    script(join(l.bin, "apt-get"), `echo "$*" >"$HOME/apt"; cp "\${@: -1}" "$HOME/package"`);
    script(join(l.bin, "sudo"), `echo asked >"$HOME/sudo"; exec "$@"`);
  };
  const noFuse = !existsSync("/dev/fuse") && "there is no /dev/fuse";

  test("the app is one file, with an entry in the menu that opens it", { skip: noFuse }, async () => {
    allows(true);
    const r = await paste();
    assert.match(r.out, /ocsr is on this laptop and opens now/, r.all);
    assert.equal(r.code, 0);
    const [dashes, link] = read(l.file("opened")).trim().split("\n");
    assert.equal(dashes, "--");
    assert.equal(new URL(link).searchParams.get("to"), "you@machine.example.org:2222");
    assert.deepEqual(readdirSync(share()).sort(), ["ocsr.AppImage", "ocsr.png"]);
    assert.match(read(menu()), new RegExp(`^Exec="${share()}/ocsr.AppImage" -- %u$`, "m"));
    assert.match(read(menu()), new RegExp(`^Icon=${share()}/ocsr.png$`, "m"));
    assert.match(read(menu()), /^MimeType=x-scheme-handler\/ocsr;$/m);
    assert.ok(!existsSync(l.file(".cache/ocsr-setup")), "what it needed on the way is gone");
    assert.equal(read(l.file("sudo")), "");
    from.asked.length = 0;
    await paste();
    assert.equal(fetched().length, 0, "pasted again it only opens");
  });
  test("where only installed programs may shut websites in, it is a package, and sudo is announced", async () => {
    allows(false);
    const r = await paste();
    assert.match(r.out, /so sudo asks for your password on this laptop/, r.all);
    assert.match(read(l.file("apt")), /^install -y \/.*\/ocsr-setup\/1\.0\.7-ocsr-(amd64|arm64)\.deb$/m);
    assert.match(read(l.file("package")), /^a package/);
    assert.ok(!existsSync(share()));
  });
  test("what goes wrong is said in a sentence, with the other way", { skip: noFuse }, async () => {
    allows(true);
    from.state.away = true;
    let r = await paste();
    assert.match(r.out, /could not be installed\. GitHub does not answer/, r.all);
    assert.match(r.out, offers);
    assert.equal(r.code, 1);
    from.state.away = false;
    const name = `ocsr-${process.arch === "arm64" ? "arm64" : "x86_64"}.AppImage`;
    await damaged(name, async () => assert.match((await paste()).out, /What arrived is damaged/));
    assert.ok(!existsSync(join(share(), "ocsr.AppImage")));
    writeFileSync(l.file("ends"), "7");
    r = await paste();
    assert.match(r.out, /It ends as soon as it starts/, r.all);
    allows(false);
    rmSync(share(), { recursive: true });
    rmSync(join(l.bin, "apt-get"));
    assert.match((await paste()).out, /This system lacks what it needs/);
  });
  test(
    "it takes the place of an ocsr that opened in a browser, but not while that is open",
    { skip: noFuse },
    async () => {
      allows(true);
      mkdirSync(share());
      script(join(share(), "ocsr.sh"), "exit 1");
      assert.match((await paste()).out, /The ocsr of before is still open/);
      script(join(share(), "ocsr.sh"), `echo "$*" >"$HOME/said"; rm -rf '${share()}'`);
      assert.match((await paste()).out, /opens now/);
      assert.equal(read(l.file("said")).trim(), "uninstall");
      assert.ok(existsSync(join(share(), "ocsr.AppImage")));
    },
  );
  test("a folder that the app has worked in is the app's, whatever lies in it", async () => {
    mkdirSync(join(share(), "app"), { recursive: true });
    writeFileSync(join(share(), "key"), "the way in");
    script(join(share(), "ocsr.sh"), `rm -rf '${share()}'`);
    for (const yes of noFuse ? [false] : [false, true]) {
      allows(yes);
      await paste();
      assert.equal(read(join(share(), "key")), "the way in");
    }
    assert.match(read(l.file("package")), /^a package/);
  });
});
