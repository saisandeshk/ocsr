// What each magic does and takes, for the list that opens at "%". What it does is written in native/cells/ocsr_cells/magics.py;
// test/cells.spot.test.ts holds the two together.

export type Magic = {
  about: string;
  /** Letters after a stroke. */ options?: Record<string, string>;
  /** What stands behind it. */ takes?: "file" | "folder" | string[];
};
const timing = {
  "-n": "loops in one run",
  "-r": "how many runs",
  "-q": "print nothing",
  "-o": "give the times as a value",
};
const packages = ["install", "uninstall", "list", "show", "freeze"];

export const line: Record<string, Magic> = {
  time: { about: "how long a line takes" },
  timeit: { about: "how long a line takes, over many runs", options: timing },
  prun: { about: "where a line spends its time" },
  pip: { about: "add and remove packages", takes: packages },
  conda: { about: "add packages, as pip does", takes: packages },
  uv: { about: "add packages, as pip does" },
  run: { about: "run a program, and keep its names", takes: "file" },
  cd: { about: "go to another folder", takes: "folder" },
  pwd: { about: "the folder one is in" },
  env: { about: "read or set a variable of the environment" },
  who: { about: "the names there are" },
  whos: { about: "the names there are, and what they hold" },
  reset: { about: "forget all names" },
  xdel: { about: "forget one name" },
  load_ext: { about: "load an extension", takes: ["autoreload"] },
  autoreload: { about: "load changed files again before each cell", takes: ["2", "0", "now"] },
  matplotlib: { about: "how figures are shown", takes: ["inline", "widget"] },
  lsmagic: { about: "all magics there are" },
  pinfo: { about: "what something is, as name? says" },
  pinfo2: { about: "the same with its source, as name?? does" },
};
export const cell: Record<string, Magic> = {
  time: { about: "how long the cell takes" },
  timeit: { about: "how long the cell takes, over many runs", options: timing },
  prun: { about: "where the cell spends its time" },
  capture: { about: "keep what it prints and shows under a name" },
  writefile: { about: "write the cell into a file", options: { "-a": "add to what is in it" }, takes: "file" },
  bash: { about: "run the cell in the shell" },
  sh: { about: "run the cell in the shell, sh" },
  script: { about: "run the cell with a program of your choice" },
  python: { about: "run the cell in a Python of its own" },
  html: { about: "show the cell as a page" },
  markdown: { about: "show the cell as text" },
  latex: { about: "show the cell as a formula" },
  svg: { about: "show the cell as a drawing" },
  javascript: { about: "run the cell in the page" },
};
