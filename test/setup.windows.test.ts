// The scripts people paste. Shell scripts pass ShellCheck; the Windows one passes PSScriptAnalyzer's rules for Windows
// PowerShell 5.1, and really runs here, under PowerShell for Linux, against a real sshd. Only what exists on Windows
// alone is played by stand-ins: the registry finds nothing, and a shortcut is an object that writes down what it was told.
// Tools come from the PATH, or from OCSR_TOOLS, a folder with shellcheck/, pwsh/ and pssa/. What is missing is skipped.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { root } from "./lib/desk.ts";
import { patience, run, script, until, world } from "./lib/setup.ts";

const box = process.env.OCSR_TOOLS || join(homedir(), ".cache/ocsr-work/setup");
const read = (f: string) => readFileSync(f, "utf8");
const tool = (name: string, own: string) => {
  if (existsSync(join(box, own))) return join(box, own);
  try {
    return execFileSync("sh", ["-c", `command -v ${name}`], { encoding: "utf8" }).trim();
  } catch {
    return "";
  }
};
const shellcheck = tool("shellcheck", "shellcheck/shellcheck");
const pwsh = tool("pwsh", "pwsh/pwsh");
const analyzer = join(box, "pssa");
const env = process.env as Record<string, string>;

test("shell scripts pass ShellCheck", { skip: !shellcheck && "shellcheck is not here" }, async () => {
  const r = await run(env, shellcheck, ["-x", "ocsr", "laptop/ocsr.sh"], root);
  assert.equal(r.code, 0, r.all);
});
test("the Windows script is plain ASCII", () => {
  read(join(root, "laptop/ocsr.ps1"))
    .split("\n")
    .forEach((l, i) => assert.doesNotMatch(l, /[^\x20-\x7e]/, `line ${i + 1}`));
});
test(
  "the Windows script passes the analyzer's rules for 5.1 and 7",
  { skip: !(pwsh && existsSync(analyzer)) && "PSScriptAnalyzer is not here" },
  async () => {
    const targets =
      "'win-48_x64_10.0.17763.0_5.1.17763.316_x64_4.0.30319.42000_framework', 'win-4_x64_10.0.18362.0_7.0.0_x64_3.1.2_core'";
    // Short functions called with bare words are this script's style, and it talks to a person at a console: that is what Write-Host is for.
    const r = await run(
      env,
      pwsh,
      [
        "-NoProfile",
        "-Command",
        `$env:PSModulePath = '${analyzer}'; Import-Module PSScriptAnalyzer; Invoke-ScriptAnalyzer -Path '${root}/laptop/ocsr.ps1' -Settings @{ IncludeDefaultRules = $true; ExcludeRules = 'PSAvoidUsingWriteHost', 'PSAvoidUsingPositionalParameters', 'PSUseShouldProcessForStateChangingFunctions'; Rules = @{ PSUseCompatibleSyntax = @{ Enable = $true; TargetVersions = '5.1', '7.0' }; PSUseCompatibleCommands = @{ Enable = $true; TargetProfiles = ${targets} }; PSUseCompatibleTypes = @{ Enable = $true; TargetProfiles = ${targets} } } } | ForEach-Object { "$($_.Line): $($_.RuleName): $($_.Message)" }`,
      ],
      root,
    );
    assert.equal(r.all.trim(), "");
  },
);

describe(
  "a Windows laptop",
  { concurrency: false, timeout: 180_000 * patience, skip: !pwsh && "pwsh is not here" },
  () => {
    let w: Awaited<ReturnType<typeof world>>;
    let share: string;
    let lnk: string;
    let home: string;
    const state = () => {
      try {
        return read(join(share, "state")).trim();
      } catch {
        return "";
      }
    };
    // A name with a space and letters outside ASCII, as many people have.
    before(async () => {
      w = await world();
      home = join(w.dir, "Jürgen Ø");
      share = join(home, ".local/share/ocsr");
      lnk = join(home, "Desktop/ocsr.lnk");
      for (const d of [".local/share", "Desktop", ".config"]) mkdirSync(join(home, d), { recursive: true });
      mkdirSync(join(w.code.here, "helper"), { recursive: true });
      writeFileSync(join(w.code.here, "helper/manifest.json"), '{ "key": "AAAA" }');
      const b = w.laptop.bin;
      for (const t of ["tar", "ssh-keygen"]) symlinkSync(join(b, t), join(b, t + ".exe"));
      script(join(b, "ssh.exe"), `exec ${b}/ssh "$@"`);
      script(join(b, "brave.exe"), `printf '%s\\n' "$@" >"${home}/browser"`);
      await w.machine.ocsr();
      await w.net.up();
    });
    after(async () => {
      await ps("stop");
      await w.close();
    });
    const fakes = `function global:New-Object { if ($args[0] -ne '-ComObject') { return Microsoft.PowerShell.Utility\\New-Object @args }; $l = [pscustomobject]@{ TargetPath = ''; Arguments = ''; IconLocation = ''; WorkingDirectory = ''; Description = ''; WindowStyle = 1; file = '' }; $l | Add-Member ScriptMethod Save { Set-Content -LiteralPath $this.file -Value (ConvertTo-Json $this) }; $s = [pscustomobject]@{ link = $l }; $s | Add-Member ScriptMethod CreateShortcut { $this.link.file = $args[0]; $this.link }; $s | Add-Member ScriptMethod Popup { Set-Content -LiteralPath '${"$HOME"}/popup' -Value $args[0] }; $s }`;
    const start = (command: string) =>
      run(
        { ...w.laptop.env, HOME: home, POWERSHELL_TELEMETRY_OPTOUT: "1", DOTNET_SYSTEM_GLOBALIZATION_INVARIANT: "1" },
        pwsh,
        ["-NoProfile", "-Command", `${fakes.replace("'$HOME/popup'", `'${home}/popup'`)}\n${command}`],
      );
    const ps = (...a: string[]) => start(`& '${share}/ocsr.ps1' ${a.join(" ")}; exit $LASTEXITCODE`);

    test("the pasted line sets everything up, twice over", async () => {
      for (let i = 0; i < 2; i++) {
        const r = await start(
          `$ocsr='${w.laptop.address}'; Get-Content -Raw '${w.code.here}/laptop/ocsr.ps1' | iex; 'still here'`,
        );
        assert.match(r.out, /ocsr is ready/, r.all);
        assert.match(r.out, /still here/, "the window it was pasted in stays open");
      }
      await until("the tunnel", () => state() === "up");
      assert.equal(read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length, 2);
      const s = JSON.parse(read(lnk));
      assert.match(s.Arguments, /-Command "& \(Join-Path \$env:LOCALAPPDATA 'ocsr\\ocsr\.ps1'\) _open"$/);
      assert.doesNotMatch(
        JSON.stringify({ ...s, file: "", TargetPath: "" }),
        /[^\x20-\x7e]/,
        "nothing in the icon depends on the user's name",
      );
      const args = await until(
        "the browser",
        () => existsSync(join(home, "browser")) && read(join(home, "browser")).trim().split("\n"),
      );
      assert.ok(args.includes(`--load-extension=${share}/helper`), args.join("\n"));
      assert.match(args.at(-1)!, /^--app=chrome-extension:\/\/[a-p]{32}\/desk\.html$/);
      const c = JSON.parse(read(join(share, "helper/config.json")));
      assert.equal(
        (await fetch(c.origin + "/api/about", { headers: { Authorization: "Bearer " + c.key } })).status,
        200,
        "the desk answers through the tunnel",
      );
    });
    test("the tunnel comes back, follows a new key, and ends with the window", async () => {
      mkdirSync(join(share, "profile"), { recursive: true });
      const held = spawn("flock", [join(share, "profile/lockfile"), "sleep", "60"]); // what a running browser does to this file
      try {
        await w.net.down();
        await until("the reason", () => /^down .*takes no SSH connections/.test(state()));
        await until("the reason in the window", () => /"state": "down"/.test(read(join(share, "helper/status.json"))));
        await w.net.up();
        await until("the tunnel", () => state() === "up");
        await w.machine.ocsr("key", "new");
        const key = JSON.parse(read(join(w.machine.home, "ocsr/config.json"))).key;
        await until("the new key", () => read(join(share, "helper/config.json")).includes(key), 15_000);
        assert.match((await ps("status")).out, /Tunnel +up/);
      } finally {
        held.kill();
        execFileSync("sh", ["-c", `pkill -f '^sleep 60$' || true`]);
      }
      await ps("stop");
      assert.equal(state().trim(), "off");
      assert.ok(!existsSync(join(share, "keeper")));
    });
    test("it says what is wrong in sentences, in a box when the icon was used", async () => {
      assert.match((await ps("nonsense")).out, /There is no 'nonsense'/);
      assert.match((await ps("use", "elsewhere")).out, /No machine called elsewhere/);
      assert.match((await ps("add", "'-oProxyCommand=x@y'")).out, /is not an address/);
      writeFileSync(join(share, "settings"), read(join(share, "settings")).replace(/use=.*/, "use=gone"));
      await ps("_open");
      assert.match(read(join(home, "popup")), /does not know your machine/);
    });
    test("it leaves nothing behind", async () => {
      const r = await ps("uninstall");
      assert.equal(r.code, 0, r.all);
      assert.ok(!existsSync(share));
      assert.ok(!existsSync(lnk));
      assert.equal(read(join(w.machine.home, ".ssh/authorized_keys")).trim().split("\n").length, 1);
    });
  },
);
