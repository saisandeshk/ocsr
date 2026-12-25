// What single sites need to look right in the dark. The list in fixes.txt is kept by the people who make Dark Reader, and
// comes from the same version as darkreader.js. A block names its sites first and then says what to do there; the first
// block is for all sites, and of the others the one that names an address most exactly counts.

/** @typedef {{ invert: string[], css: string, ignoreInlineStyle: string[], ignoreImageAnalysis: string[], ignoreCSSUrl: string[] }} Fix */
/** @typedef {{ sites: string[], fix: Fix }} Block */

/** @type {Record<string, "invert" | "ignoreInlineStyle" | "ignoreImageAnalysis" | "ignoreCSSUrl">} */
const lists = {
  INVERT: "invert",
  "IGNORE INLINE STYLE": "ignoreInlineStyle",
  "IGNORE IMAGE ANALYSIS": "ignoreImageAnalysis",
  "IGNORE CSS URL": "ignoreCSSUrl",
};

/** @param {string} text @returns {Block[]} */
export function parse(text) {
  return text.split(/^={3,}\s*$/m).flatMap((block) => {
    const [head, ...rest] = block.trim().split(/\n\s*\n/);
    const sites = head
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!sites.length || !rest.length) return [];
    /** @type {Fix} */
    const fix = { invert: [], css: "", ignoreInlineStyle: [], ignoreImageAnalysis: [], ignoreCSSUrl: [] };
    let now = "";
    for (const line of rest.join("\n\n").split("\n"))
      if (line in lists || line.trim() === "CSS") now = line.trim();
      else if (now === "CSS") fix.css += line + "\n";
      else if (now && line.trim()) fix[lists[now]].push(line.trim());
    return [{ sites, fix }];
  });
}

/** @param {string} address */
const parts = (address) => {
  const [host, ...path] = address
    .replace(/^[a-z]+:\/\//i, "")
    .replace(/[?#].*$/s, "")
    .split("/");
  return { host: host.replace(/:\d+$/, "").toLowerCase().split(".").reverse(), path: path.filter(Boolean) };
};
/** Whether an address belongs to "arxiv.org", "*.readthedocs.io" or "docs.google.com/document". @param {string} href @param {string} site */
export function fits(href, site) {
  const u = parts(href),
    s = parts(site),
    more = u.host.length - s.host.length;
  if (more < 0 || s.host.some((x, i) => x !== "*" && x !== u.host[i])) return false;
  if (s.host.length > 1 && s.host.at(-1) !== "*" && more && !(more === 1 && u.host.at(-1) === "www")) return false;
  return s.path.every((x, i) => x === "*" || x === u.path[i]);
}

/** Everything that applies to an address, as one. @param {Block[]} all @param {string} href @returns {Fix} */
export function fixFor(all, href) {
  const exact = (/** @type {Block} */ b) =>
    Math.max(0, ...b.sites.filter((s) => s !== "*" && fits(href, s)).map((s) => s.length));
  const own = all.reduce(
    (best, b) => (exact(b) > (best ? exact(best) : 0) ? b : best),
    /** @type {Block | null} */ (null),
  );
  const mine = [all.find((b) => b.sites[0] === "*"), own].flatMap((b) => (b ? [b.fix] : []));
  return {
    invert: mine.flatMap((f) => f.invert),
    css: mine.map((f) => f.css).join("\n"),
    ignoreInlineStyle: mine.flatMap((f) => f.ignoreInlineStyle),
    ignoreImageAnalysis: mine.flatMap((f) => f.ignoreImageAnalysis),
    ignoreCSSUrl: mine.flatMap((f) => f.ignoreCSSUrl),
  };
}

/** Names that lead to this laptop or its network, whatever they look like. */
const inward =
  /(^|\.)(localhost|local|localdomain|lan|home|internal|intranet|corp|test|localtest\.me|lvh\.me|nip\.io|sslip\.io|xip\.io|vcap\.me|lacolhost\.com|localhst\.co\.uk|fuf\.me)$/i;
/** Whether a page may have a style sheet or a picture fetched for it. What answers on the reader's own network is no page's
 *  business, unless the page is from there itself. @param {string} href @param {string | undefined} page */
export function allowed(href, page) {
  try {
    const u = new URL(href);
    if (page && new URL(page).hostname === u.hostname) return true;
    const last = u.hostname.replace(/\.$/, "").split(".").at(-1) ?? "";
    return (
      /^https?:$/.test(u.protocol) &&
      u.hostname.includes(".") &&
      !u.hostname.startsWith("[") &&
      !/^(0x[0-9a-f]+|\d+)$/i.test(last) &&
      !inward.test(u.hostname.replace(/\.$/, ""))
    );
  } catch {
    return false;
  }
}
