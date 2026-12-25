// What somebody wants to have, from how they write it.
/** The packages that lines such as "sudo apt install -y nasm gdb-multiarch" ask for. Null when there is anything else in them. */
export function packagesIn(lines: string[]): string[] | null {
  const out: string[] = [];
  for (const line of lines
    .join("\n")
    .replace(/\\\n/g, " ")
    .split(/\n|&&|;/)) {
    const words = line.trim().split(/\s+/);
    if (words[0] === "sudo") words.shift();
    if (!words[0] || line.trim().startsWith("#")) continue;
    if (!/^(apt|apt-get)$/.test(words[0])) return null;
    const rest = words.slice(1).filter((w) => !/^-/.test(w));
    if (rest[0] === "update" || rest[0] === "upgrade") continue;
    if (rest[0] !== "install" || rest.slice(1).some((p) => !/^[a-z\d][a-z\d+.-]+$/.test(p))) return null;
    out.push(...rest.slice(1));
  }
  return out.length ? [...new Set(out)] : null;
}

/** "ncurses", "ncurses.h", "<ncurses.h>", "-lncurses" and "#include <ncurses.h>" are all understood. */
export function wanted(q: string): { what: string; as: string }[] {
  const t = q
    .replace(/^#\s*include\s*/, "")
    .replace(/^[<"]|[>"]$/g, "")
    .trim();
  const many = packagesIn([t]);
  if (many) return [{ what: "=" + many.join(","), as: "Packages" }];
  if (!t || /\s/.test(t)) return [];
  if (/^-/.test(t)) return [{ what: t, as: "Library" }];
  if (/\.\w+$|\//.test(t)) return [{ what: t, as: "Header" }];
  return [
    { what: ":" + t, as: "Program" },
    { what: "-l" + t.replace(/^lib/, ""), as: "Library" },
    { what: "=" + t.toLowerCase(), as: "Package" },
  ];
}
