// The roadmap writes addresses and code into its sentences. An address becomes a link under a name short enough to read there.
export type Piece = { text: string; url?: string; code?: boolean };

export function pieces(text: string): Piece[] {
  const out: Piece[] = [];
  let end = 0;
  for (const m of text.matchAll(/`([^`]+)`|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|https?:\/\/[^\s<>"]+/g)) {
    if (m[1]) {
      out.push({ text: text.slice(end, m.index) }, { text: m[1], code: true });
      end = m.index + m[0].length;
      continue;
    }
    let url = m[3] ?? m[0].replace(/[.,;:!?]+$/, "");
    // A bracket that was open before the address closes after it.
    while (!m[3] && url.endsWith(")") && url.split("(").length < url.split(")").length)
      url = url.slice(0, -1).replace(/[.,;:!?]+$/, "");
    out.push({ text: text.slice(end, m.index) }, { text: m[2] ?? brief(url), url });
    end = m.index + (m[3] ? m[0].length : url.length);
  }
  return [...out, { text: text.slice(end) }].filter((p) => p.text);
}

export function brief(url: string): string {
  const u = new URL(url);
  const host = u.hostname.replace(/^www\./, "");
  const parts = decodeURI(u.pathname)
    .split("/")
    .map((p) => p.replace(/\.(html?|php|aspx?)$/, ""))
    .filter((p) => p && p !== "index");
  if (host === "arxiv.org" && parts[1]) return `arXiv ${parts[1]}`;
  if (/(^|\.)youtube\.com$|^youtu\.be$/.test(host)) return u.searchParams.has("list") ? "YouTube playlist" : "YouTube";
  if (host === "github.com" && parts.length > 1) return parts.slice(0, 2).join("/");
  const name = parts.at(-1);
  if (!name) return host;
  return `${host}/${parts.length > 1 ? "…/" : ""}${name.length > 36 ? name.slice(0, 34).trimEnd() + "…" : name}`;
}
