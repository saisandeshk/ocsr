// A value in the fewest words that tell a reader what it is. Addresses say nothing, so a pointer says what it leads to.
import type { Obj, State, Value } from "../../../../shared/trace/timeline";

export type Said = { text: string; tone?: "none" | "bad" | "faint" | "to" };

const short = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1) + "…" : s);
/** The name of a part inside an object: "a[2]", "list.next". */
export function partOf(o: Obj, into: string | undefined): string {
  const own = o.name ?? "";
  if (!into || into === o.value.place) return own;
  const seek = (v: Value, path: string, depth: number): string | null => {
    for (const x of v.items ?? []) {
      const at = v.kind === "array" || v.kind === "text" ? `${path}[${x.name}]` : path ? `${path}.${x.name}` : x.name;
      if (x.place === into) return at;
      const inner = depth < 3 ? seek(x, at, depth + 1) : null;
      if (inner) return inner;
    }
    return null;
  };
  return seek(o.value, own, 0) ?? own;
}
export function said(v: Value, s: State, most = 60): Said {
  if (!v.set && !v.items) return { text: "not set yet", tone: "faint" };
  if (v.kind !== "pointer")
    return {
      text: short(v.means ? `${v.text} ${v.means}` : v.text, most),
      tone: v.kind === "none" ? "none" : undefined,
    };
  const to = v.to;
  if (!to || to.state === "null") return { text: /^(empty|None)$/.test(v.text) ? v.text : "NULL", tone: "none" };
  if (to.state === "function" || v.text.startsWith('"')) return { text: short(v.text, most) };
  if (to.state === "freed") return { text: "freed memory", tone: "bad" };
  if (to.state === "gone") return { text: "a variable that is gone", tone: "bad" };
  if (to.state === "wild") return { text: "nowhere sensible", tone: "bad" };
  const o = s.objects.find((x) => x.id === to.id);
  if (!o) return { text: v.text, tone: "faint" };
  if (to.state === "end") return { text: `the end of ${o.name ?? "it"}`, tone: "to" };
  const part = partOf(o, to.into);
  return { text: part && (o.name || to.into) && part !== o.name ? part : short(o.value.text, most), tone: "to" };
}
