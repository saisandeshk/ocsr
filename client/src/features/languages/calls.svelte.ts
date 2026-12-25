// Who calls a function and what it calls, or the types above and below a type: a tree whose next level is asked for when it is
// opened. The rows are kept flat, each with its depth.
import { on } from "../../core/events.svelte";
import { toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { around, kinds, symbols } from "../../ide/symbols";
import type { Connection } from "./connection";

type Place = { path: string; line: number; column: number };
export type Row = {
  id: string;
  depth: number;
  name: string;
  kind: string;
  /** Where the call stands, all of them; for the first row and for types, where it is written. */ at: Place[];
  /** The line of the first one. */ text?: string;
  /** Stands further up as well: a function that calls itself, by whatever way. */ again: boolean;
  open: boolean;
  /** Nothing is under it. */ bare?: boolean;
  item: any;
};
type What = "calls" | "types";

class Calls {
  what = $state<What>("calls");
  way = $state<"up" | "down">("up");
  rows = $state.raw<Row[]>([]);
  now = $state("");
  busy = $state(false);
  /** Counts what was asked, so that the list takes the keyboard each time. */
  asked = $state(0);
  private c: Connection | undefined;

  async ask(what: What) {
    const { languages } = await import("./languages.svelte");
    const doc = ide.tab?.doc;
    const at = ide.editor?.getPosition();
    if (!doc || !at) return;
    this.c = languages.main(doc.model);
    const kind = what === "calls" ? "Call" : "Type";
    if (!this.c) return void toast("The language server is still starting. Try again in a moment.");
    if (!this.c.caps[kind.toLowerCase() + "HierarchyProvider"])
      return void toast(`${this.c.name} cannot tell who calls what`, {
        action: {
          label: "Show every use",
          run: () => ide.editor?.trigger("calls", "editor.action.goToReferences", null),
        },
      });
    const item = async (line: number, column: number) =>
      (
        await this.c!.ask(`textDocument/prepare${kind}Hierarchy`, {
          textDocument: { uri: doc.model.uri.toString() },
          position: { line: line - 1, character: column - 1 },
        }).catch(() => null)
      )?.[0];
    let found = await item(at.lineNumber, at.column);
    if (!found) {
      // Not on a name: the function or type around the cursor is meant.
      const wanted = what === "calls" ? /^(function|method|constructor)$/ : /^(class|struct|interface|type)$/;
      const s = around(await symbols(doc), at.lineNumber).findLast((x) => wanted.test(x.kind));
      found = s && (await item(s.line, s.column));
    }
    if (!found) return void toast(`Put the cursor on ${what === "calls" ? "a function" : "a type"} first`);
    this.what = what;
    this.way = "up";
    this.rows = [this.row(found, "0", 0, [])];
    this.now = "0";
    this.asked++;
    ide.show(what);
    await this.toggle(this.rows[0]);
    // The type at the top: what is made from it is the question then.
    if (what === "types" && this.rows[0]?.bare) await this.turn("down");
  }
  /** The other way: what it calls instead of who calls it. */
  turn(way: "up" | "down") {
    this.way = way;
    const [first] = this.rows;
    this.rows = [{ ...first, open: false, bare: false }];
    this.now = "0";
    return this.toggle(this.rows[0]);
  }
  private place(uri: string, r: any): Place {
    const u = ide.monaco!.Uri.parse(uri);
    return { path: ide.pathOf(u) ?? u.path, line: r.start.line + 1, column: r.start.character + 1 };
  }
  private row(item: any, id: string, depth: number, above: Row[], sites?: any[]): Row {
    return {
      id,
      depth,
      name: item.name,
      kind: kinds[item.kind - 1] ?? "",
      at: (sites ?? [item.selectionRange]).map((r) => this.place(item.uri, r)),
      again: above.some(
        (a) =>
          a.item.uri === item.uri &&
          a.item.name === item.name &&
          a.item.selectionRange.start.line === item.selectionRange.start.line,
      ),
      open: false,
      item,
    };
  }
  async toggle(r: Row) {
    const i = this.rows.indexOf(r);
    if (i < 0 || r.bare) return;
    if (r.open) {
      let j = i + 1;
      while (this.rows[j]?.depth > r.depth) j++;
      if (this.now.startsWith(r.id + "/")) this.now = r.id;
      return void (this.rows = [...this.rows.slice(0, i), { ...r, open: false }, ...this.rows.slice(j)]);
    }
    this.busy = true;
    const up = this.way === "up";
    const method =
      this.what === "calls"
        ? `callHierarchy/${up ? "incoming" : "outgoing"}Calls`
        : `typeHierarchy/${up ? "super" : "sub"}types`;
    const got: any[] | null = await this.c!.ask(method, { item: r.item }).catch(() => null);
    this.busy = false;
    const k = this.rows.indexOf(r);
    if (k < 0) return; // folded, or another question was asked meanwhile
    const above = [r, ...this.rows.slice(0, k).filter((x) => r.id.startsWith(x.id + "/"))];
    const kids = await Promise.all(
      (got ?? []).map(async (x, n) => {
        const kid = this.row(x.from ?? x.to ?? x, `${r.id}/${n}`, r.depth + 1, above, x.from && x.fromRanges);
        const text = kid.at[0] && (await ide.text(kid.at[0].path).catch(() => ""));
        return { ...kid, text: text ? text.split("\n")[kid.at[0].line - 1]?.trim() : undefined };
      }),
    );
    const now = this.rows.indexOf(r);
    if (now < 0) return;
    this.rows = [
      ...this.rows.slice(0, now),
      { ...r, open: kids.length > 0, bare: !kids.length },
      ...kids,
      ...this.rows.slice(now + 1),
    ];
  }
  /** Goes there. Asked again for the same row, to its next place. */
  private turnOf = { id: "", n: 0 };
  show(r: Row, focus: boolean, beside = false) {
    const next = this.turnOf.id === r.id && !focus ? (this.turnOf.n + 1) % r.at.length : 0;
    const n = this.turnOf.id === r.id && focus ? this.turnOf.n : next;
    this.turnOf = { id: r.id, n };
    this.now = r.id;
    const { path, ...at } = r.at[n];
    return ide.open(path, { ...at, focus, beside, preview: !focus });
  }
  clear() {
    this.rows = [];
  }
}
export const calls = new Calls();
on("desk", () => calls.clear());
