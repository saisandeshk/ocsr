// The second way on a real Windows, for a laptop that refuses the app: someone pastes the line, says yes and types a password, opens the
// icon, loses the connection and leaves again. Windows PowerShell 5.1, Windows' own SSH, a real browser.
// GitHub runs this (.github/workflows/windows.yml).
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { after, test } from "node:test";
import { Console, local, look, picture, place, running, titles, until, wait } from "./lib.ts";

const keepers = () => running(`$_.Name -eq 'powershell.exe' -and $_.CommandLine -like '*ocsr.ps1* _keep*'`);
const tunnels = () => running(`$_.Name -eq 'ssh.exe' -and $_.CommandLine -like '* -N -L *'`);
const windows = () =>
  running(`$_.CommandLine -like '*--user-data-dir=*ocsr*profile*' -and $_.CommandLine -notlike '*--type=*'`);
const state = () => (existsSync(join(local, "state")) ? readFileSync(join(local, "state"), "utf8").trim() : "");
const close = (pids: number[]) =>
  pids.forEach((p) => look(`Stop-Process -Id ${p} -Force -ErrorAction SilentlyContinue`));
/** Asks the desk through the tunnel, as the window does. */
const desk = async (path: string): Promise<any> => {
  const { origin, key } = JSON.parse(readFileSync(join(local, "helper", "config.json"), "utf8"));
  return (await fetch(origin + path, { headers: { Authorization: "Bearer " + key } })).json();
};
const ps = new Console();
after(() => ps.shut());

test("the line is pasted, and the icon and the window are there", { timeout: 240_000 }, async (t) => {
  await ps.hears(/PS .*>/);
  await ps.paste("browser.ps1", "ada@127.0.0.1:2222", /continue connecting/);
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
    for (let i = 0; i < 20 && (await here()).file === "reverse.c"; i++) await wait(500);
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
  t.diagnostic(await ps.paste("browser.ps1", "wsl:Ubuntu-24.04", /ocsr is ready[\s\S]*PS .*>/));
  await until("the desk", () => state().startsWith("up"));
  await until("the window", () => windows().length);
  await wait(10_000);
  picture("10-wsl");
  assert.match(titles(), /ocsr/i);
  close(windows());
});
