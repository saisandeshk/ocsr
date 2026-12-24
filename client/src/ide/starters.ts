// What a new file starts with. Small on purpose: the first line you write should be yours.
export const starters: Record<string, { name: string; text: string; at?: [number, number] }> = {
  c: { name: "main.c", text: "#include <stdio.h>\n\nint main(void)\n{\n    \n    return 0;\n}\n", at: [5, 5] },
  cpp: { name: "main.cpp", text: "#include <iostream>\n\nint main()\n{\n    \n}\n", at: [5, 5] },
  python: { name: "main.py", text: "" }, rust: { name: "main.rs", text: "fn main() {\n    \n}\n", at: [2, 5] }, bash: { name: "script.sh", text: "#!/usr/bin/env bash\nset -euo pipefail\n\n", at: [4, 1] }, javascript: { name: "main.js", text: "" },
  typescript: { name: "main.ts", text: "" }, sql: { name: "query.sql", text: "" }, asm: { name: "main.s", text: "    .globl main\nmain:\n    \n    xorl    %eax, %eax\n    ret\n", at: [3, 5] }, markdown: { name: "notes.md", text: "" },
};
