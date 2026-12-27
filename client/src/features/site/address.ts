// Addresses as people read them.
import { portOf } from "../../../../shared/ports.ts";
import { address } from "../../core/link.ts";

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
/** On the reader's own machine, the port says which program it is. */
export const siteName = (href: string) => (portOf(href) ? new URL(href).host : hostOf(href).replace(/^www\./, ""));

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
      /^(index|default|home|main|en|en-us|latest|stable|docs?|(fa|sp|su|wi|au|fall|spring|summer|winter)[-_]?\d+|\d+|v?\d+(\.\d+)*|[0-9a-f-]{16,})$/i.test(
        t,
      ) ||
      t.length > 90
    )
      continue;
    const words = t.replace(/[-_+]+/g, " ").trim();
    return words === t ? t : words[0].toUpperCase() + words.slice(1);
  }
  return name;
}

/** A page's title as a name: "Home | CS61C" is CS61C, and "Pointer - Wikipedia" is Pointer, since its icon says the rest. */
export function nameOf(title: string, href: string) {
  // GitHub puts all that a repository says about itself into its title.
  const repo = /^https:\/\/github\.com\/([^/]+\/[^/?#]+)\/?(?:[?#]|$)/.exec(href)?.[1];
  if (repo && title.toLowerCase().includes(repo.toLowerCase())) return repo;
  const plain = (s: string) => s.toLowerCase().replace(/[^\p{L}\d]/gu, "");
  const t = title.trim().replace(/^(home|home ?page|index|welcome|main page)\s+[|·•–—:-]\s+(?=\S)/i, "");
  const [, name, site] = /^(.*\S)\s+[|·•–—-]\s+(.+)$/s.exec(t) ?? [];
  return site && plain(site).length > 3 && plain(hostOf(href)).includes(plain(site)) ? name : t;
}
/** A page that asks who you are, on the way to the one you wanted. */
export const gate = (href: string) =>
  /(^|[/.])(log-?in|sign-?in|sso|cas|auth|oauth2?|accounts?|idp|saml2?|shibboleth)([/.?]|$)/i.test(
    hostOf(href) + new URL(href).pathname,
  );
/** Google's sign-in answers a frame with an error page. The address it was asked for, or "" when this is another page. */
export const walled = (href: string) =>
  hostOf(href) === "accounts.google.com" ? new URL(href).searchParams.get("continue") || href : "";

/** For the address field at rest: the site stands out, the rest is quiet, and only an address that is not private says so. */
export function pretty(href: string) {
  const u = new URL(href);
  return {
    plain: u.protocol === "http:" && !portOf(u) ? "http://" : "",
    host: hostOf(href).replace(/^www\./, "") + (u.port ? ":" + u.port : ""),
    rest: decode((u.pathname + u.search).replace(/\/$/, "") + u.hash),
  };
}

/** What was typed into the address field: an address, or words to look up. */
export function typed(text: string) {
  const t = text.trim();
  return t ? (address(t)?.href ?? "https://duckduckgo.com/?q=" + encodeURIComponent(t)) : null;
}

/** The Internet Archive's newest copy of a page. */
export const archived = (href: string) => "https://web.archive.org/web/2/" + href;
/** The same address without encryption, for sites that are older than it. */
export const unlocked = (href: string) => href.replace(/^https:/, "http:");

type Trouble = {
  title: string;
  text: string;
  retry: boolean;
  /** It is tried again without being asked. */ waits?: boolean;
  /** Worth a try without encryption. */ plain?: boolean;
  /** Worth looking for in the archive. */ old?: boolean;
};
/** Why a page did not open, in the reader's words. The codes are Chromium's own. */
export function trouble(href: string, error: string): Trouble {
  const host = siteName(href);
  const is = (r: RegExp) => r.test(error);
  if (is(/SIGN_IN/))
    return {
      title: "Google signs you in only in your browser",
      text: "Sign in there and come back. The page then opens here by itself.",
      retry: false,
    };
  if (is(/NAME_NOT_RESOLVED|INVALID_URL|NAME_RESOLUTION/))
    return {
      title: `${host} cannot be found`,
      text: "Check the address for a typing mistake. The site may also be gone.",
      retry: true,
      old: true,
    };
  if (is(/INTERNET_DISCONNECTED|NETWORK_CHANGED|NETWORK_IO/))
    return {
      title: "This laptop is offline",
      text: "The page opens by itself when the connection is back.",
      retry: true,
      waits: true,
    };
  if (is(/CERT|SSL/))
    return {
      title: `The connection to ${host} is not private`,
      text: "Its certificate is not valid. Old sites often still open without encryption. Your browser shows the details.",
      retry: false,
      plain: true,
      old: true,
    };
  if (is(/SILENT/))
    return {
      title: `${host} has not answered yet`,
      text: "It may be slow, down, or older than encryption. If it answers, it opens here by itself.",
      retry: false,
      plain: true,
      old: true,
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
      plain: true,
      old: true,
    };
  return { title: `${host} did not open`, text: "Try again, or open it in your browser.", retry: true };
}
