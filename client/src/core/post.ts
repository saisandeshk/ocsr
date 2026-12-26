// Messages that must arrive, once. A line that has died takes what it is given for a while, and nobody hears of it: half a
// command would reach the shell. So everything is kept until the server says that it has it, and said again on the next line.
// The server's half is server/once.ts.
export class Post {
  private by = Math.random().toString(36).slice(2, 10);
  private n = 0;
  private kept: { n: number }[] = [];
  private line: WebSocket | null = null;
  open(line: WebSocket) {
    this.line = line;
    for (const m of this.kept) line.send(JSON.stringify(m));
  }
  send(m: object) {
    const x = { ...m, n: ++this.n, by: this.by };
    this.kept.push(x);
    if (this.line?.readyState === 1) this.line.send(JSON.stringify(x));
    return x.n;
  }
  got(n: number) {
    this.kept = this.kept.filter((m) => m.n > n);
  }
}
