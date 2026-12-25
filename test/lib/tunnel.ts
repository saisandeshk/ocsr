// A tunnel like the owner's: it can be cut (nothing connects), hang (open and silent), be deaf (what is said there never comes back), be mended, and lead to another server.
import { connect, createServer, type Socket } from "node:net";

export async function tunnel(to: number) {
  const open = new Set<Socket>();
  let way: "up" | "cut" | "hang" | "deaf" = "up";
  const cut = () => open.forEach((s) => s.destroy());
  const keep = (s: Socket, other: () => void) => {
    open.add(s);
    s.on("error", () => {});
    s.on("close", () => {
      open.delete(s);
      other();
    });
  };
  const server = createServer((a) => {
    if (way === "cut") return a.destroy();
    if (way === "hang") return keep(a, () => {});
    const b = connect(to, "127.0.0.1");
    keep(a, () => b.destroy());
    keep(b, () => a.destroy());
    a.on("data", (d) => way !== "hang" && b.write(d));
    b.on("data", (d) => way !== "hang" && way !== "deaf" && a.write(d));
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  return {
    base: `http://127.0.0.1:${(server.address() as { port: number }).port}`,
    set(w: typeof way) {
      way = w;
      if (w === "cut") cut();
    },
    lead(port: number) {
      to = port;
    },
    close() {
      cut();
      server.close();
    },
  };
}
