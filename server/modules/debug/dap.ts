// The Debug Adapter Protocol: numbered requests, their answers, and events, over a pair of streams.
import type { Readable, Writable } from "node:stream";

export class Dap {
  private out: Writable;
  private seq = 1;
  private waiting = new Map<number, { done: (body: any) => void; fail: (e: Error) => void }>();
  private held: Buffer = Buffer.alloc(0);
  private listeners = new Map<string, (body: any) => void>();
  private closed = "";
  /** Requests the adapter makes of us, such as starting the program in a terminal. */
  asked: (command: string, args: any) => Promise<any> = async () => ({});

  constructor(input: Readable, output: Writable) {
    this.out = output;
    output.on("error", () => {});
    input.on("data", (d: Buffer) => this.read(d));
    input.on("end", () => this.close("The debugger ended."));
  }
  on(event: string, f: (body: any) => void) {
    this.listeners.set(event, f);
    return this;
  }
  private send(message: object) {
    const b = Buffer.from(JSON.stringify(message));
    this.out.write(`Content-Length: ${b.length}\r\n\r\n`);
    this.out.write(b);
  }
  request<T = any>(command: string, args: object = {}): Promise<T> {
    if (this.closed) return Promise.reject(new Error(this.closed));
    return new Promise((done, fail) => {
      const seq = this.seq++;
      this.waiting.set(seq, { done, fail });
      this.send({ seq, type: "request", command, arguments: args });
    });
  }
  close(why: string) {
    if (this.closed) return;
    this.closed = why;
    for (const w of this.waiting.values()) w.fail(new Error(why));
    this.waiting.clear();
  }

  private read(d: Buffer) {
    this.held = this.held.length ? Buffer.concat([this.held, d]) : d;
    for (;;) {
      const head = this.held.indexOf("\r\n\r\n");
      if (head < 0) return;
      const size = Number(/Content-Length: *(\d+)/i.exec(this.held.toString("latin1", 0, head))?.[1]);
      const end = head + 4 + size;
      if (!size) {
        this.held = this.held.subarray(head + 4);
        continue;
      }
      if (this.held.length < end) return;
      const text = this.held.toString("utf8", head + 4, end);
      this.held = this.held.subarray(end);
      let m: any;
      try {
        m = JSON.parse(text);
      } catch {
        continue;
      }
      if (m.type === "event") this.listeners.get(m.event)?.(m.body ?? {});
      else if (m.type === "response") {
        const w = this.waiting.get(m.request_seq);
        this.waiting.delete(m.request_seq);
        if (m.success) w?.done(m.body ?? {});
        else
          w?.fail(
            new Error(
              m.body?.error?.format?.replace(
                /\{(\w+)\}/g,
                (_: string, k: string) => m.body.error.variables?.[k] ?? "",
              ) ||
                m.message ||
                "The debugger refused.",
            ),
          );
      } else if (m.type === "request")
        this.asked(m.command, m.arguments).then(
          (body) =>
            this.send({
              seq: this.seq++,
              type: "response",
              request_seq: m.seq,
              success: true,
              command: m.command,
              body,
            }),
          (e) =>
            this.send({
              seq: this.seq++,
              type: "response",
              request_seq: m.seq,
              success: false,
              command: m.command,
              message: String(e.message || e),
            }),
        );
    }
  }
}
