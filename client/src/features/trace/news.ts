// What the last line did, in a few words: "i = 3, a[2] = 7".
import type { State, Value } from "../../../../shared/trace/timeline";
import { said } from "./say.ts";

export function news(s: State, changed: Set<string>, c: boolean): string {
  const out: string[] = [];
  const seen = new Set<string>();
  const names = new Map<string, string>();
  for (const f of s.frames) for (const v of f.vars) if (v.to?.id && !names.has(v.to.id)) names.set(v.to.id, v.name);
  const look = (v: Value, path: string, depth: number) => {
    if (out.length > 3 || seen.has(v.place)) return;
    if (v.items && v.kind !== "text") {
      if (depth < 4)
        for (const x of v.items)
          look(
            x,
            v.kind === "array"
              ? `${path}[${x.name}]`
              : v.kind === "table"
                ? `${path}[${x.name}]`
                : v.kind === "struct"
                  ? `${path}${path ? (c && depth === 0 && v.place.startsWith("b") ? "->" : ".") : ""}${x.name}`
                  : path,
            depth + 1,
          );
      return;
    }
    if (changed.has(v.place)) {
      seen.add(v.place);
      const text = said(v, s, 24).text;
      out.push(path.endsWith("[]") ? `${path.slice(0, -2)} gets ${text}` : `${path} = ${text}`);
    }
  };
  s.frames[0]?.vars.forEach((v) => look(v, v.name, 0));
  s.globals.forEach((v) => look(v, v.name, 0));
  for (const o of s.objects) {
    const name = o.name ?? names.get(o.id);
    if (name) look(o.value, name, 0);
  }
  s.frames.slice(1).forEach((f) => f.vars.forEach((v) => look(v, v.name, 0)));
  return out.slice(0, 3).join(", ") + (out.length > 3 ? ", …" : "");
}
