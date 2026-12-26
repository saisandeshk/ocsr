// The first step of help: the first test that fails, in words.
import type { Checked } from "../../../../shared/practice";

/** What does not hold, "Take finds a track by its title", and in a sentence what came back instead. */
export type Clue = { name: string; says?: string };
const LONG = 64;
/** Where something lies in memory is another place each time, and says nothing. Behind its name, `&row[2] (0x7ffc…)`, it is left out. */
const plain = (s: string) =>
  s
    .replace(/ \(0x[0-9a-f]{6,}\)$/, "")
    .replace(/<(function|class|bound method) [^>]*>/g, "a $1")
    .replace(/\b0x[0-9a-f]{6,}\b/g, "an address")
    .replace(/\s+\w+, shape \(.*\)$/, "");
/** As code in a sentence. Nothing where it is too long for one. */
const code = (s?: string | null) => {
  const t = plain(s ?? "").trim();
  if (!t || t.length > LONG || /[\n`]/.test(t)) return;
  return t === "an address" ? t : `\`${t}\``;
};
/** What came back beside what should have, by how the test compared the two. */
function beside(op: string, got: string, want: string) {
  const has = { "<": "less than", "<=": "at most", ">": "more than", ">=": "at least", in: "in" }[op];
  if (has) return `gives ${got}, and that has to be ${has} ${want}`;
  if (op === "!=") return `gives ${got}, and that is what it must not give`;
  const verb = /^(prints|says|ends|leaves)/.test(op) ? op.split(",")[0] : "gives";
  return `${verb} ${got} and not ${want}`;
}
export function clueOf(r?: Checked): Clue | undefined {
  const t = r?.results.find((x) => x.ok === false);
  if (!t) return;
  const [call, got, want, error] = [t.call, t.got, t.want, t.got === undefined ? t.error : ""].map(code);
  // Two that look alike here differ in what was left out.
  const says = error
    ? `${call ?? "It"} stops with ${error}.`
    : got && want && (got !== want || t.op === "!=")
      ? `${call ?? "It"} ${beside(t.op ?? "", got, want)}.`
      : call && (t.returned && code(t.returned) ? `${call} gives ${code(t.returned)}.` : `It goes wrong with ${call}.`);
  return { name: plain(t.name).slice(0, 160), says };
}
