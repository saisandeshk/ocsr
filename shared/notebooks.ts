// Notebooks on the web: from the address of a page that shows one to the file itself.

export type WebNotebook = {
  /** What it is called inside the desk: "web/github.com/karpathy/micrograd/blob/master/demo.ipynb". */ ref: string;
  /** The page a person would open. */ page: string;
  /** Where the file is. */ raw: string;
  /** What its file is called. Empty where only the file knows. */ name: string;
  /** Whose it is: "karpathy/micrograd". */ by: string;
  /** The folder it is in, on GitHub. */ folder?: { repo: string; rev: string; dir: string };
};

const last = (path: string) => {
  const name = path.split("/").pop()!;
  try {
    return decodeURIComponent(name);
  } catch {
    return name;
  }
};
const own = (page: string) => "web/" + page.replace(/^https:\/\//, "").replace(/^http:\/\//, "http:");

function github(repo: string, rest: string): WebNotebook {
  const path = rest.replace(/^refs\/heads\//, "");
  const [rev, ...dir] = path.split("/").slice(0, -1);
  const page = `https://github.com/${repo}/blob/${path}`;
  return {
    ref: own(page),
    page,
    raw: `https://raw.githubusercontent.com/${repo}/${path}`,
    name: last(path),
    by: repo,
    folder: { repo, rev, dir: dir.join("/") },
  };
}
function gist(user: string, id: string, file = ""): WebNotebook {
  const page = `https://gist.github.com/${user}/${id}`;
  const raw = `https://gist.githubusercontent.com/${user}/${id}/raw${file ? "/" + file : ""}`;
  return { ref: own(page) + (file ? "/" + file : ""), page, raw, name: last(file), by: user };
}

/** The notebook an address leads to, if it looks like one. Whether it can be read shows when it is fetched. */
export function notebookAt(href: string): WebNotebook | undefined {
  let url: URL;
  try {
    url = new URL(href);
  } catch {
    return undefined;
  }
  if (!/^https?:$/.test(url.protocol)) return undefined;
  const { hostname: host, pathname: path } = url;
  const is = (p: string) => /\.ipynb$/i.test(p);
  let m: RegExpExecArray | null;
  // Pages that show a notebook of GitHub's: Colab, nbviewer, Binder. It is the same one, wherever it is looked at.
  if (/^(colab\.research\.google\.com|nbviewer\.(org|jupyter\.org)|github\.com)$/.test(host)) {
    const at = host === "github.com" ? path : path.replace(/^\/github\//, "/");
    if (host === "github.com" || at !== path)
      if ((m = /^\/([^/]+\/[^/]+)\/(?:blob|raw|blame|edit|tree)\/(.+)$/.exec(at)) && is(m[2]))
        return github(m[1], m[2]);
  }
  if (host === "raw.githubusercontent.com")
    return (m = /^\/([^/]+\/[^/]+)\/(.+\/.+)$/.exec(path)) && is(m[2]) ? github(m[1], m[2]) : undefined;
  if (host === "mybinder.org" && (m = /^\/v2\/gh\/([^/]+\/[^/]+)\/([^/]+)/.exec(path))) {
    const q = url.searchParams;
    const file =
      q.get("labpath") ?? q.get("filepath") ?? /\/(?:tree|notebooks)\/(.+)/.exec(q.get("urlpath") ?? "")?.[1];
    return file && is(file) ? github(m[1], `${m[2]}/${encodeURI(file.replace(/^\/+/, ""))}`) : undefined;
  }
  if (host === "colab.research.google.com") {
    if ((m = /^\/gist\/([^/]+)\/(\w+)(?:\/(.+))?$/.exec(path))) return gist(m[1], m[2], m[3]);
    if ((m = /^\/drive\/([\w-]{20,})/.exec(path))) {
      const page = `https://colab.research.google.com/drive/${m[1]}`;
      const raw = `https://drive.usercontent.google.com/download?id=${m[1]}&export=download`;
      return { ref: own(page), page, raw, name: "", by: "Colab" };
    }
    return undefined;
  }
  if (/^nbviewer\.(org|jupyter\.org)$/.test(host)) {
    if ((m = /^\/gist\/([^/]+)\/(\w+)(?:\/(.+))?$/.exec(path))) return gist(m[1], m[2], m[3]);
    if ((m = /^\/url(s?)\/(.+)$/.exec(path))) return notebookAt(`http${m[1] || "s"}://${m[2]}`);
    return undefined;
  }
  if (host === "gist.github.com") {
    m = /^\/([^/]+)\/([0-9a-f]{20,})(?:\/(.+\.ipynb))?/.exec(path);
    return m ? gist(m[1], m[2], m[3]) : undefined;
  }
  if (host === "gist.githubusercontent.com")
    return (m = /^\/([^/]+)\/(\w+)\/raw\/(?:[0-9a-f]{40}\/)?(.+)$/.exec(path)) && is(m[3])
      ? gist(m[1], m[2], m[3])
      : undefined;
  if (host === "www.kaggle.com" || host === "kaggle.com") {
    m = /^\/code\/([^/]+)\/([^/]+)/.exec(path);
    if (!m) return undefined;
    const page = `https://www.kaggle.com/code/${m[1]}/${m[2]}`;
    const raw = `https://www.kaggle.com/api/v1/kernels/pull?userName=${m[1]}&kernelSlug=${m[2]}`;
    return { ref: own(page), page, raw, name: m[2] + ".ipynb", by: m[1] };
  }
  if (!is(path)) return undefined;
  const page = url.origin + path;
  // Hugging Face and GitLab show a page under one address and keep the file under another.
  const raw =
    host === "huggingface.co" ? page.replace(/\/(blob|raw)\//, "/resolve/") : page.replace(/\/-\/blob\//, "/-/raw/");
  const hub = /^\/(?:(?:datasets|spaces)\/)?([^/]+\/[^/]+)\//.exec(path);
  const by = host === "huggingface.co" && hub ? hub[1] : host;
  return { ref: own(page), page, raw, name: last(path), by };
}
/** The way back from what it is called here to its address. */
export const addressOf = (ref: string) => ref.replace(/^web\/(http:)?/, (_, plain) => (plain ? "http://" : "https://"));
export const isWeb = (ref: string) => ref.startsWith("web/");

/** "04.02-Simple-Scatter-Plots.ipynb" → "04.02" and "Simple Scatter Plots". */
export function called(name: string) {
  const s = name.replace(/\.ipynb$/i, "");
  const m = /^((?:\d+[a-z]?(?:[._]\d+)*|[A-Z]\d+))(?:[-_. ]+)(?=\D)/.exec(s);
  const title = (m ? s.slice(m[0].length) : s).replace(/[-_]+/g, " ").trim();
  return { no: m?.[1].replaceAll("_", "."), title: title && title[0].toUpperCase() + title.slice(1) };
}

/** What `#a-name` in a link means, as Jupyter and GitHub write it. */
export const slug = (text: string) =>
  text
    .replace(/<[^>]*>|[`*]/g, "")
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s_-]/gu, "")
    .replace(/\s+/g, "-");
