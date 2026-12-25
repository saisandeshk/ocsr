// The commands a project brings along, chosen by name and run in a terminal; the last one comes first.
import { SquareTerminal } from "@lucide/svelte";
import { fuzzy } from "../../../../shared/fuzzy";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { registerLookup, type Found } from "../../core/registry";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { terminals } from "../terminal/terminals.svelte";
import { brings, type Task } from "./brings";

const MOST = 12;

/** Of the folders around the file in front first, from the inside out, then of the others. */
async function tasks(): Promise<(Task & { of: string })[]> {
  const here = ide.active ?? "";
  const folder = (p: string) => p.slice(0, p.lastIndexOf("/") + 1);
  const near = (p: string) => (here.startsWith(folder(p)) ? folder(p).length : -p.split("/").length);
  const own = [...ide.known.keys()]
    .filter((p) => brings[p.split("/").pop()!] && !/(^|\/)(node_modules|build|target|dist|\.\w[^/]*)\//.test(p))
    .sort((a, b) => near(b) - near(a) || a.localeCompare(b))
    .slice(0, MOST);
  const lists = await Promise.all(
    own.map(async (p) => {
      const dir = folder(p);
      const text = await ide.text(p).catch(() => "");
      return brings[p.slice(dir.length)](text, (n) => ide.known.has(dir + n)).map((t) => ({
        ...t,
        line: dir ? `cd ${quote(dir.slice(0, -1))} && ${t.line}` : t.line,
        of: p,
      }));
    }),
  );
  const seen = new Set<string>();
  return lists.flat().filter((t) => !seen.has(t.line) && seen.add(t.line));
}
const quote = (p: string) => (/^[\w@%+=:,./-]+$/.test(p) ? p : `'${p.replaceAll("'", `'\\''`)}'`);

/** The terminal each command ran in last. */
const rooms = new Map<string, string>();
async function start(line: string) {
  const w = desk.ws!.id;
  await ide.saveAll();
  desk.set({ ide: { ...desk.ws!.ide, task: line } });
  await terminals.load();
  const old = terminals.list.find((t) => t.id === rooms.get(line));
  const type = async (text: string) => {
    await api.patch(`/terminals/${w}/${old!.id}`, { type: text });
  };
  if (!old) {
    // It runs in a shell of its own that stays, so that one can go on in it. The keyboard stays where it is.
    const name = line.replace(/^cd \S+ && /, "").slice(0, 40);
    const id = await terminals.open({ type: line + "\r", name, still: true });
    if (id) rooms.set(line, id);
    return ide.show("terminal");
  }
  terminals.pick(old.id, false);
  ide.show("terminal");
  const { busy } = await api.get<{ busy: string }>(`/terminals/${w}/${old.id}`);
  if (!busy) return type(line + "\r");
  toast(`${busy} is still running here`, {
    action: { label: "Start it again", run: () => type("\x03" + line + "\r") },
  });
}

registerLookup({
  id: "tasks",
  placeholder: "Find a command, or type any",
  find: async (q) => {
    const all = await tasks();
    const last = desk.ws?.ide.task as string | undefined;
    const i = all.findIndex((t) => t.line === last);
    if (last) all.unshift(i < 0 ? { line: last, of: "" } : all.splice(i, 1)[0]);
    const row = (t: { line: string; about?: string }, group: string, marks?: number[]): Found => ({
      title: t.line,
      note: t.about,
      icon: SquareTerminal,
      marks,
      group,
      run: () => start(t.line),
    });
    const own = q ? { line: q } : null;
    const list = all
      .map((t, k) => ({ t, k, f: q ? fuzzy(q, t.line) : { score: 0, marks: [] as number[] } }))
      .filter((x) => x.f)
      .sort((a, b) => b.f!.score - a.f!.score || a.k - b.k)
      .map(({ t, f }) => row(t, !q && t.line === last ? "Again" : t.of || "Again", f!.marks));
    // By score the groups would alternate; while searching one list is enough.
    if (q) for (const r of list) r.group = "Of this project";
    return own && !all.some((t) => t.line === q) ? [...list, row(own, "Any command")] : list;
  },
});
