// A workspace holds whatever a program can make. Reading a named pipe waits until somebody writes into it, and a device has no end:
// on the one thread that serves everybody that would be the end of the desk. So nothing but a file is read or written here, whoever
// asks. These take the place of Node's own functions, once, before anything reads: also in a thread that searches such a folder.
import fs, { constants, type PathLike } from "node:fs";
import { syncBuiltinESMExports } from "node:module";
import { basename, join } from "node:path";

/** What stands there when it is no file and no folder: "a named pipe". */
export function odd(path: PathLike) {
  const s = fs.statSync(path, { throwIfNoEntry: false });
  return s?.isFIFO()
    ? "a named pipe"
    : s?.isSocket()
      ? "a socket"
      : s?.isCharacterDevice() || s?.isBlockDevice()
        ? "a device"
        : "";
}
const NOTFILE = "ENOTFILE";
export const notFile = (e: any) => e?.code === NOTFILE;
function plain(path: unknown, flags?: unknown) {
  // By its number it is open already. Who does not want to wait says so, and knows what it is.
  if (typeof path === "number" || (typeof flags === "number" && flags & constants.O_NONBLOCK)) return;
  let what = "";
  try {
    what = odd(path as PathLike);
  } catch {} // the function itself will say why
  if (what)
    throw Object.assign(new Error(`${basename(String(path))} is ${what}, and not a file.`), { code: NOTFILE, path });
}
const all = fs as any;
for (const name of [
  "appendFileSync",
  "copyFileSync",
  "createReadStream",
  "createWriteStream",
  "openSync",
  "readFileSync",
  "writeFileSync",
]) {
  // prettier-ignore
  const own = all[name];
  all[name] = (path: unknown, ...rest: unknown[]) => {
    plain(path, rest[0]);
    return own(path, ...rest);
  };
}
syncBuiltinESMExports();

/** Removes a folder of the desk's own in which a program has worked, also when it has locked some of it. */
export function wipe(dir: string) {
  const remove = () => fs.rmSync(dir, { recursive: true, force: true });
  const unlock = (at: string) => {
    fs.chmodSync(at, 0o700);
    for (const e of fs.readdirSync(at, { withFileTypes: true })) if (e.isDirectory()) unlock(join(at, e.name));
  };
  try {
    remove();
  } catch {
    try {
      unlock(dir);
      remove();
    } catch (e) {
      console.error("A folder of the desk could not be removed:", e);
    }
  }
}
