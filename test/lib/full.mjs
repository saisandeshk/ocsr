// Loaded into a desk before anything else (`--import`): while the file named by OCSR_FULL exists, every write fails the way it
// does on a disk without room.
import fs from "node:fs";
import { syncBuiltinESMExports } from "node:module";
import { StatementSync } from "node:sqlite";

const full = () => fs.existsSync(process.env.OCSR_FULL ?? "");
const none = (path) =>
  Object.assign(new Error(`ENOSPC: no space left on device, write '${path}'`), { code: "ENOSPC", errno: -28 });
for (const name of ["writeFileSync", "appendFileSync", "mkdirSync", "copyFileSync", "cpSync"]) {
  const real = fs[name];
  fs[name] = (path, ...rest) => {
    if (full()) throw none(path);
    return real(path, ...rest);
  };
}
for (const name of ["writeFile", "appendFile", "mkdir", "copyFile", "cp"]) {
  const real = fs.promises[name];
  fs.promises[name] = async (path, ...rest) => {
    if (full()) throw none(path);
    return real(path, ...rest);
  };
}
const open = fs.promises.open;
fs.promises.open = async (path, flags = "r", ...rest) => {
  if (full() && /[wa]/.test(String(flags))) throw none(path);
  return open(path, flags, ...rest);
};
const run = StatementSync.prototype.run;
StatementSync.prototype.run = function (...args) {
  if (full()) throw Object.assign(new Error("database or disk is full"), { errcode: 13 });
  return run.apply(this, args);
};
syncBuiltinESMExports();
