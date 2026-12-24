// Going back to where something came from.
import { placeOf, type Place } from "../../../../shared/notes";
import { desk, identify } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { go } from "../../core/router.svelte";
import { fail } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";

/** Resolves when a workspace is open: at once, or when it has been brought up. */
export const enter = (id: string, ready: "desk" | "ide" = "desk") => new Promise<void>((done) => { if (desk.ws?.id === id) return done(); const off = on(ready, (e) => { if (e.id === id) { off(); done(); } }); go("/w/" + id); });

/** The same page or the same video, whatever moment or passage the address names. */
const bare = (url = "") => { try { const u = new URL(url), id = u.hostname.endsWith("youtu.be") ? u.pathname.slice(1) : /(^|\.)youtube\.com$/.test(u.hostname) ? u.searchParams.get("v") : null; if (id) return "youtube:" + id; u.hash = ""; for (const k of ["t", "start"]) if (/vimeo|\.(mp4|webm|m4v|mov)$/.test(u.hostname + u.pathname)) u.searchParams.delete(k); return decodeURI(u.href).replace(/^https?:\/\/(www\.)?|\/$/g, ""); } catch { return url; } };

/** Opens what a link in a note points to, at the exact place. `quote` is the passage itself, when the note has it. */
export async function visit(href: string, o: { title?: string; quote?: string; workspace?: string } = {}) {
  try {
    const p = placeOf(href); if (!p) return; if (p.kind === "workspace") return go("/w/" + p.ref); if (o.workspace) await enter(o.workspace, p.kind === "code" ? "ide" : "desk"); if (!desk.ws) return;
    if (p.kind === "code") return await openFile(p, o.quote);
    const at = { ...p.at, ...(o.quote ? { find: o.quote } : {}) }; if (!p.url) return void desk.visit({ kind: p.kind, ref: p.ref, title: o.title || p.ref!.split("/").pop()! }, at);
    const s = (await identify(p.url)) || { kind: p.kind, url: p.url, title: "" }, same = desk.sources.find((x) => x.kind === s.kind && x.url && bare(x.url) === bare(p.url)), title = o.title || s.title;
    if (same) { desk.visit({ ...same, url: same.url }, { ...at, ...s.at }); return; } desk.visit({ ...s, title }, { ...at, ...s.at });
  } catch (e) { fail(e); }
}
/** Lines move while code is worked on, so the captured code is looked for first, nearest to where it was. */
async function openFile(p: Place, quote?: string) {
  let { line, endLine } = p.at; const first = quote?.split("\n").find((l) => l.trim())?.trim();
  if (line && first) { const text: string = await ide.text(p.ref).catch(() => ""), at = text.split("\n").flatMap((l, i) => (l.trim() === first ? [i + 1] : [])).sort((a, b) => Math.abs(a - line) - Math.abs(b - line))[0]; if (at) { endLine += at - line; line = at; } }
  await ide.open(p.ref!, line ? { line, endLine: endLine + 1, endColumn: 1 } : {});
}
