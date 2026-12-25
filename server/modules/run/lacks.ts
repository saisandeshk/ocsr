// What a C or C++ program wants that this machine does not have, from what the compiler and the linker say about it.
import { libraryOf } from "../../headers.ts";

/** The first thing missing: a header as the program names it ("readline/readline.h"), a library ("-lfoo"), all of C for 32-bit
 *  machines ("-m32", "-m32++"), or a program that a Makefile starts (":nasm"). A file of the project that is not there is the
 *  reader's own business. */
export function lacks(said: string): string | undefined {
  const text = said.replace(/\x1b\[[\d;]*[mK]/g, "").replace(/\r/g, "");
  const m =
    /fatal error: (?:'([^']+)' file not found|([\w+.-]+(?:\/[\w+.-]+)*): No such file or directory)\n(?:\s*\d+ \|)?\s*#\s*include\s*([<"])/.exec(
      text,
    );
  const header = m && (m[1] ?? m[2]);
  const small = /\bg\+\+|\bc\+\+|\.(cc|cpp|cxx)\b|bits\/c\+\+/.test(text) ? "-m32++" : "-m32";
  // The C library is there, but not the half of it that such a program needs.
  if (
    header &&
    /^(bits\/(libc-header-start|c\+\+config)\.h|gnu\/stubs(-32)?\.h|sys\/cdefs\.h|asm\/\w+\.h)$/.test(header)
  )
    return small;
  if (/skipping incompatible \S*libgcc\.a|cannot find (Scrt1|crt1|crti)\.o/.test(text)) return small;
  if (header) return m![3] === "<" || (header.includes("/") && libraryOf(header)) ? header : undefined;
  const lib = /cannot find -l([\w+.-]+?):? ?(?:No such file|$)/m.exec(text)?.[1];
  if (lib) return "-l" + lib;
  const program =
    /^make(?:\[\d+\])?: ([\w.+-]+): No such file or directory$/m.exec(text)?.[1] ??
    /^(?:\/bin\/)?(?:ba|da)?sh: (?:line )?(?:\d+: )?([\w.+-]+): (?:command )?not found$/m.exec(text)?.[1];
  return program && ":" + program;
}
