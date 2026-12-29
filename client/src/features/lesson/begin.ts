// Starting an exercise or a problem: its files in the workspace, open and ready to write in.
import { langOf } from "../../../../shared/syntax";
import type { Doc, Lang } from "../../../../shared/types";
import { api, enc } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { prefs } from "../../core/prefs.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { blank, starters } from "../../ide/starters";

const ENDS: Partial<Record<Lang, string>> = {
  c: "c",
  cpp: "cpp",
  rust: "rs",
  python: "py",
  zig: "zig",
  go: "go",
  javascript: "js",
  typescript: "ts",
  java: "java",
  bash: "sh",
};
/** What an exercise with tests begins with: the names they call. */
const startOf = (d: Doc, l: Lang) => d.files?.find((f) => f.path === `start.${ENDS[l]}`)?.text;
/** The languages an exercise can be done in: first the one its tests are made for, then those it was written for. */
export function langsOf(d: Doc): Lang[] {
  const said = /<p class="platform">([^<]*)/.exec(d.html)?.[1] ?? "";
  const own: Lang[] = [];
  const all: [RegExp, Lang][] = [
    [/\bC\+\+/, "cpp"],
    [/\bC(?:1\d|2\d|99)?\b(?!\+)/, "c"],
    [/Rust/, "rust"],
    [/Python/, "python"],
    [/Zig/, "zig"],
    [/\bGo\b/, "go"],
    [/TypeScript/, "typescript"],
    [/JavaScript/, "javascript"],
    [/shell|bash/i, "bash"],
  ];
  for (const [re, l] of all) if (re.test(said)) own.push(l);
  const mine = prefs.lang as Lang;
  const ready = (Object.keys(ENDS) as Lang[]).filter((l) => startOf(d, l));
  // The desk's own exercises are made for the languages they begin in: their tests call the functions of the starter.
  if (d.course === "desk" && ready.length) return ready;
  return [
    ...new Set<Lang>([...ready, ...own, ...(ENDS[mine] ? [mine] : []), "c", "cpp", "rust", "python", "zig", "go"]),
  ];
}
/** The language a page is about: that of its exercise, or of most of its programs. */
export function tongue(d: Doc): string {
  if (d.kind === "exercise") return langsOf(d)[0];
  const first = d.files?.find((f) => f.role === "starter");
  if (first) return langOf(first.path);
  if (d.notebook) return d.notebook.lang;
  const count = new Map<string, number>();
  for (const c of d.cells) if (c.mode !== "show") count.set(c.lang, (count.get(c.lang) ?? 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1])[0]?.[0] ?? "";
}
const stem = (s: string) => s.split("/").pop()!;
/** Where its files live. Steps of one project share a folder, so that the last can use the ones before it. */
export const folderOf = (d: Doc) =>
  d.kind === "problem"
    ? `practice/${stem(d.ref).replace(/^problem-/, "")}`
    : `projects/${stem(d.part && d.part !== d.ref ? d.part : d.ref)}`;
/** The file you write in, if you have begun. */
export function begun(d: Doc): string | null {
  const dir = folderOf(d);
  void ide.tree;
  if (d.kind === "problem") {
    const f = d.files?.find((x) => x.role === "starter");
    return f && ide.known.has(`${dir}/${f.path}`) ? `${dir}/${f.path}` : null;
  }
  const name = d.part && d.part !== d.ref ? stem(d.ref) : "main";
  return (
    Object.values(ENDS)
      .map((e) => `${dir}/${name}.${e}`)
      .find((p) => ide.known.has(p)) ?? null
  );
}
/** The place to write at, with what is to be replaced selected. In Vim a selection would be another mode. */
export function place(text: string) {
  const b = blank(text);
  return (b && prefs.vim ? { line: b.line, column: b.column } : b) ?? {};
}
export async function begin(d: Doc, lang?: Lang) {
  const had = begun(d);
  if (had) return ide.open(had);
  if (!desk.ws) return;
  const dir = folderOf(d);
  if (d.kind === "problem") {
    const files = Object.fromEntries((d.files ?? []).map((f) => [`${dir}/${f.path}`, f.text]));
    const first = d.files?.find((f) => f.role === "starter");
    await ide.write(files, { open: false });
    if (first) await ide.open(`${dir}/${first.path}`, place(first.text));
    return;
  }
  const l = lang ?? langsOf(d)[0];
  // So that the first Check has something to say.
  const given = startOf(d, l);
  const path = `${dir}/${d.part && d.part !== d.ref ? stem(d.ref) : "main"}.${ENDS[l] ?? "txt"}`;
  const s = starters[l];
  if (d.data) await api.post("/given/" + desk.ws.id, { ref: d.ref });
  await ide.write({ [path]: given ?? s?.text ?? "" }, { open: false });
  await ide.open(path, given ? place(given) : s?.at ? { line: s.at[0], column: s.at[1] } : {});
}

/** What its file held before anything was written in it. */
function empty(d: Doc, path: string) {
  const own =
    d.kind === "problem"
      ? d.files?.find((f) => f.role === "starter")
      : d.files?.find((f) => f.path === "start." + path.split(".").pop());
  return own?.text ?? starters[langOf(path) as Lang]?.text ?? "";
}
/** From the beginning once more. What was there stays in the history of the file, and one press brings it back. */
export async function startOver(d: Doc) {
  const path = begun(d);
  if (!path) return begin(d);
  const old = (await ide.text(path)) ?? "";
  const text = empty(d, path);
  if (old === text) return ide.open(path, place(text));
  await ide.write({ [path]: text }, { over: true, open: path, why: "Before it was started over" });
  await ide.open(path, place(text));
  toast("It begins again from the empty file", {
    action: { label: "Undo", run: () => void ide.write({ [path]: old }, { over: true, open: path }).catch(fail) },
  });
}

export type Begun = { workspace: string; name: string; path: string; at: number };
/** Another workspace in which it was begun: on a route, or at its station. */
export const elsewhere = async (ref: string) =>
  (await api.get<Begun[]>("/begun/" + enc(ref))).find((x) => x.workspace !== desk.ws?.id);
/** Goes on here with what was written there. The file over there stays as it is. */
export async function takeOver(d: Doc, from: Begun) {
  const text = await api.get<{ text: string }>(`/workspaces/${from.workspace}/file/${enc(from.path)}`);
  await begin(d, langOf(from.path) as Lang);
  const here = begun(d);
  if (here) await ide.write({ [here]: text.text }, { over: true, open: here, why: `From ${from.name}` });
}
