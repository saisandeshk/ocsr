// The Pythons that were made on this machine with conda, virtualenv or pyenv. A program that imports what the desk's own does
// not have runs with the one of them that has it. The desk changes nothing in them.
import { existsSync, readdirSync, readFileSync, realpathSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { basename, delimiter, dirname, join } from "node:path";
import type { Known } from "../shared/python.ts";

const inside = (dir: string) => {
  try {
    return readdirSync(dir).map((n) => join(dir, n));
  } catch {
    return [];
  }
};
const read = (file: string) => {
  try {
    return readFileSync(file, "utf8");
  } catch {
    return "";
  }
};
/** The version of a Python, from how it lies on disk: starting each of them takes too long to ask. */
export function versionOf(python: string) {
  const dir = dirname(dirname(python));
  const conda = inside(join(dir, "conda-meta")).map((f) => /\/python-(\d+\.\d+\.\d+)-[^/]*\.json$/.exec(f)?.[1]);
  const venv = /^version(?:_info)?\s*=\s*(\d+\.\d+(?:\.\d+)?)/m.exec(read(join(dir, "pyvenv.cfg")))?.[1];
  const known = conda.find(Boolean) ?? venv;
  if (known) return known;
  try {
    // /usr/bin/python3 is a link to python3.12.
    return /python(\d+\.\d+)$/.exec(realpathSync(python))?.[1] ?? "";
  } catch {
    return "";
  }
}
const minor = (v: string) => Number(v.split(".")[1]) || 0;

/** Where people have them. `OCSR_PYTHONS` names other folders full of environments, and then only those count. */
function places(): string[] {
  const other = process.env.OCSR_PYTHONS;
  if (other !== undefined) return other.split(delimiter).filter(Boolean).flatMap(inside);
  const h = homedir();
  const condas = [
    ...["miniforge3", "mambaforge", "miniconda3", "anaconda3", "micromamba", ".local/share/mamba"].map((d) =>
      join(h, d),
    ),
    ...["conda", "miniforge3", "miniconda3", "anaconda3"].map((d) => join("/opt", d)),
  ];
  return [
    ...read(join(h, ".conda/environments.txt")).split("\n").filter(Boolean),
    ...condas.flatMap((d) => [...inside(join(d, "envs")), d]),
    ...inside(process.env.WORKON_HOME || join(h, ".virtualenvs")),
    ...inside(join(h, ".local/share/virtualenvs")),
    ...inside(join(process.env.PYENV_ROOT || join(h, ".pyenv"), "versions")),
  ];
}
/** All of them, the newest Python first. The desk's parts need 3.10. */
export function environments(): Known[] {
  return [...new Set(places())]
    .map((dir) => ({ dir, python: join(dir, "bin/python") }))
    .filter((e) => existsSync(e.python))
    .map(({ dir, python }) => ({
      python,
      name: existsSync(join(dir, "condabin")) ? "base" : basename(dir),
      version: versionOf(python),
      at: statSync(join(dir, "lib"), { throwIfNoEntry: false })?.mtimeMs ?? 0,
    }))
    .filter((e) => e.version.startsWith("3.") && minor(e.version) >= 10)
    .sort((a, b) => minor(b.version) - minor(a.version) || b.at - a.at)
    .slice(0, 16)
    .map(({ at: _, ...e }) => e);
}
