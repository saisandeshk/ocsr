// What a window asks for next. It would ask one thing after another, and each question takes a way to the machine and back. So the
// server sends these answers along with the first one (server/along.ts, client/src/core/api.ts). Both sides have to say an address in
// the same words, and find them here. One that is missing or wrong costs nothing but the time it takes to ask.
import type { Workspace } from "./types.ts";
import { clipOf, clipUrl } from "./web.ts";

export const enc = (path: string) => path.split("/").map(encodeURIComponent).join("/");

/** The folders whose content is wanted, however large the tree is: those that are open, and where the tabs are. */
export function foldersOf(ide: Workspace["ide"]): string[] {
  const above = (p: string) => p.slice(0, Math.max(0, p.lastIndexOf("/")));
  const tabs: string[] = [...(ide.tabs || []), ...(ide.groups ?? []).flatMap((g: any) => g.tabs || [])];
  const open = Object.entries(ide.folders ?? {}).flatMap(([p, open]) => (open ? [p] : []));
  return [...new Set([...open, ...tabs.map(above)])].filter(Boolean);
}
export const treeOf = (id: string, folders: string[]) =>
  `/workspaces/${id}/tree${folders.length ? "?open=" + encodeURIComponent(JSON.stringify(folders)) : ""}`;

/** What the front page shows. */
export const front = ["/workspaces", "/progress", "/review", "/again", "/days", "/routes"];

/** What a workspace shows when it opens. `known`: this window has had it open before, and still has what was read in it. */
export function nextOf(w: Workspace, known = false): string[] {
  const { ide } = w;
  const files: string[] = (ide.groups?.length ? ide.groups : [ide])
    .slice(0, 2)
    .flatMap((g: any) => (g.active ? [g.active] : []));
  const s = w.sources.find((s) => s.id === w.active);
  const read: string[] = [];
  if (s?.ref && /^(lesson|exercise|problem|notebook)$/.test(s.kind))
    read.push(...(known ? [] : ["/doc/" + enc(s.ref)]), "/marks/" + enc(s.ref), "/begun/" + enc(s.ref));
  if (s?.ref && s.kind === "pdf") read.push("/library/" + s.ref);
  if (s?.ref && s.kind === "walk") read.push(`/walks/${w.id}/${s.ref}`);
  if (s?.ref && s.kind === "quiz") read.push(`/quiz/${w.id}/${s.ref}`);
  if (s?.ref && s.kind === "making") read.push("/made/making/" + s.ref);
  const clip = s?.kind === "video" && s.url ? clipOf(s.url) : null;
  if (clip?.id) {
    read.push("/web/video?url=" + encodeURIComponent(clipUrl({ ...clip, list: undefined })));
    if (clip.on === "youtube") read.push("/web/lines/" + clip.id);
  }
  return [
    ...(w.route ? ["/routes"] : []),
    ...["/workspaces", "/terminals/" + w.id, treeOf(w.id, foldersOf(ide).slice(-400)), `/workspaces/${w.id}/git`],
    ...files.map((f) => `/workspaces/${w.id}/file/${enc(f)}`),
    ...files.map((f) => `/check/${w.id}?path=${encodeURIComponent(f)}`),
    ...read,
  ];
}
