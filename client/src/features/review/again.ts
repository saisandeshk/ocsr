// Building something again: its statement in front, the empty starter in the editor, and the earlier solution kept in
// the history of the file, to compare with when the tests pass.
import type { Rebuild } from "../../../../shared/review";
import type { Doc, Lang } from "../../../../shared/types";
import { langOf } from "../../../../shared/syntax";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { compareWith } from "../../ide/compare";
import { ide } from "../../ide/ide.svelte";
import { starters } from "../../ide/starters";
import { begin, begun } from "../lesson/begin";
import { fetchDoc, thing } from "../lesson/docs";
import { enter } from "../notes/place";
import { openDoc } from "../search/open";

import { review, solvedOn } from "./review.svelte";
const KEPT = "The one from ";
/** What its file held before anything was written. */
function starter(d: Doc, path: string) {
  const file = d.kind === "problem" ? d.files?.find((f) => f.role === "starter") : undefined;
  const own = file ?? d.files?.find((f) => f.path === "start." + path.split(".").pop());
  return own?.text ?? starters[langOf(path) as Lang]?.text ?? "";
}
export async function buildAgain(b: Rebuild) {
  const d = await fetchDoc(b.ref);
  const there = await api.get("/workspaces/" + b.workspace).then(
    () => true,
    () => false,
  );
  if (there) await enter(b.workspace, "ide");
  else await openDoc(b.ref);
  if (!desk.sources.some((s) => s.ref === b.ref)) await desk.add(thing(d));
  else desk.show(desk.sources.find((s) => s.ref === b.ref)!.id);
  const path = there && ide.known.has(b.path) ? b.path : begun(d);
  if (!path) await begin(d);
  else if (b.begun) await ide.open(path);
  else await ide.write({ [path]: starter(d, path) }, { over: true, why: KEPT + solvedOn(b.last), open: path });
  if (!b.begun) await api.post("/again", { ref: b.ref, do: "begin" });
  void review.look();
}
/** The solution from before, beside the new one. */
export async function compareAgain(path: string) {
  const { versions } = await api.get<{ versions: { id: number; why?: string | null }[] }>(
    `/history/${desk.ws!.id}?path=${encodeURIComponent(path)}`,
  );
  const v = versions.find((v) => v.why?.startsWith(KEPT));
  if (!v) return;
  const { text } = await api.get<{ text: string }>(`/history/${desk.ws!.id}/version/${v.id}`);
  compareWith("again:" + path, "Then and now", { path, left: { label: v.why!, text }, line: 1 });
}
