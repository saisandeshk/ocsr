// Libraries for C and C++ that this machine lacks: the desk gets them for itself (server/libs.ts).
import { LibraryBig } from "@lucide/svelte";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { on } from "../../core/events.svelte";
import { registerLookup } from "../../core/registry";
import { fail, toast, change, dismiss } from "../../core/toast.svelte";
import { amount } from "./words";

/** `what`: a header as a program names it, "-lname", or "-m32". `told` hears how far it is. */
export async function getLibrary(what: string, told: (said: string) => void) {
  const off = on("libs", (e: { what: string; phase: string; got?: number; total?: number }) => {
    if (e.what !== what) return;
    if (e.phase === "fetching") told(`${amount(e.got!)} of ${amount(e.total!)}`);
    else if (e.phase === "unpacking") told("Unpacking it");
  });
  try {
    return await api.post<{ package?: string }>("/libs/add", { what });
  } finally {
    off();
  }
}

/** "ncurses", "ncurses.h", "<ncurses.h>", "-lncurses" and "#include <ncurses.h>" are all understood. */
export const asked = (q: string) => {
  const t = q
    .replace(/^#\s*include\s*/, "")
    .replace(/^[<"]|[>"]$/g, "")
    .trim();
  return !t || /\s/.test(t) ? "" : /^-|\.\w+$|\//.test(t) ? t : "-l" + t.replace(/^lib/, "");
};
registerLookup({
  id: "libraries",
  placeholder: "A header or a library: readline/readline.h, ncurses, -lgmp",
  none: "Write it as a program names it, such as SDL2/SDL.h.",
  find: (q) => {
    const what = asked(q);
    return what
      ? [
          {
            title: `Get ${what.startsWith("-l") ? what.slice(2) : what}`,
            note: "From the system's packages, for you alone",
            icon: LibraryBig,
            run: async () => {
              const id = toast(`Looking for ${what}`, { stay: true });
              try {
                const { package: name } = await getLibrary(what, (said) => change(id, { text: `${what}: ${said}` }));
                toast(
                  name
                    ? `${name} is here. Programs find it from now on.`
                    : `${what} was here already, and is found now`,
                );
              } catch (e) {
                fail(e);
              } finally {
                dismiss(id);
              }
            },
          },
        ]
      : [];
  },
});
command({
  id: "run.library",
  title: "Get a library for C or C++",
  also: "apt install package header dev missing sudo",
  group: "Code",
  icon: LibraryBig,
  run: () => run("palette.open", "", "libraries"),
});
