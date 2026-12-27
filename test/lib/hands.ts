// Real hands: keys and clicks come from the X server, as from a keyboard. A page that is driven from outside always believes that it
// has the keyboard, so who really has it can only be seen this way.
import { execFileSync, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";

const libs = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "tools/libs/usr");
const tool = (name: string) =>
  [...(process.env.PATH ?? "").split(delimiter), join(libs, "bin")]
    .map((p) => join(p, name))
    .find((p) => existsSync(p));
const [xdotool, openbox] = ["xdotool", "openbox"].map(tool);
const env = {
  ...process.env,
  // Fetched by ocsr, they have their files elsewhere than they think.
  ...(xdotool?.startsWith(libs)
    ? {
        LD_LIBRARY_PATH: join(libs, "lib/x86_64-linux-gnu"),
        XDG_DATA_DIRS: `${join(libs, "share")}:/usr/share`,
        XDG_CONFIG_DIRS: join(libs, "../etc/xdg"),
      }
    : {}),
};
/** Why there are none here. */
export const noHands =
  (process.platform !== "linux" && "for X") || ((!xdotool || !openbox) && "xdotool and openbox are not here");
/** What makes windows out of what programs draw. It has to be there before the first of them, which it makes as large as the screen. */
export const windows = (display: string) => spawn(openbox!, { env: { ...env, DISPLAY: display }, stdio: "ignore" });
export function hands(display: () => string) {
  const x = (...words: string[]) =>
    execFileSync(xdotool!, words, { env: { ...env, DISPLAY: display() }, encoding: "utf8" }).trim();
  return {
    x,
    type: (text: string) => x("type", "--delay", "25", text),
    click: (at: [number, number]) => x("mousemove", String(at[0]), String(at[1]), "click", "1"),
  };
}
