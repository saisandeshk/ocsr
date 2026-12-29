// "cs61c.org/notes" is an address. "Node.js", "main.c" and "3.12" have a dot too, but are names.
const files = /^(m?[jt]sx?|cpp|hpp|cxx|py|go|zig|java|txt|html?|css|json|ya?ml|toml|sql|asm|out|exe|pdf|csv)$/;

/** The address someone typed or pasted, or null when it is words. */
export function address(text: string) {
  const t = text.trim();
  if (/\s/.test(t)) return null;
  if (/^https?:\/\//i.test(t)) return URL.parse(t);
  if (/^:\d{2,5}(\/|$)/.test(t)) return URL.parse("http://localhost" + t);
  const host = /^[^/?#:]*/.exec(t)![0].toLowerCase();
  const end = host.split(".").at(-1)!;
  const number = /^\d+(\.\d+){3}$/.test(host);
  const name = /^[\p{L}\d_-]+(\.[\p{L}\d_-]+)+$/u.test(host) && /^(\p{L}{2,}|xn--.+)$/u.test(end) && !files.test(end);
  return number || host === "localhost" ? URL.parse("http://" + t) : name ? URL.parse("https://" + t) : null;
}

/** All addresses in what was pasted: a list from a chat, a note in Markdown, lines with a word before each. Only what is written out as
 *  an address counts beside other words. */
export function addresses(text: string): string[] {
  const parts = text.split(/[\s<>"|]+|\]\(|\)[\s,.;]|\)$/).map((x) => x.replace(/^[([{*-]+|[)\]},.;*]+$/g, ""));
  const all = parts.filter((x) => /^https?:\/\/[^/]+\.?/i.test(x) && address(x));
  return [...new Set(all.map((x) => address(x)!.href))];
}
