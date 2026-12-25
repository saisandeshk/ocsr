// The menu of the right mouse button, which a browser has and an app has to make: in websites with what the desk does with them, and
// in the desk where the desk has none of its own.
import { BrowserWindow, clipboard, Menu, shell } from "electron";

const web = (/** @type {string} */ url) => /^https?:\/\//i.test(url);
/**
 * @param {Electron.WebContents} on
 * @param {(m: any) => void} [tell] For a site: what goes to the window about its view.
 * @param {(url: string) => void} [keep] Saves a file on the laptop.
 */
export function menu(on, tell, keep) {
  on.on("context-menu", (_, p) => {
    /** @type {Electron.MenuItemConstructorOptions[][]} */
    const parts = [];
    const text = p.selectionText.trim(),
      link = web(p.linkURL) ? p.linkURL : "";
    if (p.misspelledWord)
      parts.push(
        p.dictionarySuggestions.length
          ? p.dictionarySuggestions.slice(0, 5).map((w) => ({ label: w, click: () => on.replaceMisspelling(w) }))
          : [{ label: "No better spelling is known", enabled: false }],
      );
    if (link)
      parts.push([
        ...(tell ? [{ label: "Open beside the code", click: () => tell({ at: "opens", url: link }) }] : []),
        { label: "Open in the browser", click: () => void shell.openExternal(link) },
        { label: "Copy the address", click: () => void clipboard.writeText(link) },
        ...(keep ? [{ label: "Save on this laptop…", click: () => keep(link) }] : []),
      ]);
    if (p.mediaType === "image" && p.srcURL)
      parts.push([
        { label: "Copy the picture", click: () => on.copyImageAt(p.x, p.y) },
        ...(keep && web(p.srcURL) ? [{ label: "Save the picture…", click: () => keep(p.srcURL) }] : []),
      ]);
    if (p.isEditable)
      parts.push([
        { label: "Undo", accelerator: "CmdOrCtrl+Z", enabled: p.editFlags.canUndo, click: () => on.undo() },
        { label: "Cut", accelerator: "CmdOrCtrl+X", enabled: p.editFlags.canCut, click: () => on.cut() },
        { label: "Copy", accelerator: "CmdOrCtrl+C", enabled: p.editFlags.canCopy, click: () => on.copy() },
        { label: "Paste", accelerator: "CmdOrCtrl+V", enabled: p.editFlags.canPaste, click: () => on.paste() },
        { label: "Select everything", accelerator: "CmdOrCtrl+A", click: () => on.selectAll() },
      ]);
    else if (text)
      parts.push([
        { label: "Copy", accelerator: "CmdOrCtrl+C", click: () => on.copy() },
        ...(tell
          ? [
              { label: "To the notes", click: () => tell({ at: "asks", ask: { ask: "take", what: "note" } }) },
              { label: "Ask about it", click: () => tell({ at: "runs", name: "ask.open" }) },
            ]
          : []),
      ]);
    if (tell) {
      const past = on.navigationHistory;
      if (!parts.length)
        parts.push([
          { label: "Back", enabled: past.canGoBack(), click: () => past.goBack() },
          { label: "Forward", enabled: past.canGoForward(), click: () => past.goForward() },
          { label: "Load again", click: () => on.reload() },
        ]);
      parts.push([
        {
          label: "Look inside",
          accelerator: "F12",
          click: () => {
            on.inspectElement(p.x, p.y);
          },
        },
      ]);
    }
    if (!parts.length) return;
    const items = parts.flatMap((l, i) => (i ? [{ type: /** @type {const} */ ("separator") }, ...l] : l));
    const window = BrowserWindow.fromWebContents(on.hostWebContents ?? on);
    // The keys beside the words are only told, not taken: the page has them already.
    Menu.buildFromTemplate(items.map((x) => ("accelerator" in x ? { ...x, registerAccelerator: false } : x))).popup({
      window: window ?? undefined,
      frame: p.frame ?? undefined,
    });
  });
}
