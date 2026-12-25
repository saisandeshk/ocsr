// What the session knows, in the editor: in the list that opens while one writes, below what the language server says of a name,
// and as the parameters of a call the server knows nothing about. The language server reads the text, the session has the
// things themselves; where both know something it is said once.
import type * as M from "monaco-editor/editor/editor.api.js";
import { CompletionModel } from "monaco-editor/editor/contrib/suggest/browser/completionModel.js";
import { SuggestModel } from "monaco-editor/editor/contrib/suggest/browser/suggestModel.js";
import { ILanguageFeaturesService } from "monaco-editor/editor/common/services/languageFeatures.js";
import { StandaloneServices } from "monaco-editor/editor/standalone/browser/standaloneServices.js";
import {
  asideAt,
  callAt,
  namedAt,
  numeric,
  spotAt,
  takesFile,
  type Aside,
  type Question,
  type Row,
  type Spot,
  type Told,
} from "../../../../shared/know";
import { monaco } from "../../ide/monaco";
import type { Book } from "./book.svelte";
import { cell as cellMagics, line as lineMagics } from "./magics";
import { openTable } from "./table";

type Model = M.editor.ITextModel;
type Item = M.languages.CompletionItem & {
  /** Before what the text alone suggests. */ first: boolean;
  /** It says more than the server's item of the same name, or it is no Python and the server's items are beside the point. */
  wins?: boolean;
  alone?: boolean;
  /** It may have spaces and signs in it: the name of a column, of a file. */ phrase?: boolean;
  book: Book;
  tell?: Question;
};
const l = monaco.languages;
const K = l.CompletionItemKind;
const icons: Record<string, number> = {
  column: K.Field,
  key: K.Field,
  field: K.Field,
  property: K.Property,
  method: K.Method,
  function: K.Function,
  class: K.Class,
  module: K.Module,
  file: K.File,
  folder: K.Folder,
  magic: K.Keyword,
};
// The language server registers for these too: Monaco asks all that match equally well at the same time, and only those.
const files = [{ language: "python", scheme: "file" }];
const features = StandaloneServices.get(ILanguageFeaturesService);
const after = (ms: number) => new Promise<null>((done) => setTimeout(done, ms, null));

let find: (model: Model) => Book | undefined = () => undefined;
/** The cell a line is in, with its code. */
function cellAt(model: Model, line: number) {
  const book = find(model);
  const at = book?.cells.find((c) => c.at.mark < line && line <= c.at.end)?.at;
  if (!book || at?.kind !== "code") return null;
  const lines = model.getValueInRange(new monaco.Range(at.mark + 1, 1, at.end, model.getLineMaxColumn(at.end)));
  return { book, lines: lines.split(/\r?\n/), line: line - at.mark };
}

/* ── The list ────────────────────────────────────────────────────────────── */

const escaped = (key: string, quote: string) =>
  /r/i.test(quote)
    ? key
    : key.replace(/\\/g, "\\\\").replaceAll(quote.at(-1)!, "\\" + quote.at(-1)).replace(/\n/g, "\\n").replace(/\t/g, "\\t"); // prettier-ignore

/** Where a row goes, and what is written. Between quotes the cursor stands behind them afterwards. */
function written(row: Row, spot: Spot, line: string, p: M.Position): { text: string; from: number; to: number } | null {
  const [name, kind, , , code] = row;
  const from = p.column - spot.typed.length;
  const rest = line.slice(p.column - 1);
  if (spot.at === "key") {
    const q = /'/.test(line) && !/"/.test(line) ? "'" : '"';
    const end = rest[0] === "]" && !/\.i?(loc|at)$/.test(spot.of!) ? 1 : 0;
    return { text: (code ?? q + escaped(name, q) + q) + "]".repeat(end), from, to: p.column + end };
  }
  if (spot.at !== "text") return { text: name, from, to: p.column };
  if (spot.typed.includes("\n")) return null;
  const quote = spot.quote!.replace(/^[a-z]+/i, "");
  const inside = /^[^[\](),"'\\]*/.exec(rest)![0].length;
  const closed = rest.startsWith(quote, inside);
  if (kind === "file" || kind === "folder") {
    const start = p.column - (spot.typed.length - spot.typed.lastIndexOf("/") - 1);
    if (kind === "folder") return { text: name, from: start, to: p.column };
    return { text: name + quote, from: start, to: p.column + (closed ? inside + quote.length : 0) };
  }
  // `df["a` is all there is between the brackets: they are closed as well.
  const end = p.column + (closed ? inside + quote.length : 0);
  const sole =
    /[\w)\]]\[\s*$/.test(line.slice(0, from - 1 - spot.quote!.length)) && !/\.i?(loc|at)$/.test(spot.of ?? "");
  const bracket = sole && line[end - 1] === "]";
  const close = bracket || (sole && !closed && !rest.trim());
  return {
    text: escaped(name, spot.quote!) + quote + (close ? "]" : ""),
    from,
    to: end + (bracket ? 1 : 0),
  };
}
function item(book: Book, row: Row, i: number, p: M.Position, to: { text: string; from: number; to: number }): Item {
  const [name, kind, about, first] = row;
  const range = new monaco.Range(p.lineNumber, to.from, p.lineNumber, to.to);
  return {
    book,
    first: first === 1,
    label: { label: name, description: about === kind && kind !== "folder" ? "" : about },
    kind: icons[kind] ?? K.Variable,
    insertText: to.text,
    filterText: name,
    sortText: String(i).padStart(5, "0"),
    range,
    ...(kind === "folder" ? { command: { id: "editor.action.triggerSuggest", title: "" } } : {}),
  };
}
async function magics(book: Book, a: Aside, p: M.Position): Promise<Item[]> {
  const from = p.column - a.typed.length;
  const own = (await book.ask({ want: "magics" }))?.list ?? [];
  const all = { line: { ...lineMagics }, cell: { ...cellMagics } };
  for (const [name, kind, about] of own) all[kind as "line" | "cell"][name] ??= { about };
  const rows = (kind: "line" | "cell", sign: string) =>
    Object.entries(all[kind]).map(([name, { about }]): Row => [sign + name, "magic", about, 1]);
  return [...rows("line", "%"), ...(a.first ? rows("cell", "%%") : [])]
    .filter(([name]) => name.startsWith(a.typed.slice(0, 2).replace(/\w/, "")))
    .map((r, i) => item(book, r, i, p, { text: r[0], from, to: p.column }));
}
async function asides(book: Book, a: Aside, p: M.Position): Promise<Item[]> {
  if (a.at === "magic") return magics(book, a, p);
  const m = (a.first ? cellMagics : lineMagics)[a.name] ?? lineMagics[a.name] ?? cellMagics[a.name];
  const put = (rows: Row[], from: number) =>
    rows.map((r, i) => item(book, r, i, p, { text: r[1] === "file" || r[1] === "folder" ? r[0].replace(/ /g, "\\ ") : r[0], from, to: p.column })); // prettier-ignore
  const from = p.column - a.typed.length;
  if (a.at === "option")
    return put(Object.entries(m?.options ?? {}).map(([o, about]): Row => [o, "magic", about, 1]), from); // prettier-ignore
  if (Array.isArray(m?.takes))
    return put(
      m.takes.map((v): Row => [v, "value", "", 1]),
      from,
    );
  if (a.name !== "!" && !m?.takes) return [];
  const list = (await book.ask({ want: "files", typed: a.typed.replace(/\\ /g, " ") }))?.list ?? [];
  const some = m?.takes === "folder" ? list.filter((r) => r[1] === "folder") : list;
  return put(some, from + a.typed.lastIndexOf("/") + 1);
}
/** `patience`: how long the list waits for others once it is here, in ms. Without it, as long as they take. */
type List = M.languages.CompletionList & { patience?: number };
async function suggest(...[model, p, context, token]: Asked): Promise<List | null> {
  const at = cellAt(model, p.lineNumber);
  if (!at) return null;
  const { book, lines, line } = at;
  const aside = asideAt(lines, line, p.column);
  if (aside)
    return {
      suggestions: (await asides(book, aside, p)).map((i) => ({ ...i, alone: true, phrase: true })),
      patience: 0,
    };
  const spot = spotAt(lines, line, p.column);
  if (!spot) return null;
  // Asked for by hand, any word between quotes may be the name of a file.
  const byHand = context.triggerKind === l.CompletionTriggerKind.Invoke && !spot.of;
  const file = spot.at === "text" && (byHand || takesFile(spot.calls?.[0]));
  const a = await book.ask({ want: "list", file, ...spot });
  if (!a?.list || token.isCancellationRequested || model.isDisposed()) return null;
  const { mine, made, of, calls, place, braces } = spot;
  const around = { want: "tell" as const, mine, made };
  const text = model.getLineContent(p.lineNumber);
  return {
    incomplete: a.more,
    patience: spot.at === "text" || spot.at === "key" ? 0 : spot.at === "attr" ? 100 : undefined,
    suggestions: a.list.flatMap((row, i): Item[] => {
      const to = written(row, spot, text, p);
      if (!to) return [];
      const [name, kind, , , code] = row;
      const tell: Question | undefined =
        kind === "file" || kind === "folder" || kind === "parameter"
          ? undefined
          : spot.at === "attr"
            ? { ...around, of: `${of}.${name}` }
            : spot.at === "name"
              ? { ...around, of: name }
              : code
                ? { ...around, of: `${of}[${code}]` }
                : { ...around, of, calls, place, braces, key: name };
      return [
        {
          ...item(book, row, i, p, to),
          wins: spot.at === "text" || spot.at === "key" || kind === "column",
          phrase: spot.at === "text",
          tell,
        },
      ];
    }),
  };
}
type Asked = Parameters<M.languages.CompletionItemProvider["provideCompletionItems"]>;
let latest: { asked: Asked; list: Promise<List | null> } | undefined;
const completion: M.languages.CompletionItemProvider = {
  triggerCharacters: [".", "[", '"', "'", "/", "%", "-"],
  provideCompletionItems: (...asked) => (latest = { asked, list: suggest(...asked) }).list,
  async resolveCompletionItem(i, _) {
    const told = await toldOf(i as Item);
    return told ? { ...i, documentation: { value: words(told) } } : i;
  },
};
const toldOf = async ({ book, tell }: Item) => tell && (await book.ask(tell))?.tell;

/* ── One list out of two ─────────────────────────────────────────────────── */

/** Those that did not answer in time, and how long that is. */
const late = new Map<unknown, number>();
const hurried = new WeakSet<M.languages.CompletionItemProvider>();
/** The session's item of the same name, for one of the server's that stands in the list for both. */
const besides = new WeakMap<M.languages.CompletionItem, Item>();
const textOf = (d: M.languages.CompletionItem["documentation"]) => (typeof d === "string" ? d : (d?.value ?? ""));
/** Monaco shows a list when all have answered. A language server may take a second to find the keys of a table, which the
 *  session knows at once: then the list opens without it, and it is asked again with the next letter. */
function hurry(x: M.languages.CompletionItemProvider) {
  if (x === completion || hurried.has(x)) return;
  hurried.add(x);
  const ask = x.provideCompletionItems.bind(x);
  x.provideCompletionItems = async (...asked) => {
    const theirs = Promise.resolve(ask(...asked));
    let patience = late.get(x);
    late.delete(x);
    await null; // all are asked in one breath, this one maybe before the session
    // Asked alone it is because it was late: what the session said is in the list already.
    if (latest?.asked[3] === asked[3]) {
      const ours = await latest.list.catch(() => null);
      patience = ours?.suggestions.length ? ours.patience : undefined;
    }
    if (patience === undefined) return theirs;
    const first = await Promise.race([theirs.then((r) => r ?? { suggestions: [] }), after(patience)]);
    if (!first && patience) late.set(x, patience);
    theirs.catch(() => {});
    return first;
  };
  const resolve = x.resolveCompletionItem?.bind(x);
  x.resolveCompletionItem = async (i, token) => {
    const ours = besides.get(i);
    const [theirs, told] = await Promise.all([resolve?.(i, token), ours && toldOf(ours)]);
    const all = theirs ?? i;
    const said = textOf(all.documentation);
    const now = told && words(told, said);
    if (!now) return all;
    const more = typeof all.documentation === "object" ? all.documentation : {};
    return { ...all, documentation: { ...more, value: said ? `${said}\n\n${now}` : now } };
  };
}
type Entry = { provider: unknown; textLabel: string; completion: Item };
const bare = (i: Entry) => i.textLabel.replace(/^["']|["']$|\(.*\)$/g, "");
/** Without doubles, the session's first where it knows more. Of a name both know, the server's item stays, for its
 *  description, and says besides what it is now. */
function merge(all: Entry[]) {
  const ours = all.filter((i) => i.provider === completion);
  const theirs = all.filter((i) => i.provider !== completion);
  if (!ours.length || ours[0].completion.alone) return { items: ours.length ? ours : all, first: new Set<unknown>() };
  const by = new Map(theirs.filter((i) => i.completion.kind !== K.Snippet).map((i) => [bare(i), i]));
  const first: Entry[] = [];
  const more: Entry[] = [];
  const gone = new Set<Entry>();
  for (const i of ours) {
    const { completion: c } = i;
    let has = by.get(bare(i));
    if (has && (c.wins || has.completion.additionalTextEdits?.length)) {
      gone.add(has);
      has = undefined;
    }
    if (has) {
      besides.set(has.completion, c);
      const { description } = c.label as M.languages.CompletionItemLabel;
      const label = has.completion.label;
      if (description) has.completion.label = { ...(typeof label === "string" ? { label } : label), description };
      if (c.first) gone.add(has);
    }
    if (c.first) first.push(has ?? i);
    else if (!has) more.push(i);
  }
  const rest = theirs.filter((i) => !gone.has(i));
  // What the server does not know stands behind a point at the end, and as a name of its own before all those of the language.
  const items =
    ours[0].completion.tell?.want === "tell" && isMember(ours[0]) ? [first, rest, more] : [first, more, rest];
  return { items: items.flat(), first: new Set<unknown>(first.map((i) => i.completion)) };
}
const isMember = ({ completion: { tell } }: Entry) =>
  tell?.want === "tell" && tell.key === undefined && !!tell.of?.includes(".");
/** What each list has left out. */
const merged = new WeakMap<object, Entry[]>();
const make = CompletionModel.prototype._createCachedState;
CompletionModel.prototype._createCachedState = function () {
  if (!merged.has(this)) {
    const { items, first } = merge(this._items);
    const shown = new Set(items);
    merged.set(this, this._items.filter((i: Entry) => !shown.has(i))); // prettier-ignore
    this._items = items;
    // Words that are used nearby go before others. Not before these.
    const near = this._wordDistance;
    if (first.size)
      this._wordDistance = { distance: (p: unknown, c: unknown) => (first.has(c) ? -1 : near.distance(p, c)) };
  }
  make.call(this);
  // With the next letter only those are asked whose list was not whole. Of the others Monaco takes what it finds here.
  for (const i of merged.get(this)!) {
    const all = this._itemsByProvider.get(i.provider);
    if (all) all.push(i);
    else this._itemsByProvider.set(i.provider, [i]);
  }
  // To be asked again, a provider must have something in the list that is not all there is: an entry that is never shown.
  for (const provider of late.keys())
    if (!this._itemsByProvider.has(provider))
      this._itemsByProvider.set(provider, [
        { provider, isInvalid: true, textLabel: "", sortTextLow: "", completion: {}, container: { incomplete: true } },
      ]);
};

/** To Monaco a new word begins behind a space, and there it leaves the list as it is. In `df["height m` it is still the same one. */
const goOn = SuggestModel.prototype._onNewContext;
SuggestModel.prototype._onNewContext = function (now: any) {
  const word = this._context?.leadingWord;
  if (word && now.leadingWord.startColumn > word.startColumn && this._completionModel?._items[0]?.completion.phrase) {
    const { startColumn } = word;
    const { column: endColumn, leadingLineContent } = now;
    now = { ...now, leadingWord: { startColumn, endColumn, word: leadingLineContent.slice(startColumn - 1) } };
  }
  goOn.call(this, now);
};

/* ── What it is now ──────────────────────────────────────────────────────── */

// Also what would become a link or a letter by itself: an address in a table is shown as it is written.
const plain = (s: string) => s.replace(/[\\`*_{}[\]()#+\-.!<>|~:@&]/g, "\\$&");
const python = (code: string) => "```python\n" + code.replace(/```/g, "'''") + "\n```";
const isCode = ({ what: [kind] }: Told) => ["function", "method", "class"].includes(kind);
function table({ columns, types, rows, index, wide }: NonNullable<Told["table"]>) {
  const more = wide > columns.length;
  const line = (first: string, cells: string[], last = "") =>
    `|${index ? ` ${first} |` : ""} ${cells.join(" | ")} |${more ? ` ${last} |` : ""}`;
  return [
    line("", columns.map(plain), "…"),
    line(
      "---:",
      types.map((t) => (numeric(t) ? "---:" : "---")),
      "---",
    ),
    line("", types.map((t) => `*${plain(t)}*`)), // prettier-ignore
    ...rows.map((r, i) => line(`*${plain(index?.[i] ?? "")}*`, r.map(plain))),
  ].join("\n");
}
/** `(...)` and `(*args, **kwargs)`: that is what a server says of something whose call it cannot know. */
const open = /\((?:\s*|\.\.\.|\*args(?:: [\w.]+)?, \*\*kwargs(?:: [\w.]+)?)\)/;
/** What is known of a thing, as Markdown. `said`: what the language server has said about it already. */
export function words(t: Told, said = ""): string {
  if (isCode(t)) {
    const [, code = ""] = /```\w*\n([^]*?)```/.exec(said) ?? [];
    const names = [...(t.sign?.matchAll(/(?<=[(,] ?\*{0,2})\w+/g) ?? [])].map((m) => m[0]);
    const has = (n: string) => new RegExp(`\\b${n}\\b`).test(code);
    // A long one is said in short by its overloads; that is enough where the pointer rests.
    const same = names.length > 12 ? names.some(has) : names.every(has);
    const known = /\(.*\(|^\s*((async )?def|class) \w+\(/s.test(code) && same && (!names.length || !open.test(code));
    // What is left without code and links: whether it has described it.
    const rest = said.replace(/```[^]*?```|!?\[[^\]]*\]\([^)]*\)/g, "").trim();
    const described = rest.length > 40 || rest.includes((t.doc ?? "").slice(0, 30));
    return [t.sign && !known ? python(t.sign) : "", t.doc && !described ? t.doc : ""].filter(Boolean).join("\n\n"); // prettier-ignore
  }
  if (t.what[0] === "module") return t.what[1] ? `Now **${plain(t.name ?? "")}**, ${plain(t.what[1])}` : "";
  const [type, ...more] = t.what;
  const { value, rows } = t;
  const short = value && value.length < 60 && !value.includes("\n");
  const wide = Math.min(20, Math.max(0, ...(rows ?? []).map(([n]) => n.length)));
  return [
    `Now **${plain(type)}**${more.map((w) => ", " + plain(w)).join("")}${short ? `: \`${value.replace(/`/g, "'")}\`` : ""}`,
    value && !short ? python(value) : "",
    t.table?.columns.length ? table(t.table) : "",
    rows
      ? python([...rows.map(([n, v]) => `${n.padEnd(wide)}  ${v}`), ...(t.more ? [`… ${t.more.toLocaleString("en")} more`] : [])].join("\n")) // prettier-ignore
      : "",
  ]
    .filter(Boolean)
    .join("\n\n");
}
const link = (title: string, command: string, ...args: unknown[]) =>
  `[${title}](command:${command}?${encodeURIComponent(JSON.stringify(args))})`;
/** What others say of the same place, if they say it before long. */
async function others(model: Model, p: M.Position, token: M.CancellationToken) {
  const all: M.languages.HoverProvider[] = features.hoverProvider.ordered(model).filter((x: unknown) => x !== hover);
  const each = all.map(async (x) => x.provideHover(model, p, token));
  const said = await Promise.all(each.map((r) => Promise.race([r.catch(() => null), after(1500)])));
  return said.flatMap((h) => h?.contents.map((c) => c.value) ?? []).join("\n");
}
const hover: M.languages.HoverProvider = {
  async provideHover(model, p, token) {
    const at = cellAt(model, p.lineNumber);
    const meant = at && namedAt(at.lines, at.line, p.column);
    if (!meant) return null;
    const { book } = at;
    const { from, to, name, ...ask } = meant;
    const told = (await book.ask({ want: "tell", ...ask }))?.tell;
    if (!told || token.isCancellationRequested) return null;
    const text = words(told, isCode(told) && (told.sign || told.doc) ? await others(model, p, token) : "");
    if (!text) return null;
    const links = [
      told.table && /^\w+$/.test(name) ? link("Open as a table", "ocsr.table", book.path, name) : "",
      told.rest ? link("Read all of it", "ocsr.about", book.path, { ...ask, name }) : "",
    ].filter(Boolean);
    return {
      contents: [
        { value: [text, ...links].join("\n\n"), isTrusted: { enabledCommands: ["ocsr.table", "ocsr.about"] } },
      ],
      range: new monaco.Range(p.lineNumber, from, p.lineNumber, to),
    };
  },
};

/* ── The parameters of a call ────────────────────────────────────────────── */

const signature: M.languages.SignatureHelpProvider = {
  signatureHelpTriggerCharacters: ["(", ","],
  signatureHelpRetriggerCharacters: [")"],
  async provideSignatureHelp(model, p, token, context) {
    const at = cellAt(model, p.lineNumber);
    const call = at && callAt(at.lines, at.line, p.column);
    const known = call && at.book.ask({ want: "call", ...call }).then((a) => a?.call);
    // Monaco takes the first answer. This provider is asked first, so it asks the others, and waits as long as it has nothing itself.
    const others = (async () => {
      for (const x of features.signatureHelpProvider.ordered(model) as M.languages.SignatureHelpProvider[]) {
        const said = x !== signature && (await x.provideSignatureHelp(model, p, token, context));
        if (said && said.value.signatures.length) return said;
      }
      return null;
    })().catch(() => null);
    const c = await known;
    const said = await (c ? Promise.race([others, after(400)]) : others);
    if (!c) return said;
    const documentation = c.doc ? { value: c.doc } : undefined;
    if (said && !said.value.signatures.every(({ label }) => open.test(label))) {
      for (const s of said.value.signatures) s.documentation ||= documentation;
      return said;
    }
    let end = 0;
    const parameters = c.parts.map((part) => {
      const from = c.label.indexOf(part, end || c.label.indexOf("(") + 1);
      return { label: [from, (end = from + part.length)] as [number, number] };
    });
    return {
      dispose() {},
      value: {
        signatures: [{ label: c.label, parameters, documentation }],
        activeSignature: 0,
        activeParameter: c.active,
      },
    };
  },
};
let registered: M.IDisposable | undefined;
/** Of equals the one that came last is asked first. */
function signs() {
  const before = registered;
  registered = undefined;
  before?.dispose();
  registered = l.registerSignatureHelpProvider(files, signature);
}

let taught = false;
export function teach(books: typeof find) {
  find = books;
  if (taught) return;
  taught = true;
  l.registerCompletionItemProvider(files, completion);
  const all = () => features.completionProvider.allNoModel().forEach(hurry);
  all();
  features.completionProvider.onDidChange(all);
  // What is built in comes last among equals: below what the language server says, whichever came first. Registered here and not
  // with `languages`, which puts another object around it: it would not know itself among the others.
  features.hoverProvider.register([{ ...files[0], isBuiltin: true }], hover);
  signs();
  let soon = 0;
  features.signatureHelpProvider.onDidChange(() => {
    if (!registered || soon) return;
    soon = window.setTimeout(() => {
      signs();
      soon = 0;
    });
  });
  // What a link opens is not to lie under the help it stands in.
  const leave = () => {
    for (const e of monaco.editor.getEditors())
      e.getContribution<M.editor.IEditorContribution & { hideContentHover(): void }>("editor.contrib.contentHover")?.hideContentHover(); // prettier-ignore
  };
  monaco.editor.registerCommand("ocsr.table", (_, path: string, name: string) => {
    leave();
    return openTable(path, "=" + name, name);
  });
  monaco.editor.registerCommand(
    "ocsr.about",
    async (_, path: string, ask: Omit<Question & { want: "about" }, "want">) => {
      const book = monaco.editor.getModels().map(find).find((b) => b?.path === path); // prettier-ignore
      const about = (await book?.ask({ ...ask, want: "about" }))?.about;
      if (!about) return;
      leave();
      book!.tellAbout(about);
    },
  );
}
