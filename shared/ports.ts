// A program on the machine answers at localhost:8080 there. On the laptop, at the other end of the tunnel, that name means the
// laptop itself. So the desk passes such a program on under a name of its own: p8080.localhost:4747, or s8443.localhost:4747 for
// one that speaks https. Browsers send every name that ends in .localhost to their own machine, and so into the tunnel.
// People never see it: for them it is localhost:8080.

export type Port = { port: number; secure: boolean };
const machine = /^(localhost|127(\.\d+){3}|0\.0\.0\.0|\[::1?\])$/;

/** The port an address on the machine names, or null when it leads elsewhere. */
export function portOf(href: string | URL): Port | null {
  const u = URL.parse(href);
  if (!u || !machine.test(u.hostname) || !/^https?:$/.test(u.protocol)) return null;
  const secure = u.protocol === "https:";
  return { port: Number(u.port || (secure ? 443 : 80)), secure };
}
/** The port that a name such as p8080.localhost:4747 stands for. */
export function named(host = ""): Port | null {
  const [, how, n] = /^([ps])(\d{1,5})\.localhost(?::\d+)?$/i.exec(host) ?? [];
  const port = Number(n);
  return port > 0 && port < 65536 ? { port, secure: how.toLowerCase() === "s" } : null;
}
const rest = (u: URL) => u.pathname + u.search + u.hash;
/** Where a browser finds it. `desk` is the desk's own origin. */
export function through(href: string, desk: string) {
  const p = portOf(href);
  if (!p) return href;
  const at = new URL(desk).port;
  return `http://${p.secure ? "s" : "p"}${p.port}.localhost${at && ":" + at}${rest(new URL(href))}`;
}
/** The way in: the desk says who may, and sends the browser on. */
export const enter = (href: string, desk: string) =>
  portOf(href) ? `${desk}/api/ports/go?to=${encodeURIComponent(href)}` : href;
/** An address as people know it, from any of the above. */
export function plain(href: string): string {
  const u = URL.parse(href);
  if (!u) return href;
  if (u.pathname === "/api/ports/go") return plain(u.searchParams.get("to") ?? href);
  const p = named(u.host) ?? portOf(u);
  return p ? new URL(rest(u), `http${p.secure ? "s" : ""}://localhost:${p.port}`).href : href;
}
