// What a new file starts with. Small on purpose: the first line you write should be yours.
import { langOf } from "../../../shared/syntax.ts";
export type Starter = { name: string; text: string; at?: [number, number] };
export const starters: Record<string, Starter> = {
  c: { name: "main.c", text: "#include <stdio.h>\n\nint main(void)\n{\n    \n    return 0;\n}\n", at: [5, 5] },
  cpp: { name: "main.cpp", text: "#include <iostream>\n\nint main()\n{\n    \n}\n", at: [5, 5] },
  python: { name: "main.py", text: "" },
  rust: { name: "main.rs", text: "fn main() {\n    \n}\n", at: [2, 5] },
  bash: { name: "script.sh", text: "#!/usr/bin/env bash\nset -euo pipefail\n\n", at: [4, 1] },
  javascript: { name: "main.js", text: "" },
  typescript: { name: "main.ts", text: "" },
  zig: { name: "main.zig", text: 'const std = @import("std");\n\npub fn main() !void {\n    \n}\n', at: [4, 5] },
  go: { name: "main.go", text: 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println()\n}\n', at: [6, 14] },
  sql: { name: "query.sql", text: "" },
  asm: { name: "main.s", text: "    .globl main\nmain:\n    \n    xorl    %eax, %eax\n    ret\n", at: [3, 5] },
  markdown: { name: "notes.md", text: "" },
  notebook: { name: "notebook.ipynb", text: "# %%\n", at: [2, 1] },
};
/** Where one begins to write in the file of an exercise: over the first `pass` (in C over the lines that only keep the compiler quiet), with
 *  a comment that says no more than "here", or behind the task when the file ends with it. Nowhere in a text that is a program already. */
export function blank(text: string): { line: number; column: number; endLine?: number; endColumn?: number } | null {
  const lines = text.trimEnd().split("\n");
  const end = (i: number) => lines[i].trimEnd().length + 1;
  const at = lines.findIndex(
    (l, i) =>
      /^\s+(?:pass|int todo;|\.{3}|raise NotImplementedError\b.*)\s*$/.test(l) &&
      !/^\s*class\b.*:\s*$/.test(lines[i - 1] ?? ""),
  );
  if (at >= 0) {
    const bare = /^\s*# TODO(?:: *(?:write your solution here|implement)?\.?)?\s*$/.test(lines[at - 1] ?? "");
    const from = bare ? at - 1 : at;
    return { line: from + 1, column: lines[from].search(/\S/) + 1, endLine: at + 1, endColumn: end(at) };
  }
  const here = (l = "") => /^\s+(?:\/\*|\/\/) *your (?:code|solution)(?: goes)?(?: here)?\.? *(?:\*\/)?\s*$/i.test(l);
  const quiet = (l = "") => /^\s+(?:\(void\) *\w+ *[,;]\s*)+$/.test(l);
  const c = lines.findIndex((l) => here(l) || quiet(l));
  if (c >= 0) {
    let to = c;
    while (quiet(lines[to + 1])) to++;
    return { line: c + 1, column: lines[c].search(/\S/) + 1, endLine: to + 1, endColumn: end(to) };
  }
  const last = lines.length - 1;
  if (!/^\s*(?:#|--)|"""$/.test(lines[last])) return null;
  // Below a remark at the margin one goes on in the next line. In a function that line has to be set in first: Enter does it.
  const below = text.slice(text.trimEnd().length);
  const free = /^[^\n]*\n[ \t]*\n/.test(below) || (/^(?:#|--)/.test(lines[last]) && below.includes("\n"));
  return free ? { line: last + 2, column: 1 } : { line: last + 1, column: end(last) };
}
/** Longer beginnings, each a program that runs as it is. `for` says which languages they help. */
export const templates: (Starter & { title: string; for: string[] })[] = [
  {
    title: "C program with arguments",
    for: ["c"],
    name: "main.c",
    at: [11, 5],
    text: '#include <stdio.h>\n#include <stdlib.h>\n\nint main(int argc, char *argv[])\n{\n    if (argc != 2) {\n        fprintf(stderr, "usage: %s number\\n", argv[0]);\n        return EXIT_FAILURE;\n    }\n    long n = strtol(argv[1], NULL, 10);\n    printf("%ld\\n", n);\n    return EXIT_SUCCESS;\n}\n',
  },
  {
    title: "C header with guards",
    for: ["c"],
    name: "list.h",
    at: [6, 1],
    text: "#ifndef LIST_H\n#define LIST_H\n\n#include <stddef.h>\n\n\n\n#endif\n",
  },
  {
    title: "C tests",
    for: ["c"],
    name: "test.c",
    at: [10, 5],
    text: '#include <stdio.h>\n\nstatic int failed;\n#define CHECK(x) \\\n    do { if (!(x)) { failed++; fprintf(stderr, "%s:%d: %s is false\\n", __FILE__, __LINE__, #x); } } while (0)\n\nstatic void test_addition(void)\n{\n    CHECK(1 + 1 == 2);\n    \n}\n\nint main(void)\n{\n    test_addition();\n    puts(failed ? "Some checks failed." : "All checks passed.");\n    return failed != 0;\n}\n',
  },
  {
    title: "Makefile",
    for: ["c", "cpp", "make"],
    name: "Makefile",
    at: [4, 11],
    text: "CC      := gcc\nCFLAGS  := -std=gnu17 -Wall -Wextra -g\nLDLIBS  := -lm\nPROGRAM := main\nOBJECTS := $(patsubst %.c,%.o,$(wildcard *.c))\n\n$(PROGRAM): $(OBJECTS)\n\t$(CC) $(CFLAGS) $^ $(LDLIBS) -o $@\n\n%.o: %.c $(wildcard *.h)\n\t$(CC) $(CFLAGS) -c $< -o $@\n\n.PHONY: run clean\nrun: $(PROGRAM)\n\t./$(PROGRAM)\nclean:\n\trm -f $(PROGRAM) $(OBJECTS)\n",
  },
  {
    title: "C++ class with tests",
    for: ["cpp"],
    name: "stack.cpp",
    at: [8, 5],
    text: '#include <cassert>\n#include <iostream>\n#include <stdexcept>\n#include <vector>\n\ntemplate <typename T>\nclass Stack {\n    std::vector<T> items;\n\npublic:\n    void push(T x) { items.push_back(std::move(x)); }\n    T pop()\n    {\n        if (items.empty()) throw std::out_of_range("the stack is empty");\n        T x = std::move(items.back());\n        items.pop_back();\n        return x;\n    }\n    bool empty() const { return items.empty(); }\n};\n\nint main()\n{\n    Stack<int> s;\n    s.push(1);\n    s.push(2);\n    assert(s.pop() == 2 && s.pop() == 1 && s.empty());\n    std::cout << "All checks passed.\\n";\n}\n',
  },
  {
    title: "Python program with arguments",
    for: ["python"],
    name: "main.py",
    at: [8, 5],
    text: 'import argparse\n\n\ndef main() -> None:\n    parser = argparse.ArgumentParser()\n    parser.add_argument("name", nargs="?", default="world")\n    args = parser.parse_args()\n    print(f"Hello, {args.name}")\n\n\nif __name__ == "__main__":\n    main()\n',
  },
  {
    title: "Python in cells, like a notebook",
    for: ["python"],
    name: "explore.py",
    at: [9, 1],
    text: "# %% [markdown]\n# # Title\n\n# %%\nimport numpy as np\n\n# %%\nx = np.linspace(0, 1, 5)\nx\n\n# %%\nx.mean()\n",
  },
  {
    title: "Python tests",
    for: ["python"],
    name: "test_main.py",
    at: [6, 5],
    text: 'import pytest\n\n\ndef test_addition():\n    assert 1 + 1 == 2\n    \n\n@pytest.mark.parametrize("text, number", [("1", 1), ("-3", -3)])\ndef test_int(text, number):\n    assert int(text) == number\n',
  },
  {
    title: "PyTorch training loop",
    for: ["python"],
    name: "train.py",
    at: [5, 1],
    text: 'import torch\nfrom torch import nn\n\ntorch.manual_seed(0)\nx = torch.linspace(-1, 1, 256).unsqueeze(1)\ny = x**3 + 0.05 * torch.randn_like(x)\n\nmodel = nn.Sequential(nn.Linear(1, 32), nn.Tanh(), nn.Linear(32, 1))\noptimizer = torch.optim.Adam(model.parameters(), lr=1e-2)\n\nfor step in range(1000):\n    loss = nn.functional.mse_loss(model(x), y)\n    optimizer.zero_grad()\n    loss.backward()\n    optimizer.step()\n    if step % 100 == 0:\n        print(f"{step:4d}  {loss.item():.4f}")\n',
  },
  {
    title: "Rust program with tests",
    for: ["rust"],
    name: "main.rs",
    at: [2, 5],
    text: 'fn add(a: i64, b: i64) -> i64 {\n    a + b\n}\n\nfn main() {\n    println!("{}", add(1, 2));\n}\n\n#[cfg(test)]\nmod tests {\n    use super::*;\n\n    #[test]\n    fn adds() {\n        assert_eq!(add(1, 2), 3);\n    }\n}\n',
  },
  {
    title: "Tables to query",
    for: ["sql"],
    name: "tables.sql",
    at: [12, 1],
    text: "create table authors (\n    id   integer primary key,\n    name text not null\n);\ncreate table books (\n    id        integer primary key,\n    author_id integer not null references authors (id),\n    title     text not null\n);\n\ninsert into authors values (1, 'Donald Knuth');\ninsert into books values (1, 1, 'The Art of Computer Programming');\n\nselect a.name, count(*) from authors a join books b on b.author_id = a.id group by a.name;\n",
  },
];

/** What a piece of pasted code is, and what to call it: "main.py", or "LRUCache.java" after the class in it. */
export function guess(text: string): Starter {
  // A fence around it says it outright; a first comment often holds the name.
  const fence = /^\s*```+[ \t]*([\w+#-]*)[^\n]*\n([\s\S]*?)\n?```+\s*$/.exec(text);
  const t = (fence ? fence[2] : text).replace(/\r\n?/g, "\n");
  const said = fence?.[1].toLowerCase();
  const done = (name: string): Starter => ({ name, text: t.endsWith("\n") || !t ? t : t + "\n" });
  const has = (r: RegExp) => r.test(t);
  const named = /^\s*(?:\/\/|#|--|\/\*|<!--)\s*(?:file(?:name)?:\s*)?([\w./-]+\.[a-z]{1,5})\s*(?:\*\/|-->)?\s*$/im.exec(
    t.split("\n").slice(0, 2).join("\n"),
  )?.[1];
  if (named && langOf(named) !== "text" && !named.includes("..") && !named.startsWith("/")) return done(named);
  const by: Record<string, string> = {
    py: "python",
    python3: "python",
    js: "javascript",
    ts: "typescript",
    sh: "bash",
    shell: "bash",
    "c++": "cpp",
    rs: "rust",
    golang: "go",
    postgresql: "sql",
    md: "markdown",
    makefile: "make",
    assembly: "asm",
    nasm: "asm",
  };
  const name: Record<string, string> = {
    ...Object.fromEntries(Object.entries(starters).map(([l, s]) => [l, s.name])),
    make: "Makefile",
    json: "data.json",
    yaml: "config.yaml",
    html: "index.html",
    css: "style.css",
    java: `${/\b(?:public\s+)?(?:final\s+|abstract\s+)?class\s+(\w+)/.exec(t)?.[1] ?? "Main"}.java`,
    toml: "config.toml",
    docker: "Dockerfile",
    xml: "data.xml",
  };
  if (said && name[by[said] ?? said]) return done(name[by[said] ?? said]);
  const lang = has(/^#!.*\bpython/)
    ? "python"
    : has(/^#!.*\b(?:ba|z|da)?sh\b/)
      ? "bash"
      : has(/^#!.*\bnode/)
        ? "javascript"
        : has(/^\s*#\s*include\s*[<"]/m) || has(/^\s*(?:int|void)\s+main\s*\(/m)
          ? has(
              /\bstd::|\busing namespace\b|#\s*include\s*<(?:iostream|vector|string|map|memory|algorithm|bits\/stdc\+\+\.h)>|\btemplate\s*<|\bclass\s+\w+\s*[{:]|\bcout\b/,
            )
            ? "cpp"
            : "c"
          : has(/^\s*(?:pub\s+)?fn\s+\w+[^\n]*\{/m) && has(/@import\(|\bconst std\b|\banytype\b/)
            ? "zig"
            : has(/^\s*(?:pub\s+)?(?:async\s+)?fn\s+\w+|^\s*impl\b.*\{|\blet mut\b|^\s*use (?:std|crate)::/m)
              ? "rust"
              : has(/^package\s+\w+\s*$/m) && has(/\bfunc\b|^import\b/m)
                ? "go"
                : has(
                      /\bpublic\s+(?:static\s+|final\s+|abstract\s+)*(?:class|interface|void|int)\b|\bSystem\.out\.|^import java\./m,
                    )
                  ? "java"
                  : has(
                        /^\s*(?:def|class)\s+\w+.*:\s*(?:#.*)?$|^\s*(?:from\s+[\w.]+\s+)?import\s+[\w., *]+(?:\s+as\s+\w+)?\s*$|^\s*(?:if|for|while|with|elif)\b.*:\s*$|^\s*print\(.*\)\s*$/m,
                      ) && !has(/[;{]\s*$/m)
                    ? "python"
                    : has(
                          /^\s*(?:select\b[\s\S]+\bfrom\b|create\s+(?:table|view|index|or\s+replace)\b|insert\s+into\b|with\s+\w+\s+as\s*\(|update\s+\w+\s+set\b|delete\s+from\b)/im,
                        )
                      ? "sql"
                      : has(
                            /^\s*(?:interface|type|enum)\s+\w+[^\n]*[{=]|\b(?:const|let|function|\))[^\n]*:\s*(?:string|number|boolean|void)\b/m,
                          )
                        ? "typescript"
                        : has(/\b(?:const|let|var)\s+[\w{[]|=>|\bfunction\b|\bconsole\.|\brequire\(/)
                          ? "javascript"
                          : has(
                                /^\s*(?:\.globl|\.text|\.section|global\s+_?\w+)|^\s+(?:mov[lqbw]?|push[lq]?|call|xor[lq]?|lea[lq]?)\s+[%$\w(-]/m,
                              )
                            ? "asm"
                            : has(/^[\w.$()%-]+\s*:(?!=)[^\n]*\n\t/m)
                              ? "make"
                              : /^\s*[{[]/.test(t) &&
                                  (() => {
                                    try {
                                      JSON.parse(t);
                                      return true;
                                    } catch {
                                      return false;
                                    }
                                  })()
                                ? "json"
                                : has(/^\s*<!doctype html|^\s*<html/i)
                                  ? "html"
                                  : has(/^#{1,6}\s\S|^\s*[-*]\s\S+.*\n\s*[-*]\s|\[[^\]]+\]\(http/m)
                                    ? "markdown"
                                    : has(/^\s*(?:echo|cd|sudo|export|if \[|for \w+ in|apt|git|grep|curl)\b/m)
                                      ? "bash"
                                      : "";
  return done(lang ? name[lang] : "notes.txt");
}
