// Speaks to a language server of a desk as the editor does.
import type { Desk } from "./desk.ts";

export type Space = { id: string; dir: string };
/** Opens a file with this text. Nothing when the server is not on this machine yet: tests do not wait for it to be fetched. */
export async function speak(d: Desk, here: Space, name: string, path: string, languageId: string, text: string) {
  await d.api("PUT", `/workspaces/${here.id}/file/${path}`, { text });
  const uri = `file://${here.dir}/${path}`;
  const ws = new WebSocket(`${d.base.replace("http", "ws")}/ws/lsp/${here.id}/${name}`, {
    headers: { Authorization: "Bearer " + d.key },
  } as any);
  const wait = new Map<number, (r: any) => void>();
  const said: any[] = [];
  let next = 1;
  let version = 1;
  let phase = "";
  const hear = new Set<() => void>();
  ws.onmessage = (e) => {
    const m = JSON.parse(String(e.data));
    if (m.method === "ocsr/state") phase = m.params.phase;
    else if (m.method === undefined) {
      wait.get(m.id)?.(m);
      wait.delete(m.id);
    } else if (m.id !== undefined) ws.send(JSON.stringify({ jsonrpc: "2.0", id: m.id, result: null }));
    if (m.method) said.push(m);
    hear.forEach((f) => f());
  };
  await new Promise((ok, no) => {
    ws.onopen = ok;
    ws.onerror = no;
  });
  const send = (m: object) => ws.send(JSON.stringify({ jsonrpc: "2.0", ...m }));
  const until = <T>(f: () => T | undefined | false, ms = 20000) =>
    new Promise<T | null>((ok) => {
      const look = () => {
        const r = f();
        if (r) {
          clearTimeout(t);
          hear.delete(look);
          ok(r as T);
        }
      };
      const t = setTimeout(() => {
        hear.delete(look);
        ok(null);
      }, ms);
      hear.add(look);
      look();
    });
  const ready = await until(() => phase === "ready", 12000);
  if (!ready) {
    ws.close();
    return null;
  }
  send({ method: "textDocument/didOpen", params: { textDocument: { uri, languageId, version: 1, text } } });
  return {
    uri,
    ask: (method: string, line: number, character: number, more = {}) =>
      new Promise<any>((ok) => {
        wait.set(next, (r) => ok(r.result));
        send({
          id: next++,
          method: method.includes("/") ? method : "textDocument/" + method,
          params: { textDocument: { uri }, position: { line, character }, ...more },
        });
      }),
    problems: () =>
      until(
        () =>
          said.findLast(
            (m) =>
              m.method === "textDocument/publishDiagnostics" && m.params.uri === uri && m.params.diagnostics.length,
          )?.params.diagnostics,
      ),
    /** One that is like this, of the last ones said. */
    problem: (like: (x: any) => boolean) =>
      until(() =>
        said
          .findLast((m) => m.method === "textDocument/publishDiagnostics" && m.params.uri === uri)
          ?.params.diagnostics.find(like),
      ),
    /** The text is another now. */
    change: (now: string) => {
      text = now;
      send({
        method: "textDocument/didChange",
        params: { textDocument: { uri, version: ++version }, contentChanges: [{ text }] },
      });
    },
    save: () => send({ method: "textDocument/didSave", params: { textDocument: { uri }, text } }),
    /** Nothing is wrong any more. */
    clean: () =>
      until(() => {
        const last = said.findLast((m) => m.method === "textDocument/publishDiagnostics" && m.params.uri === uri);
        return last && !last.params.diagnostics.some((x: any) => x.severity < 4);
      }),
    close: () => ws.close(),
  };
}
export const labels = (r: any) => (r?.items ?? r ?? []).map((x: any) => x.label.trim().replace(/[(…].*$/, ""));
