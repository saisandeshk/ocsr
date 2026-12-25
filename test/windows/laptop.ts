// On a real Windows: someone pastes the line, says yes and types a password, opens the icon, loses the connection and
// leaves again. Windows PowerShell 5.1, Windows' own SSH, a real browser; the keyboard is a pseudo console.
// GitHub runs this (.github/workflows/windows.yml). The machine is Ubuntu in WSL (machine.sh), reached over real SSH.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { after, test } from "node:test";
import { spawn } from "@lydell/node-pty";

const from = process.env.FROM!; // https://raw.githubusercontent.com/<owner>/<repo>/<commit>/laptop
const local = join(process.env.LOCALAPPDATA!, "ocsr");
const pictures = resolve("pictures");
mkdirSync(pictures, { recursive: true });

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function until<T>(what: string, ask: () => T, seconds = 60): Promise<NonNullable<T>> {
  for (const end = Date.now() + seconds * 1000; ; await wait(400)) {
    const v = ask();
    if (v) return v;
    if (Date.now() > end) throw new Error(`Waited in vain: ${what}`);
  }
}
/** Runs a piece of PowerShell on the side, to look at the laptop. */
const look = (script: string) =>
  execFileSync("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], {
    encoding: "utf8",
  }).trim();
const picture = (name: string) =>
  look(
    `Add-Type -AssemblyName System.Windows.Forms, System.Drawing; $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $p = New-Object Drawing.Bitmap $b.Width, $b.Height; $g = [Drawing.Graphics]::FromImage($p); $g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size); $p.Save('${join(pictures, name + ".png")}')`,
  );
const running = (match: string) =>
  look(
    `@(Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and ${match} } | ForEach-Object { $_.ProcessId }) -join ' '`,
  ).split(" ").filter(Boolean).map(Number); // prettier-ignore
const keepers = () => running(`$_.Name -eq 'powershell.exe' -and $_.CommandLine -like '*ocsr.ps1* _keep*'`);
const tunnels = () => running(`$_.Name -eq 'ssh.exe' -and $_.CommandLine -like '* -N -L *'`);
const windows = () =>
  running(`$_.CommandLine -like '*--user-data-dir=*ocsr*profile*' -and $_.CommandLine -notlike '*--type=*'`);
const titles = () =>
  look(`(Get-Process | Where-Object { $_.MainWindowTitle } | ForEach-Object { $_.ProcessName + ': ' + $_.MainWindowTitle }) -join "\n"`); // prettier-ignore
const state = () => (existsSync(join(local, "state")) ? readFileSync(join(local, "state"), "utf8").trim() : "");
const close = (pids: number[]) =>
  pids.forEach((p) => look(`Stop-Process -Id ${p} -Force -ErrorAction SilentlyContinue`));
/** Asks the desk through the tunnel, as the window does. */
const desk = async (path: string): Promise<any> => {
  const { origin, key } = JSON.parse(readFileSync(join(local, "helper", "config.json"), "utf8"));
  return (await fetch(origin + path, { headers: { Authorization: "Bearer " + key } })).json();
};
const place = (name: string) => look(`[Environment]::GetFolderPath('${name}')`);

/** Someone at a PowerShell window, as it is on a new laptop: no script files allowed. */
class Console {
  said = "";
  private p = spawn("powershell.exe", ["-NoLogo", "-ExecutionPolicy", "Restricted"], {
    cols: 160,
    rows: 50,
    cwd: process.env.USERPROFILE,
    env: process.env as Record<string, string>,
  });
  constructor() {
    this.p.onData((d) => {
      this.said += d.replace(/\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07/g, "");
    });
  }
  type(text: string) {
    this.p.write(text + "\r");
  }
  async hears(what: RegExp, seconds = 90) {
    try {
      await until(String(what), () => what.test(this.said), seconds);
    } catch (e) {
      picture("console-" + Date.now());
      throw new Error(`${(e as Error).message}\nThe window says:\n${this.said.slice(-3000)}`);
    }
    const heard = this.said;
    this.said = "";
    return heard;
  }
  shut() {
    this.p.kill();
  }
}
const ps = new Console();
after(() => ps.shut());
/** GitHub sometimes answers that it is busy. Then one pastes the line again. */
async function paste(to: string, then: RegExp) {
  for (let left = 4; ; left--) {
    ps.type(`$ocsr='${to}'; irm ${from}/ocsr.ps1 | iex`);
    const heard = await ps.hears(new RegExp(`${then.source}|Error 50[0-9][\\s\\S]*PS .*>`), 120);
    if (then.test(heard) || !left) return heard;
    await wait(5000);
  }
}

test("the line is pasted, and the icon and the window are there", { timeout: 240_000 }, async (t) => {
  await ps.hears(/PS .*>/);
  await paste("ada@127.0.0.1:2222", /continue connecting/);
  ps.type("yes");
  await ps.hears(/password:/);
  ps.type("open sesame");
  t.diagnostic(await ps.hears(/ocsr is ready[\s\S]*PS .*>/, 120));
  for (const folder of ["Programs", "Desktop"]) assert.ok(existsSync(join(place(folder), "ocsr.lnk")), folder);
  await until("the tunnel", () => state().startsWith("up"));
  await until("the window", () => windows().length);
  await wait(15_000);
  t.diagnostic(titles());
  picture("1-first-window");
  assert.match(titles(), /ocsr/i);
});

test("Enter goes on with the last workspace: a website beside the code", { timeout: 90_000 }, async (t) => {
  look(
    `Add-Type -AssemblyName System.Windows.Forms; $w = Get-Process | Where-Object { $_.MainWindowTitle -match 'ocsr' } | Select-Object -First 1; $null = (New-Object -ComObject WScript.Shell).AppActivate($w.Id); Start-Sleep -Milliseconds 500; [Windows.Forms.SendKeys]::SendWait('{ENTER}')`,
  );
  await wait(12_000);
  t.diagnostic(titles());
  picture("2-workspace");
  assert.match(titles(), /Linked lists/);
});

test(
  "working there: find a file, run it, record it, and Ctrl+W closes a tab and not the window",
  { timeout: 150_000 },
  async (t) => {
    /** `codes`: the way a keyboard sends keys. Without, the way touch keyboards and other programs do: they never say where on the keyboard a key is. */
    const press = async (keys: string | number[], then = 1200) => {
      const send =
        typeof keys === "string"
          ? `[Windows.Forms.SendKeys]::SendWait('${keys}')`
          : `$k = Add-Type -PassThru -Name Keys -Namespace Real -MemberDefinition '[DllImport("user32.dll")] public static extern void keybd_event(byte key, byte place, uint how, UIntPtr more); [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint key, uint kind);'; $all = ${keys.join(", ")}; foreach ($x in $all) { $k::keybd_event($x, $k::MapVirtualKey($x, 0), 0, [UIntPtr]::Zero) }; [array]::Reverse($all); foreach ($x in $all) { $k::keybd_event($x, $k::MapVirtualKey($x, 0), 2, [UIntPtr]::Zero) }`;
      look(
        `Add-Type -AssemblyName System.Windows.Forms; $w = Get-Process | Where-Object { $_.MainWindowTitle -match 'Linked lists' } | Select-Object -First 1; $null = (New-Object -ComObject WScript.Shell).AppActivate($w.Id); Start-Sleep -Milliseconds 300; ${send}`,
      );
      await wait(then);
    };
    const [ctrl, enter, w] = [0x11, 0x0d, 0x57];
    const here = async () => (await desk("/api/workspaces")).find((x: { name: string }) => x.name === "Linked lists");
    try {
      await press("^p");
      await press("reverse.c");
      await press("{ENTER}", 6000);
      const { id, file } = await here();
      assert.equal(file, "reverse.c", "the file is open");
      await press([ctrl, enter], 8000);
      const said = (await desk(`/api/run/${id}/said`)).text;
      t.diagnostic(said);
      assert.match(said, /25\s+16\s+9\s+4\s+1/, "it ran");
    } finally {
      picture("3-run");
    }
    await press("^+{ENTER}", 8000);
    await press("{RIGHT}".repeat(14), 1500);
    picture("4-recorded");
    await press([ctrl, w], 3500);
    picture("5-tab-closed");
    t.diagnostic(titles());
    assert.match(titles(), /Linked lists/, "the window is still there");
    assert.notEqual((await here()).file, "reverse.c", "the tab is closed");
  },
);

/** A web server someone writes to see how one works. Its page tells it how long each connection took to come about. */
const server = `#include <arpa/inet.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(void)
{
    struct sockaddr_in at = { .sin_family = AF_INET, .sin_port = htons(8089), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    int s = socket(AF_INET, SOCK_STREAM, 0), on = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (bind(s, (struct sockaddr *)&at, sizeof at) || listen(s, 16)) return 1;
    for (int c; (c = accept(s, 0, 0)) >= 0; close(c)) {
        char said[4096] = "";
        if (read(c, said, sizeof said - 1) <= 0) continue;
        printf("%.*s\\n", (int)strcspn(said, "\\r\\n"), said);
        fflush(stdout);
        dprintf(c, "HTTP/1.1 200 OK\\r\\nContent-Type: text/html\\r\\nConnection: close\\r\\n\\r\\n"
            "<title>Mine</title><h1>Mine</h1><img src=/a><img src=/b><img src=/c><script>addEventListener('load', () => {"
            "const took = (e) => Math.round(e.connectEnd - e.connectStart);"
            "fetch('/told?page=' + took(performance.getEntriesByType('navigation')[0]) + '&rest=' +"
            "performance.getEntriesByType('resource').map(took)) })</script>");
    }
}
`;
test("a web server of one's own opens beside its code", { timeout: 120_000 }, async (t) => {
  const press = async (keys: string, then: number) => {
    look(
      `Add-Type -AssemblyName System.Windows.Forms; $w = Get-Process | Where-Object { $_.MainWindowTitle -match 'Linked lists' } | Select-Object -First 1; $null = (New-Object -ComObject WScript.Shell).AppActivate($w.Id); Start-Sleep -Milliseconds 300; [Windows.Forms.SendKeys]::SendWait('${keys}')`,
    );
    await wait(then);
  };
  const { id } = (await desk("/api/workspaces")).find((x: { name: string }) => x.name === "Linked lists");
  const { origin, key } = JSON.parse(readFileSync(join(local, "helper", "config.json"), "utf8"));
  await fetch(`${origin}/api/workspaces/${id}/file/server.c`, {
    method: "PUT",
    headers: { Authorization: "Bearer " + key },
    body: JSON.stringify({ text: server }),
  });
  try {
    await press("^p", 1200);
    await press("server.c", 1200);
    await press("{ENTER}", 5000);
    await press("^{ENTER}", 7000);
    picture("8-server-offered");
    await press("^k", 1200);
    await press("localhost:8089", 2500);
    await press("{ENTER}", 8000);
    const said = (await desk(`/api/run/${id}/said`)).text;
    t.diagnostic(said);
    assert.match(said, /GET \/told\?page=\d+/, "the page came, and told so");
  } finally {
    picture("9-server-beside");
  }
});

test("the command says how things are, and the icon opens the same desk again", { timeout: 90_000 }, async (t) => {
  ps.type("ocsr status");
  const said = await ps.hears(/Folder[\s\S]*PS .*>/);
  t.diagnostic(said);
  assert.match(said, /Tunnel\s+up/);
  look(`Invoke-Item '${join(place("Desktop"), "ocsr.lnk")}'`);
  await wait(8000);
  picture("6-from-the-icon");
  assert.equal(keepers().length, 1, "one keeper however many windows");
  assert.equal(tunnels().length, 1, "one tunnel however many windows");
});

test("a lost connection comes back by itself", { timeout: 90_000 }, async () => {
  const was = tunnels();
  close(was);
  await until("a new tunnel", () => tunnels().some((p) => !was.includes(p)) && state().startsWith("up"));
});

test("the last window closed, the tunnel goes too", { timeout: 90_000 }, async () => {
  close(windows());
  await until("the keeper to leave", () => !keepers().length && !tunnels().length);
  assert.match(state(), /^off/);
});

test("nothing is left after uninstalling", { timeout: 60_000 }, async (t) => {
  ps.type("ocsr uninstall");
  t.diagnostic(await ps.hears(/off this laptop[\s\S]*PS .*>/));
  assert.ok(!existsSync(local), "the folder");
  for (const folder of ["Programs", "Desktop"]) assert.ok(!existsSync(join(place(folder), "ocsr.lnk")), folder);
});

test("without a second computer: ocsr in WSL opens the same way", { timeout: 180_000 }, async (t) => {
  t.diagnostic(await paste("wsl:Ubuntu-24.04", /ocsr is ready[\s\S]*PS .*>/));
  await until("the desk", () => state().startsWith("up"));
  await until("the window", () => windows().length);
  await wait(10_000);
  picture("10-wsl");
  assert.match(titles(), /ocsr/i);
  close(windows());
});
