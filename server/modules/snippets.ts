// The owner's own snippets: one readable file, ~/ocsr/snippets.yaml, by language and then by the word that calls them.
import { existsSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { parseDocument } from "yaml";
import type { App } from "../app.ts";
import { home } from "../config.ts";

const start = `# Your snippets, by language. Type the word in the editor and press Tab.
# $1 and $2 are the places Tab goes to, \${1:name} starts with a text, and $0 is where the cursor ends.
# Under "all" they work everywhere.

all:
  todo: "TODO: $0"

c:
  dbg: fprintf(stderr, "%s:%d \${1:x} = %d\\n", __FILE__, __LINE__, $1);$0

# python:
#   timeit: |
#     start = time.perf_counter()
#     $0
#     print(time.perf_counter() - start)
`;
export type Snippets = {
  text: string;
  list: Record<string, Record<string, string>>;
  problem?: { line: number; text: string };
};

export function read(text: string): Snippets {
  const d = parseDocument(text);
  const e = d.errors[0];
  const list: Snippets["list"] = {};
  if (e)
    return {
      text,
      list,
      problem: {
        line: e.linePos?.[0].line ?? 1,
        text: e.message.split("\n")[0].replace(/ at line \d+, column \d+:?$/, ""),
      },
    };
  const all = d.toJS() ?? {};
  for (const [lang, of] of Object.entries(all))
    if (of && typeof of === "object")
      for (const [word, body] of Object.entries(of))
        if (["string", "number"].includes(typeof body)) (list[lang] ??= {})[word] = String(body).replace(/\n$/, "");
  return { text, list };
}
export default function (app: App) {
  const file = join(home, "snippets.yaml");
  const text = () => (existsSync(file) ? readFileSync(file, "utf8") : start);
  app.route("GET", "/api/snippets", () => read(text()));
  // Kept even while it does not parse: it is saved as it is typed.
  app.route("PUT", "/api/snippets", async (c) => {
    const { text } = await c.json<{ text: string }>();
    writeFileSync(file + ".part", String(text));
    renameSync(file + ".part", file);
    return read(String(text));
  });
}
