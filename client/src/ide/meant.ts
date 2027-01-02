// Which suggestion is meant while a name is typed. Monaco puts first what fits the letters best, and to it the `convert` of some library
// fits better than one's own `convert_binary`. Here what is at hand comes before whatever would bring an import, and of that only
// what nobody could mean otherwise is taken by Tab and Enter. The rest stands in the list for whoever goes down to it.
import type { Whose } from "../../../shared/lsp.ts";
import { begun, ordinary } from "../../../shared/ordinary.ts";

/** An entry of Monaco's list. `word`: the letters that it was found for. */
export type Entry = {
  word?: string;
  textLabel: string;
  completion: { whose?: Whose; filterText?: string; kind: number };
};
const SNIPPET = 28;
const nameOf = (i: Entry) => i.completion.filterText ?? i.textLabel;
/** Whether it would bring an import. */
export const strange = ({ completion: { whose } }: Entry) => !!whose && whose !== "own";

/** Whether an import is clearly meant by these letters. Of a word like `data` it is not, also not when `dataclass` begins with it. */
function clear(name: string, typed: string, whose?: Whose) {
  if (whose === "any" || !name.startsWith(typed) || (typed.length < 2 && typed !== name)) return false;
  if (whose === "maybe") return typed === name ? !ordinary.has(name) : !begun(typed);
  return typed === name || !ordinary.has(typed);
}
/** Whether Tab and Enter take it when it stands first. Of a whole word like `node` they make no `NotADirectoryError`, which only has these
 *  letters in it, and of `data` not the snippet for a dataclass. */
export function chosen(i: Entry) {
  const [name, typed = "", { whose, kind }] = [nameOf(i).replace(/^\W+/, ""), i.word, i.completion];
  if (strange(i)) return clear(name, typed, whose);
  if (whose === "own" || !ordinary.has(typed) || name.toLowerCase() === typed) return true;
  return kind !== SNIPPET && name.startsWith(typed);
}

/** Whether a part of a name begins so: "binary" in `convert_binary`, "Loader" in `DataLoader`. */
function inside(name: string, typed: string) {
  for (let at = name.indexOf(typed, 1); at > 0; at = name.indexOf(typed, at + 1))
    if (name[at - 1] === "_" || /[a-z\d][A-Z]/.test(name.slice(at - 1, at + 1))) return true;
  return false;
}
/** Where it belongs in a list that has imports in it, 0 being the top. What is at hand and only has the letters in it, `square_root` for
 *  `sqrt`, comes after an import that is clearly meant. */
function rank(i: Entry) {
  const [name, typed = "", { whose, kind }] = [nameOf(i), i.word, i.completion];
  if (strange(i)) {
    if (clear(name, typed, whose)) return name === typed ? 1 : whose === "known" ? 3 : 4;
    return name === typed ? 6 : whose === "any" ? 8 : 7;
  }
  if (kind === SNIPPET) return name === typed ? 0 : 5;
  if (name.startsWith(typed)) return 0;
  return whose === "own" && (inside(name, typed) || name.toLowerCase().startsWith(typed)) ? 2 : 5;
}
/** Puts the lists of Monaco in this order. Those in which nothing brings an import stay as they are. */
export function order(model: { prototype: any; _compareCompletionItems(a: any, b: any): number }) {
  let ranks: Map<Entry, number> | undefined;
  const of = (i: Entry) => ranks!.get(i) ?? (ranks!.set(i, rank(i)), ranks!.get(i)!);
  const compare = model._compareCompletionItems;
  model._compareCompletionItems = (a, b) => (ranks && of(a) - of(b)) || compare(a, b);
  const make = model.prototype._createCachedState;
  model.prototype._createCachedState = function () {
    ranks = this._items.some(strange) ? new Map() : undefined;
    make.call(this);
    ranks = undefined;
  };
}
