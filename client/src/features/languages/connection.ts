// One conversation with one language server. The desk's own server sits in between: it introduces us, keeps the language
// server running through reloads and dropped tunnels, and shares it with other windows.
import type * as M from "monaco-editor/editor/editor.api.js";
import { protocolName } from "../../../../shared/lsp";
import { langOf } from "../../../../shared/syntax";
import { socket } from "../../core/line";

type Reply = { result?: any; error?: { code: number; message: string } };
export class Connection {
  readonly name: string;
  readonly workspace: string;
  caps: any = null;
  docs = new Map<M.editor.ITextModel, M.IDisposable>();
  problems = new Map<string, any[]>();
  private ws?: WebSocket;
  private heard: (method: string, params: any) => unknown;
  private asked = new Map<number, (r: Reply) => void>();
  private next = 1;
  private tries = 0;
  private timer = 0;
  private over = false;

  constructor(name: string, workspace: string, heard: (method: string, params: any) => unknown) {
    this.name = name;
    this.workspace = workspace;
    this.heard = heard;
    this.connect();
  }
  private connect() {
    const ws = (this.ws = socket(`/ws/lsp/${this.workspace}/${this.name}`));
    ws.onopen = () => {
      this.tries = 0;
      for (const m of this.docs.keys()) this.opened(m);
    };
    ws.onmessage = (e) => void this.take(JSON.parse(e.data));
    ws.onclose = (e) => {
      this.drain();
      if (this.over || e.code === 4004) return;
      this.heard("ocsr/state", { phase: "starting", message: "Reconnecting" });
      this.timer = window.setTimeout(() => this.connect(), Math.min(8000, 300 * 1.7 ** this.tries++));
    };
  }
  /** Try now instead of waiting: the network is back. */
  wake() {
    if (this.ws?.readyState === 3 && !this.over) {
      clearTimeout(this.timer);
      this.connect();
    }
  }
  close() {
    this.over = true;
    clearTimeout(this.timer);
    this.drain();
    for (const d of this.docs.values()) d.dispose();
    this.docs.clear();
    this.ws?.close();
  }
  private drain() {
    const all = [...this.asked.values()];
    this.asked.clear();
    all.forEach((f) => f({ result: null }));
  }

  private async take(m: Reply & { id?: number | string; method?: string; params?: any }) {
    if (m.method === undefined) {
      const f = this.asked.get(m.id as number);
      this.asked.delete(m.id as number);
      return f?.(m);
    }
    const result = await this.heard(m.method, m.params);
    if (m.id !== undefined) this.send({ id: m.id, result: result ?? null });
  }
  private send(m: object) {
    if (this.ws?.readyState === 1) this.ws.send(JSON.stringify({ jsonrpc: "2.0", ...m }));
  }
  say(method: string, params: any = {}) {
    this.send({ method, params });
  }
  /** Null when there is no answer, now or because the connection went away. Rejects with the server's own words when it refuses. */
  ask(method: string, params: any, token?: M.CancellationToken) {
    return new Promise<any>((done, fail) => {
      if (this.ws?.readyState !== 1 || !this.caps || token?.isCancellationRequested) return done(null);
      const id = this.next++;
      const stop = token?.onCancellationRequested(() => this.say("$/cancelRequest", { id }));
      this.asked.set(id, (r) => {
        stop?.dispose();
        if (r.error) fail(Object.assign(new Error(r.error.message), { code: r.error.code }));
        else done(r.result ?? null);
      });
      this.send({ id, method, params });
    });
  }

  /* Documents. Every change goes out as it is typed, before anything is asked about it. */
  private opened(m: M.editor.ITextModel) {
    const lang = langOf(m.uri.path);
    this.say("textDocument/didOpen", {
      textDocument: { uri: m.uri.toString(), languageId: protocolName[lang] || lang, version: 1, text: m.getValue() },
    });
  }
  add(m: M.editor.ITextModel) {
    if (this.docs.has(m)) return;
    const uri = m.uri.toString();
    this.docs.set(
      m,
      m.onDidChangeContent((e) =>
        this.say("textDocument/didChange", {
          textDocument: { uri },
          contentChanges: e.isFlush
            ? [{ text: m.getValue() }]
            : e.changes.map((c) => ({
                range: {
                  start: { line: c.range.startLineNumber - 1, character: c.range.startColumn - 1 },
                  end: { line: c.range.endLineNumber - 1, character: c.range.endColumn - 1 },
                },
                text: c.text,
              })),
        }),
      ),
    );
    this.opened(m);
  }
  remove(m: M.editor.ITextModel) {
    const d = this.docs.get(m);
    if (!d) return;
    d.dispose();
    this.docs.delete(m);
    this.problems.delete(m.uri.toString());
    this.say("textDocument/didClose", { textDocument: { uri: m.uri.toString() } });
  }
}
