// The one folder on the laptop that belongs to ocsr. laptop/browser.ps1 and laptop/browser.sh use the same, and say what is in it.
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";

const { OCSR_LAPTOP, LOCALAPPDATA, XDG_DATA_HOME } = process.env;
export const laptop =
  OCSR_LAPTOP ||
  (process.platform === "win32"
    ? join(LOCALAPPDATA || join(homedir(), "AppData/Local"), "ocsr")
    : join(XDG_DATA_HOME || join(homedir(), ".local/share"), "ocsr"));

/** The text of a file, or nothing when it is not there. */
export function read(/** @type {string} */ file) {
  try {
    return readFileSync(file, "utf8");
  } catch {
    return "";
  }
}
/** Whole or not at all. */
export function save(/** @type {string} */ file, /** @type {string} */ text) {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(`${file}.${process.pid}`, text, { mode: 0o600 });
  renameSync(`${file}.${process.pid}`, file);
}
/** A line `name=value` of one of the files the scripts write. */
export const get = (/** @type {string} */ file, /** @type {string} */ name) =>
  read(file)
    .split(/\r?\n/)
    .find((l) => l.startsWith(name + "="))
    ?.slice(name.length + 1) ?? "";
export function put(/** @type {string} */ file, /** @type {string} */ name, /** @type {string} */ value) {
  const rest = read(file)
    .split(/\r?\n/)
    .filter((l) => l && !l.startsWith(name + "="));
  save(file, [...rest, `${name}=${value}`].join("\n") + "\n");
}
