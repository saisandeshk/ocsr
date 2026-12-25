// The menu of the right mouse button, which a browser has and an app has to make: in websites with what the desk does with them, and
// in the desk where the desk has none of its own. The desk draws it, so that it looks like all its others; what is chosen is done here.
import { BrowserWindow, clipboard, screen, shell } from "electron";

/** What the menu that is open now can do. @type {(() => void)[]} */
let doing = [];
export const pick = (/** @type {unknown} */ n) => {
  const f = doing[Number(n)];
  doing = [];
  f?.();
};

const web = (/** @type {string} */ url) => /^https?:\/\//i.test(url);
/**
 * @param {Electron.WebContents} on
 * @param {(menu: { lines: import("../shared/helper.ts").MenuLine[], x: number, y: number }) => void} show
 * @param {(m: any) => void} [tell] For a site: what goes to the window about its view.
 * @param {(url: string) => void} [keep] Saves a file on the laptop.
 */
export function menu(on, show, tell, keep) {
  on.on("context-menu", (_, p) => {
    /** @type {{ label: string, keys?: string, off?: boolean, do?: () => void }[][]} */
    const parts = [];
    const text = p.selectionText.trim(),
      link = web(p.linkURL) ? p.linkURL : "";
    if (p.misspelledWord)
      parts.push(
        p.dictionarySuggestions.length
          ? p.dictionarySuggestions.slice(0, 5).map((w) => ({ label: w, do: () => on.replaceMisspelling(w) }))
          : [{ label: "No better spelling is known", off: true }],
      );
    if (link)
      parts.push([
        ...(tell ? [{ label: "Open beside the code", do: () => tell({ at: "opens", url: link }) }] : []),
        { label: "Open in the browser", do: () => void shell.openExternal(link) },
        { label: "Copy the address", do: () => void clipboard.writeText(link) },
        ...(keep ? [{ label: "Save on this laptop…", do: () => keep(link) }] : []),
      ]);
    if (p.mediaType === "image" && p.srcURL)
      parts.push([
        { label: "Copy the picture", do: () => on.copyImageAt(p.x, p.y) },
        ...(keep && web(p.srcURL) ? [{ label: "Save the picture…", do: () => keep(p.srcURL) }] : []),
      ]);
    if (p.isEditable)
      parts.push([
        { label: "Undo", keys: "Mod+Z", off: !p.editFlags.canUndo, do: () => on.undo() },
        { label: "Cut", keys: "Mod+X", off: !p.editFlags.canCut, do: () => on.cut() },
        { label: "Copy", keys: "Mod+C", off: !p.editFlags.canCopy, do: () => on.copy() },
        { label: "Paste", keys: "Mod+V", off: !p.editFlags.canPaste, do: () => on.paste() },
        { label: "Select everything", keys: "Mod+A", do: () => on.selectAll() },
      ]);
    else if (text)
      parts.push([
        { label: "Copy", keys: "Mod+C", do: () => on.copy() },
        ...(tell
          ? [
              { label: "To the notes", do: () => tell({ at: "asks", ask: { ask: "take", what: "note" } }) },
              { label: "Ask about it", do: () => tell({ at: "runs", name: "ask.open" }) },
            ]
          : []),
      ]);
    if (tell) {
      const past = on.navigationHistory;
      if (!parts.length)
        parts.push([
          { label: "Back", off: !past.canGoBack(), do: () => past.goBack() },
          { label: "Forward", off: !past.canGoForward(), do: () => past.goForward() },
          { label: "Load again", do: () => on.reload() },
        ]);
      parts.push([
        {
          label: "Inspect",
          keys: "F12",
          do: () => {
            on.inspectElement(p.x, p.y);
          },
        },
      ]);
    }
    if (!parts.length) return;
    const all = parts.flatMap((l, i) => (i ? [/** @type {const} */ ("line"), ...l] : l)),
      win = BrowserWindow.fromWebContents(on.hostWebContents ?? on);
    if (!win) return;
    doing = [];
    const lines = all.map((x) => {
      if (x === "line") return x;
      doing.push(x.do ?? (() => {}));
      return { n: doing.length - 1, label: x.label, keys: x.keys, off: x.off };
    });
    // Where the pointer is, in the pixels of the window's page. From the keyboard there is no pointer, and the place is told.
    const [at, inner, zoom] = [screen.getCursorScreenPoint(), win.getContentBounds(), win.webContents.getZoomFactor()],
      keyed = p.menuSourceType === "keyboard";
    show({ lines, x: (keyed ? p.x : at.x - inner.x) / zoom, y: (keyed ? p.y : at.y - inner.y) / zoom });
  });
}
