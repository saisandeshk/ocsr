// New files: from a language, from a template, by name, or out of pasted code.
import { FilePlus, FileText } from "@lucide/svelte";
import { langName, langOf, langSign } from "../../../shared/syntax";
import { prefs, setPref } from "../core/prefs.svelte";
import { registerLookup, type Found } from "../core/registry";
import { run } from "../core/commands.svelte";
import { fail, toast } from "../core/toast.svelte";
import type { Item } from "../ui/Menu.svelte";
import { ide } from "./ide.svelte";
import { guess, starters, templates, type Starter } from "./starters";
import { bring } from "./upload";

/** main.c, then main-2.c when that is taken. */
export const free = (name: string) => {
  let out = name;
  for (let n = 2; ide.known.has(out); n++) out = name.replace(/(\.[^./]+)?$/, `-${n}$1`);
  return out;
};
export async function create(s: Starter, lang = langOf(s.name)) {
  const name = free(s.name);
  ide.ahead.expect(name);
  if (starters[lang] && lang !== "notebook") setPref("lang", lang);
  try {
    await ide.write({ [name]: s.text }, { open: false });
    await ide.open(name, s.at ? { line: s.at[0], column: s.at[1] } : {});
    return name;
  } catch (e) {
    ide.ahead.end(name);
    fail(e);
  }
}
const forLang = (lang: string) => templates.filter((t) => t.for.includes(lang));
export const fresh = (): Item[] => [
  { label: "New file", icon: FilePlus, keys: "Mod+Alt+N", run: () => run("file.new") },
  "line",
  ...Object.keys(starters)
    .slice(0, 9)
    .concat("notebook")
    .map((l) => ({
      label: langName[l] || l,
      note: starters[l].name,
      checked: l === prefs.lang,
      run: () => void create(starters[l], l),
    })),
  ...(forLang(prefs.lang).length
    ? [{ heading: "Templates" }, ...forLang(prefs.lang).map((t) => ({ label: t.title, run: () => void create(t) }))]
    : []),
  { label: "All templates", run: () => run("palette.open", "", "templates") },
];
const template = (t: (typeof templates)[number]): Found => ({
  title: t.title,
  note: t.name,
  sign: langSign[langOf(t.name)],
  run: () => void create(t),
});
registerLookup({
  id: "templates",
  placeholder: "Find a template",
  none: "No template like that.",
  find: (q) =>
    templates
      .filter((t) =>
        q
          .toLowerCase()
          .split(/\s+/)
          .every((w) => (t.title + " " + t.for.join(" ")).toLowerCase().includes(w)),
      )
      .sort((a, b) => Number(b.for.includes(prefs.lang)) - Number(a.for.includes(prefs.lang)))
      .map(template),
});
// A name makes that file. Folders in it are made too.
registerLookup({
  id: "new",
  placeholder: "Name the file, such as src/list.c",
  none: "That is not a name.",
  find: (q) => {
    const name = q.trim().replace(/^\/+/, "");
    if (!name)
      return [
        ...Object.keys(starters).map((l): Found => ({
          title: starters[l].name,
          note: langName[l],
          sign: langSign[l],
          run: () => void create(starters[l], l),
        })),
      ];
    if (name.endsWith("/") || name.split("/").some((p) => !p.trim() || p === ".." || p === ".")) return [];
    if (ide.known.has(name))
      return [{ title: `Open ${name}`, note: "It is already here", icon: FileText, run: () => ide.open(name) }];
    const lang = langOf(name);
    const s = starters[lang];
    const here = (text: string, at?: [number, number]) => create({ name, text, at });
    const plain = /\.h(pp)?$/.test(name) || !s?.text || lang === "notebook" ? undefined : s;
    // The first file of a language, and one called main, are programs. The others are their parts.
    const program =
      /(^|\/)(main|index|app|test)\b[^/]*$/i.test(name) || !ide.files().some((f) => langOf(f.path) === lang);
    const row = (title: string, s?: Starter): Found => ({
      title,
      note: lang === "text" ? "" : langName[lang],
      sign: langSign[lang],
      icon: FilePlus,
      run: () => void here(s?.text ?? "", s?.at),
    });
    return [
      ...(!plain
        ? [row(`Create ${name}`, lang === "notebook" ? s : undefined)]
        : program
          ? [row(`Create ${name}`, plain), row(`Create ${name}, empty`)]
          : [row(`Create ${name}`), row(`Create ${name}, with a program to start from`, plain)]),
      ...forLang(lang)
        .filter((t) => langOf(t.name) === lang && t.name.endsWith(".h") === name.endsWith(".h"))
        .map((t): Found => ({
          title: `Create ${name}: ${t.title}`,
          sign: langSign[lang],
          run: () =>
            void here(t.text.replaceAll("LIST_H", name.split("/").pop()!.toUpperCase().replace(/\W/g, "_")), t.at),
        })),
    ];
  },
});

/** Pasting where no file is open makes one, named after what was pasted. */
export async function paste(e: ClipboardEvent) {
  const d = e.clipboardData;
  if (!d) return;
  if (d.files.length) {
    e.preventDefault();
    const made = await bring(d, "");
    if (made.length) await ide.open(made[0]);
    return;
  }
  const text = d.getData("text/plain");
  if (!text.trim() || /^\s*https?:\/\/\S+\s*$/.test(text)) return;
  e.preventDefault();
  const s = guess(text);
  const lines = s.text.split("\n");
  const name = await create({ ...s, at: [lines.length, lines.at(-1)!.length + 1] });
  if (name) toast(`Pasted into ${name}`, { action: { label: "Rename", run: () => run("files.rename", name) } });
}
