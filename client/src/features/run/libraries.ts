// Programs and libraries that this machine lacks: the desk gets them for itself, without an administrator (server/libs.ts).
import { LibraryBig } from "@lucide/svelte";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { on } from "../../core/events.svelte";
import { registerLookup, type Found } from "../../core/registry";
import { change, dismiss, fail, toast } from "../../core/toast.svelte";
import { wanted } from "./packages";
import { amount } from "./words";

/** `what`: a header as a program names it, "-lname", "-m32", ":program" or "=package,package". `told` hears how far it is. */
export async function getLibrary(what: string, told: (said: string, share?: number) => void) {
  const off = on("libs", (e: { what: string; phase: string; got?: number; total?: number }) => {
    if (e.what !== what) return;
    if (e.phase === "fetching") told(`${amount(e.got!)} of ${amount(e.total!)}`, e.got! / e.total!);
    else if (e.phase === "unpacking") told("Unpacking");
  });
  try {
    return await api.post<{ package?: string }>("/libs/add", { what });
  } finally {
    off();
  }
}
const named = (what: string) => {
  const all = what.replace(/^(-l|[:=])/, "").split(",");
  return all.length > 1 ? `${all.length} packages` : all[0];
};
/** The same with a message that says how far it is. Whether it is here now. */
export async function get(what: string): Promise<boolean> {
  const name = named(what);
  const id = toast(`Looking for ${name}`, { stay: true });
  try {
    await getLibrary(what, (said, share) => change(id, { text: `Getting ${name}: ${said}`, share }));
    toast(`${name} ${what.includes(",") ? "are" : "is"} here, for you alone`);
    return true;
  } catch (e) {
    fail(e);
    return false;
  } finally {
    dismiss(id);
  }
}

/** What this account may do, asked once. */
let rights: Promise<{ able: boolean; admin: boolean }> | undefined;
export const mayGet = async () => {
  const { able, admin } = await (rights ??= api.get("/libs")).catch(() => ({ able: false, admin: true }));
  return able && !admin;
};
registerLookup({
  id: "libraries",
  placeholder: "A program, a library or a header: valgrind, -lgmp, readline/readline.h",
  none: "Write it as you would in a terminal or in a program.",
  find: (q) =>
    wanted(q).map(({ what, as }): Found => ({
      title: `Get ${named(what)}`,
      note: `${as}, for you alone`,
      icon: LibraryBig,
      run: () => get(what),
    })),
});
command({
  id: "run.library",
  title: "Get a program or a library",
  also: "apt install package header dev missing sudo valgrind",
  group: "Code",
  icon: LibraryBig,
  run: () => run("palette.open", "", "libraries"),
});
