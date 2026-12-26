// How the built app is cut. Every file is a question to a machine that may be far away, and a browser asks only six at a time: a
// hundred crumbs are fifteen ways there and back. So what is needed together lies together, by where one is in the desk.
import type { Plugin } from "vite";

type Info = { importedIds: readonly string[] } | null;
/** Each takes all that its files import, unless an earlier one has it. What the front page needs, and somebody after it as well, is a
 *  piece of its own: "shared". */
const parts: [string, RegExp][] = [
  ["app", /\/src\/main\.ts$/],
  // Large, and the same for months: it stays in the browser when a new version of the desk comes. In layers, each with all that it
  // needs, because a browser reads several files at the same time, each on a processor of its own.
  ["monaco-base", /\/node_modules\/monaco-editor\/.*\/base\//],
  ["monaco-core", /\/node_modules\/monaco-editor\/.*\/editor\/(common|browser)\//],
  [
    "monaco",
    /\/node_modules\/(monaco-editor|@shikijs\/(vscode-textmate|core|types|engine-javascript|primitive)|oniguruma-to-es|shiki\/dist\/(core|engine-javascript))[^?]*$/,
  ],
  ["pdfjs", /\/node_modules\/pdfjs-dist\/build\/pdf\.mjs$/],
  [
    "front",
    /\/features\/(\w+\/Home|days\/Week|review\/(Make|Again)|(notes|ask|quiz)\/Open|ask\/Who|video\/Away|app\/News|system\/News)\.svelte$/,
  ],
  // What one reads does not wait for the editor beside it.
  [
    "read",
    /\/features\/(lesson\/Reader|run\/(RunButton|Count)|practice\/CheckButton|rail\/Rail|route\/(Rail|Guide))\.svelte$/,
  ],
  [
    "work",
    /\/(ide\/(monaco|snippets|indent)\.ts|features\/(languages\/(languages|python)\.svelte\.ts|(languages|cells)\/Status\.svelte|page\/Turn\.svelte))$/,
  ],
  // The other things one opens beside the code. What draws their words is of use elsewhere too.
  ["prose", /\/features\/notes\/(markdown|color|math)\.ts$/],
  ["beside", /\/features\/(site\/Site|video\/Video)\.svelte$/],
  ["learn", /\/features\/(walk\/(Walk|Offer)|quiz\/Quiz|made\/(Making|From))\.svelte$/],
  [
    "panels",
    /\/features\/(run\/(Output|Problems)|terminal\/(Terminal|Tools)|practice\/Tests|trace\/Machine|cost\/Cost|kernel\/Kernel|debug\/Debug|find\/Find|history\/Timeline|cells\/(About|Names)|languages\/Calls)\.svelte$/,
  ],
  ["book", /\/features\/pdf\/Reader\.svelte$/],
];
const vendor = /\/node_modules\/(svelte|esm-env|clsx|@lucide)\//;

/** What of it the server announces with the page, by where the desk opens (server/page.ts). */
export type Ahead = Record<"front" | "work" | "beside" | "panels" | "book", string[]>;

const known = new Set<string>();
let home: Map<string, string> | undefined;
function sort(get: (id: string) => Info) {
  const at = new Map<string, string>();
  for (const [part, roots] of parts) {
    const seen = new Set<string>();
    const left = [...known].filter((id) => roots.test(id));
    for (let id = left.pop(); id; id = left.pop()) {
      if (seen.has(id)) continue;
      seen.add(id);
      left.push(...(get(id)?.importedIds ?? []));
      const had = at.get(id);
      if (!had) at.set(id, part);
      else if (had === "front" && part !== had) at.set(id, "shared");
    }
  }
  return at;
}
export const chunks = {
  name: (id: string, graph: { getModuleInfo: (id: string) => Info }) => {
    home ??= sort((id) => graph.getModuleInfo(id));
    const part = home.get(id);
    return part === "app" && vendor.test(id) ? "vendor" : (part ?? null);
  },
};
/** Knows every module before they are cut, and writes down afterwards which files belong together. */
export const cut: Plugin = {
  name: "ocsr-cut",
  buildStart() {
    known.clear();
    home = undefined;
  },
  moduleParsed: (m) => void known.add(m.id),
  generateBundle: {
    order: "post", // the lists of what to load beforehand are written by then
    handler(_, bundle) {
      const all = Object.values(bundle).filter((c) => c.type === "chunk");
      // A part that lies in one of these files keeps a small file of its own, which says only where it is. Whoever asks for that one is
      // told at once instead.
      const signs = new Map<string, { to: string; names: string }>();
      for (const c of all) {
        const [, what, to] = /^export\{([^}]*)\}from"\.\/([^"]+)";\s*$/.exec(c.code) ?? [];
        if (!to || c.isEntry) continue;
        const names = what.split(",").map((x) => x.split(" as "));
        signs.set(c.fileName.split("/").pop()!, {
          to,
          names: names.map(([own, name = own]) => `${name}:m.${own}`).join(),
        });
        delete bundle[c.fileName];
      }
      const files = (wanted: string[]) => [
        ...new Set(
          all
            .filter((c) => wanted.includes(c.name) && bundle[c.fileName])
            .flatMap((c) => [c.fileName, ...(c.viteMetadata?.importedCss ?? [])]),
        ),
      ];
      for (const c of all)
        for (const [name, { to, names }] of signs)
          if (c.code.includes(name))
            c.code = c.code
              .replaceAll(
                new RegExp(`import\\((["'\`])\\./${RegExp.escape(name)}\\1\\)`, "g"),
                () => `import("./${to}").then(m=>({${names}}))`,
              )
              .replaceAll(name, to);
      const ahead: Ahead = {
        front: files(["front", "shared"]),
        work: files(["read", "work", "shared", "monaco", "monaco-base", "monaco-core"]),
        beside: files(["beside", "prose", "learn"]),
        panels: files(["panels"]),
        book: [
          ...files(["book", "pdfjs"]),
          ...Object.keys(bundle).filter((f) => /(pdf|renderer|recolor)\.worker/.test(f)),
        ],
      };
      this.emitFile({ type: "asset", fileName: "ahead.json", source: JSON.stringify(ahead) });
    },
  },
};
