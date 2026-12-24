// Changes that reach across files: a rename, a quick fix, an import that follows a moved file. Files whose text is loaded change
// in the editor; the others, tabs not looked at yet among them, change on disk. Either way one Undo takes it all back.
import type * as M from "monaco-editor/editor/editor.api.js";
import { ide } from "../../ide/ide.svelte";
import { fail, toast } from "../../core/toast.svelte";
import { edit } from "./convert";

type Change =
  { resource: M.Uri; textEdit: { range: M.IRange; text: string } } | { oldResource?: M.Uri; newResource?: M.Uri };
/** A server's edit in Monaco's form. */
export function fromServer(m: typeof M, e: any): M.languages.WorkspaceEdit {
  const uri = (u: string) => m.Uri.parse(u);
  const texts = (u: string, list: any[]) =>
    list.map((x) => ({ resource: uri(u), textEdit: edit(x), versionId: undefined }));
  if (!e.documentChanges)
    return { edits: Object.entries(e.changes || {}).flatMap(([u, list]) => texts(u, list as any[])) };
  return {
    edits: e.documentChanges.flatMap((d: any) =>
      d.kind === "create"
        ? [{ newResource: uri(d.uri) }]
        : d.kind === "delete"
          ? [{ oldResource: uri(d.uri) }]
          : d.kind === "rename"
            ? [{ oldResource: uri(d.oldUri), newResource: uri(d.newUri) }]
            : texts(d.textDocument.uri, d.edits),
    ),
  };
}

/** Applies an edit and says how many files changed. Throws, before anything changes, when it would touch a library. */
export async function apply(input: M.languages.WorkspaceEdit | Change[]) {
  const m = ide.monaco!;
  const changes = (Array.isArray(input) ? input : input.edits) as Change[];
  const texts = new Map<string, { range: M.IRange; text: string }[]>();
  const moves: [string, string][] = [];
  const gone: string[] = [];
  const made = new Set<string>();
  const path = (u: M.Uri) => {
    const p = ide.pathOf(u);
    if (p === null) throw new Error(`That would change ${u.path.split("/").pop()}, which is not in this workspace.`);
    return p;
  };
  for (const c of changes)
    if ("resource" in c) {
      const p = path(c.resource);
      texts.set(p, [...(texts.get(p) || []), c.textEdit]);
    } else if (c.oldResource && c.newResource) moves.push([path(c.oldResource), path(c.newResource)]);
    else if (c.newResource) {
      made.add(path(c.newResource));
      if (!texts.has(path(c.newResource))) texts.set(path(c.newResource), []);
    } else if (c.oldResource) gone.push(path(c.oldResource));

  const before = new Map<string, string>();
  const after = new Map<string, string>();
  const closed: Record<string, string> = {};
  const list = (es: { range: M.IRange; text: string }[]) =>
    es.map((e) => ({ range: m.Range.lift(e.range), text: e.text, forceMoveMarkers: true }));
  await Promise.all(
    [...texts]
      .filter(([p]) => !ide.model(p))
      .map(async ([p, es]) => {
        const text = made.has(p) ? "" : await ide.text(p);
        const scratch = m.editor.createModel(text);
        scratch.applyEdits(list(es));
        before.set(p, text);
        after.set(p, (closed[p] = scratch.getValue()));
        scratch.dispose();
      }),
  );
  for (const [p, es] of texts) {
    const model = p in closed ? null : ide.model(p);
    if (!model) continue;
    before.set(p, model.getValue());
    model.pushStackElement();
    model.pushEditOperations([], list(es), () => null);
    model.pushStackElement();
    after.set(p, model.getValue());
  }
  if (Object.keys(closed).length) await ide.write(closed, { open: false, over: true });
  for (const [from, to] of moves) await ide.act({ do: "move", path: from, to });
  for (const p of gone) await ide.act({ do: "delete", path: p });

  const n = after.size;
  if (n > 1 || (n === 1 && !after.has(ide.active || "")))
    toast(
      n === 1 ? `Changed ${[...after.keys()][0]}` : `Changed ${n} files`,
      moves.length + gone.length + made.size
        ? {}
        : { ms: 12000, action: { label: "Undo", run: () => void undo(before, after).catch(fail) } },
    );
  return n;
}
/** Back to how it was, except where someone has gone on writing since. */
async function undo(before: Map<string, string>, after: Map<string, string>) {
  const kept: string[] = [];
  const back: Record<string, string> = {};
  for (const [p, text] of before) {
    const model = ide.model(p);
    if ((model ? model.getValue() : await ide.text(p)) !== after.get(p)) kept.push(p);
    else if (model) {
      model.pushStackElement();
      model.pushEditOperations([], [{ range: model.getFullModelRange(), text }], () => null);
      model.pushStackElement();
    } else back[p] = text;
  }
  if (Object.keys(back).length) await ide.write(back, { open: false, over: true });
  if (kept.length) toast(`${kept.join(", ")} changed since, and was left alone`);
}
