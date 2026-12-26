// What a window sends again after its line died is taken once. The window's half is client/src/core/post.ts.
import type { WebSocket } from "ws";

export class Once {
  private last = new Map<string, number>();
  /** Says that the message is here, and `more`. False when it was here before. */
  take(ws: WebSocket, m: { n?: number; by?: string }, more: object = {}) {
    if (!m.n || !m.by) return true;
    ws.send(JSON.stringify({ got: m.n, ...more }));
    if (m.n <= (this.last.get(m.by) ?? 0)) return false;
    this.last.set(m.by, m.n);
    return true;
  }
}
