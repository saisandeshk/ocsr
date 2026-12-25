// What an address has for a workspace: a file that a browser would only save, or the code behind the page of a repository.
export type Offer = {
  /** All of a repository, a folder or a file of one, or what the server sends for the address. */
  kind: "repo" | "part" | "file" | "gist";
  /** As people call it: "xv6-riscv", "src/lib", "main.c". */
  name: string;
  /** To clone, or to fetch. */
  url: string;
  /** How a repository opens for those who may see it when not everybody may. */
  ssh?: string;
  /** Branch and path, as they stand in the address: "main/src/lib". Only the repository knows where one ends. */
  at?: string;
  /** Where the file itself is, when that is known. */
  raw?: string;
  /** The word for it. */
  what: "repository" | "folder" | "file" | "code";
};

const packed = /\.(zip|tar|tgz|tbz2?|txz|tzst|tar\.(gz|bz2|xz|zst))$/i;
/** Whether a file by this name holds others. */
export const isPacked = (name: string) => packed.test(name);
/** "lab.tar.gz" without its ending. */
export const unpacked = (name: string) => name.replace(packed, "");
/** What a browser does not show, and a program can use. Installers and office papers are for the laptop, and stay with it. */
const useful =
  /\.(7z|rar|gz|bz2|xz|zst|jar|whl|csv|tsv|jsonl|ndjson|parquet|arrow|feather|npy|npz|pkl|pickle|mat|h5|hdf5|db|sqlite3?|pt|pth|ckpt|onnx|safetensors|gguf|bin|dat|data|img|iso|elf|o|a|so|out|hex|rom|ch8|nes|gb|gba|pcap(ng)?|wasm|tex|bib)$/i;

/** The same for a whole address: a link to one of these is a link to a file. */
export const saved = new RegExp(
  `^https?://[^?#]+(${packed.source}|${useful.source})`.replaceAll("$", "(?=[?#]|$)"),
  "i",
);

const segments = (u: URL) =>
  u.pathname
    .split("/")
    .filter(Boolean)
    .map((p) => {
      try {
        return decodeURIComponent(p);
      } catch {
        return p;
      }
    });
const last = (path: string) => path.split("/").filter(Boolean).at(-1) ?? "";

/** An address that is a file to take: nothing would be seen when it is opened. */
export function fileAt(href: string): Offer | undefined {
  const u = URL.parse(href);
  if (!u || !/^https?:$/.test(u.protocol)) return;
  const name = segments(u).at(-1) ?? "";
  // Pages about a file have its name at their end too.
  const page =
    pages.test(u.hostname) && !/\/(raw|resolve|download|archive|releases)\/|[?&]dl=1\b/.test(u.pathname + u.search);
  return (packed.test(name) || useful.test(name)) && !page && !repoAt(href)
    ? { kind: "file", name, url: u.href, what: "file" }
    : undefined;
}
const pages = /(^|\.)(dropbox|gitlab|huggingface|codeberg|kaggle|sourceforge|google)\.\w+$/;
/** The file that a page of Google Drive, Dropbox or Hugging Face is about. */
function shownAt(href: string): Offer | undefined {
  const u = URL.parse(href);
  if (!u) return;
  const parts = segments(u);
  const file = (url: string, name = ""): Offer => ({ kind: "file", name, url, what: "file" });
  if (u.hostname === "drive.google.com" && parts[0] === "file" && /^[\w-]{20,}$/.test(parts[2] ?? ""))
    return file(`https://drive.usercontent.google.com/download?id=${parts[2]}&export=download&confirm=t`);
  if (/(^|\.)dropbox\.com$/.test(u.hostname) && /\.\w+$/.test(parts.at(-1) ?? "")) {
    u.searchParams.set("dl", "1");
    return file(u.href, parts.at(-1));
  }
  if (u.hostname === "huggingface.co" && parts.includes("blob"))
    return file(u.origin + u.pathname.replace("/blob/", "/resolve/"), parts.at(-1));
}

// The first word of an address on GitHub is somebody's name, but for these.
const own =
  /^(about|account|apps|codespaces|collections|contact|copilot|customer-stories|dashboard|edu|education|enterprise|events|explore|features|help|issues|join|login|logout|marketplace|new|nonprofit|notifications|organizations|orgs|premium-support|pricing|pulls|readme|resources|search|security|sessions|settings|signup|site|solutions|sponsors|stars|team|topics|trending|users|watching|-)$/i;

/** The code behind a page of a repository: all of it, or the folder or file the page shows. */
export function repoAt(href: string): Offer | undefined {
  const u = URL.parse(href);
  if (!u || !/^https?:$/.test(u.protocol)) return;
  const host = u.hostname.replace(/^www\./, "");
  const parts = segments(u);
  const whole = (path: string): Offer => ({
    kind: "repo",
    name: last(path).replace(/\.git$/, ""),
    url: `${u.origin}/${path.replace(/\.git$/, "")}.git`,
    ssh: `git@${host}:${path.replace(/\.git$/, "")}.git`,
    what: "repository",
  });
  if (/\.git$/.test(parts.at(-1) ?? "")) return { ...whole(parts.join("/")), url: u.origin + u.pathname };
  if (host === "gist.github.com" && /^[\da-f]{20,}$/.test(parts[1] ?? ""))
    return { ...whole(parts[1]), kind: "gist", name: "gist", what: "code" };
  if (parts.length < 2 || own.test(parts[0])) return;
  const part = (path: string, at: string[], file?: boolean, raw?: string): Offer | undefined =>
    at.length > 1
      ? {
          ...whole(path),
          kind: "part",
          at: at.join("/"),
          name: at.at(-1)!,
          what: file === undefined ? "code" : file ? "file" : "folder",
          ...(raw ? { raw } : {}),
        }
      : at.length
        ? { ...whole(path), at: at[0] }
        : undefined;
  const path = parts.slice(0, 2).join("/");
  if (host === "github.com") {
    const [kind, ...at] = parts.slice(2);
    if (!kind) return whole(path);
    if (kind === "tree") return part(path, at, false);
    if (/^(blob|blame|raw)$/.test(kind))
      return part(
        path,
        at,
        true,
        `https://raw.githubusercontent.com/${[...parts.slice(0, 2), ...at].map(encodeURIComponent).join("/")}`,
      );
  } else if (host === "gitlab.com" || /^gitlab\./.test(host)) {
    const i = parts.indexOf("-");
    if (i < 0) return whole(parts.join("/"));
    const [kind, ...at] = parts.slice(i + 1);
    if (/^(tree|blob|raw)$/.test(kind ?? "")) return part(parts.slice(0, i).join("/"), at, kind !== "tree");
  } else if (host === "codeberg.org") {
    const [kind, how, ...at] = parts.slice(2);
    if (!kind) return whole(path);
    if (kind === "src" && /^(branch|tag|commit)$/.test(how ?? "")) return part(path, at);
  }
}

/** What a page has to give. `type`: what the browser says it is, when that is no web page. */
export function offerOf(href: string, type = "text/html"): Offer | undefined {
  const at = repoAt(href) ?? fileAt(href) ?? shownAt(href);
  if (at || /^(text\/html|application\/xhtml\+xml|application\/pdf|)$/.test(type)) return at;
  const u = URL.parse(href);
  const name = u && /^https?:$/.test(u.protocol) ? segments(u).at(-1) : "";
  return name && /\.\w+$|^(makefile|dockerfile|readme|license)$/i.test(name)
    ? { kind: "file", name, url: href, what: "file" }
    : undefined;
}

/** What became of it. */
export type Taken =
  | {
      /** Where it is now. */
      path: string;
      dir: boolean;
      /** What to read first: a README, or the file itself. */
      open?: string;
      /** It was there already, and nothing about it is new. */
      same?: boolean;
      /** Something else had its name, which stays as it was. */
      beside?: string;
      /** What an archive had that could not be kept. */
      left?: number;
      /** Without its history, because that is very long. */
      shallow?: boolean;
      /** It is made of other repositories too, which were not fetched. */
      parts?: boolean;
    }
  /** The site gives it only to people who have signed in there, or it is large and nobody said that this is fine. */
  | { ask: "sign-in" | "size"; size?: number };
/** Said while it comes: "take" on the line of events. */
export type Taking = { workspace: string; job: string; got: number; total: number; opening?: boolean };
