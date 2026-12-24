// Addresses as people read them.

/** Takes the ":~:text=…" part off an address: the page never sees it, and with it the same page would look like another. */
export function split(href: string): { url: string; passage?: string } {
  const [base, rest] = href.split(":~:");
  return rest === undefined
    ? { url: href }
    : { url: base.replace(/#$/, ""), passage: /(?:^|&)text=([^&]*)/.exec(rest)?.[1] };
}

const decode = (s: string) => {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
};
export const hostOf = (href: string) => {
  try {
    return new URL(href).hostname;
  } catch {
    return "";
  }
};
export const siteName = (href: string) => hostOf(href).replace(/^www\./, "");

/** A title from the address alone, to show until the page has said its own. */
export function titleOf(href: string) {
  const u = new URL(href);
  const name = siteName(href);
  const parts = u.pathname.split("/").filter(Boolean).map(decode);
  if (/(^|\.)github\.com$/.test(u.hostname) && parts.length === 2) return parts.join("/");
  for (const p of parts.reverse()) {
    const t = p.replace(/\.(x?html?|php|aspx?|jsp)$/i, "").trim();
    if (
      !t ||
      /^(index|default|home|main|en|en-us|latest|stable|docs?|\d+|v?\d+(\.\d+)*|[0-9a-f-]{16,})$/i.test(t) ||
      t.length > 90
    )
      continue;
    const words = t.replace(/[-_+]+/g, " ").trim();
    return words === t ? t : words[0].toUpperCase() + words.slice(1);
  }
  return name;
}

/** For the address field at rest: the site stands out, the rest is quiet, and only an address that is not private says so. */
export function pretty(href: string) {
  const u = new URL(href);
  return {
    plain: u.protocol === "http:" ? "http://" : "",
    host: siteName(href) + (u.port ? ":" + u.port : ""),
    rest: decode((u.pathname + u.search).replace(/\/$/, "") + u.hash),
  };
}

/** What was typed into the address field: an address, or words to look up. */
export function typed(text: string) {
  const t = text.trim();
  if (!t) return null;
  if (/^https?:\/\//i.test(t)) return t;
  return !/\s/.test(t) && /^(localhost|[\w-]+(\.[\w-]+)+)(:\d+)?([/?#]|$)/i.test(t)
    ? (/^(localhost|127\.)/.test(t) ? "http://" : "https://") + t
    : "https://duckduckgo.com/?q=" + encodeURIComponent(t);
}

/** Why a page did not open, in the reader's words. The codes are Chromium's own. */
export function trouble(href: string, error: string): { title: string; text: string; retry: boolean } {
  const host = siteName(href);
  const is = (r: RegExp) => r.test(error);
  if (is(/NAME_NOT_RESOLVED|INVALID_URL|NAME_RESOLUTION/))
    return { title: `${host} cannot be found`, text: "Check the address for a typing mistake.", retry: true };
  if (is(/INTERNET_DISCONNECTED|NETWORK_CHANGED|NETWORK_IO/))
    return {
      title: "This laptop is offline",
      text: "The page opens by itself when the connection is back.",
      retry: true,
    };
  if (is(/CERT|SSL/))
    return {
      title: `The connection to ${host} is not private`,
      text: "Its certificate is not valid. A browser tab shows the details, and lets you decide.",
      retry: false,
    };
  if (is(/BLOCKED_BY_CLIENT/))
    return {
      title: `The browser blocked ${host}`,
      text: "Its shield keeps pages like this from opening inside others.",
      retry: false,
    };
  if (is(/BLOCKED_BY/))
    return {
      title: `${host} does not open beside other things`,
      text: "It insists on a window of its own.",
      retry: false,
    };
  if (is(/CONNECTION|TIMED_OUT|EMPTY_RESPONSE|ADDRESS_UNREACHABLE/))
    return {
      title: `${host} does not answer`,
      text: "It may be down, or not reachable from this network.",
      retry: true,
    };
  return { title: `${host} did not open`, text: "Try again, or open it in a browser tab.", retry: true };
}
