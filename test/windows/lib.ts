// What the tests on a real Windows share: a look at the laptop from the side, and someone who sits at a PowerShell window. The
// keyboard is a pseudo console. The machine is Ubuntu in WSL (machine.sh), reached over real SSH.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { spawn } from "@lydell/node-pty";

const from = process.env.FROM!; // https://raw.githubusercontent.com/<owner>/<repo>/<commit>/laptop
/** The folder of ocsr on the laptop. */
export const local = join(process.env.LOCALAPPDATA!, "ocsr");
const pictures = resolve("pictures");
mkdirSync(pictures, { recursive: true });

export const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
export async function until<T>(what: string, ask: () => T | Promise<T>, seconds = 60): Promise<NonNullable<T>> {
  for (const end = Date.now() + seconds * 1000; ; await wait(400)) {
    const v = await ask();
    if (v) return v;
    if (Date.now() > end) throw new Error(`Waited in vain: ${what}`);
  }
}
/** Runs a piece of PowerShell on the side, to look at the laptop. */
export const look = (script: string) =>
  execFileSync("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], {
    encoding: "utf8",
  }).trim();
/** Of the whole screen, kept with the run. */
export const picture = (name: string) =>
  look(
    `Add-Type -AssemblyName System.Windows.Forms, System.Drawing; $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $p = New-Object Drawing.Bitmap $b.Width, $b.Height; $g = [Drawing.Graphics]::FromImage($p); $g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size); $p.Save('${join(pictures, name + ".png")}')`,
  );
export const running = (match: string) =>
  look(
    `@(Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and ${match} } | ForEach-Object { $_.ProcessId }) -join ' '`,
  ).split(" ").filter(Boolean).map(Number); // prettier-ignore
export const titles = () =>
  look(`(Get-Process | Where-Object { $_.MainWindowTitle } | ForEach-Object { $_.ProcessName + ': ' + $_.MainWindowTitle }) -join "\n"`); // prettier-ignore
export const place = (name: string) => look(`[Environment]::GetFolderPath('${name}')`);

/** Someone at a PowerShell window, as it is on a new laptop: no script files allowed. */
export class Console {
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
  /** Pastes the line that gets one of the scripts. GitHub sometimes answers that it is busy: then one pastes it again. */
  async paste(script: string, to: string, then: RegExp, seconds = 120) {
    for (let left = 4; ; left--) {
      this.type(`$ocsr='${to}'; irm ${from}/${script} | iex`);
      const heard = await this.hears(new RegExp(`${then.source}|Error 50[0-9][\\s\\S]*PS .*>`), seconds);
      if (then.test(heard) || !left) return heard;
      await wait(5000);
    }
  }
  shut() {
    this.p.kill();
  }
}
