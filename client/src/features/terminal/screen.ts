// A terminal on the page: the output of a run and every shell are drawn by this. It speaks the server's protocol (see
// server/modules/run/tty.ts): text frames say that everything so far follows, binary frames are output, and it answers
// with how much it has drawn, so a program never runs ahead of the window.
import "@xterm/xterm/css/xterm.css";
import "./screen.css";
import { Terminal, type ILink } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import { SearchAddon } from "@xterm/addon-search";
import { Unicode11Addon } from "@xterm/addon-unicode11";
import { WebLinksAddon } from "@xterm/addon-web-links";
import { WebglAddon } from "@xterm/addon-webgl";
import { chord } from "../../core/commands.svelte";
import { openLink } from "../../core/desk.svelte";
import { prefs } from "../../core/prefs.svelte";
import { fail } from "../../core/toast.svelte";
import { Echo, type Now, SLOW, SOON } from "./echo";
import { cleanPaste, cleanText } from "./paste";

export type Place = { path: string; line?: number; column?: number };
type Options = {
  /** Sends it, and says under which number (core/post.ts). */ onInput: (text: string) => number | void;
  onSize: (cols: number, rows: number) => void;
  onDrawn: (bytes: number) => void;
  /** The file of the workspace that a printed path means, or nothing. */ find: (path: string) => string | null;
  open: (at: Place) => void;
  onSearch?: () => void;
  /** Keys that are never the program's, even while they have nothing to do. */ keep?: (chord: string) => boolean;
  label: string;
  /** Here is a shell, and not the output of one program. */ shell?: boolean;
};

const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
/** Our colors as a terminal's sixteen. Programs choose by name, so each name gets the nearest thing we have. */
function theme() {
  const v = css;
  const dark = document.documentElement.dataset.theme !== "light";
  const mix = (a: string, b: string, n: number) => {
    const p = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16));
    const x = p(a);
    const y = p(b);
    return (
      "#" +
      x
        .map((c, i) =>
          Math.round(c + (y[i] - c) * n)
            .toString(16)
            .padStart(2, "0"),
        )
        .join("")
    );
  };
  const up = (c: string) => mix(c, dark ? "#ffffff" : "#000000", 0.22);
  const c = {
    red: v("--bad"),
    green: v("--ok"),
    yellow: v("--warn"),
    blue: v("--info"),
    magenta: v("--s-meta"),
    cyan: v("--s-type"),
  };
  return {
    background: v("--bg"),
    foreground: v("--ink-2"),
    cursor: v("--path"),
    cursorAccent: v("--bg"),
    selectionBackground: mix(v("--bg"), v("--path"), 0.34),
    selectionInactiveBackground: v("--press"),
    scrollbarSliderBackground: v("--line-2") + "99",
    scrollbarSliderHoverBackground: v("--line-3"),
    scrollbarSliderActiveBackground: v("--line-3"),
    black: v(dark ? "--line-3" : "--ink"),
    white: v(dark ? "--ink-2" : "--ink-4"),
    brightBlack: v("--ink-4"),
    brightWhite: v(dark ? "--ink" : "--ink-2"),
    ...c,
    ...Object.fromEntries(Object.entries(c).map(([k, x]) => ["bright" + k[0].toUpperCase() + k.slice(1), up(x)])),
  };
}
const font = '"JetBrains Mono Variable", "JetBrains Mono", ui-monospace, monospace';
const size = () => prefs.terminalSize || prefs.fontSize - 0.5;

// "list.c:14:9", "File "x.py", line 3", "run.sh: line 2" and plain names of files that are here.
const places = [
  /File "(?<path>[^"]+)", line (?<line>\d+)/g,
  /(?<path>(?:~|\.{1,2})?\/?[\w@.+-]+(?:\/[\w@.+-]+)*\.\w{1,8}|\/[\w@.+/-]+)[:(](?<line>\d+)(?:[:,](?<column>\d+))?/g,
  /(?<path>[\w@./+-]+\.(?:sh|bash)): line (?<line>\d+)/g,
  /(?<path>(?:\.{1,2}\/)?[\w@+-][\w@.+-]*(?:\/[\w@.+-]+)*)/g,
];

export class Screen {
  term: Terminal;
  private host: HTMLElement;
  private o: Options;
  private fitter = new FitAddon();
  private finder = new SearchAddon();
  private gl: WebglAddon | null = null;
  private watch: ResizeObserver;
  private line = Promise.resolve();
  private packed: { size: number; zip: boolean } | null = null;
  private old = false;
  private frame = 0;
  private done = false;
  private last = "";
  private echo = new Echo();
  /** What is typed while a paste waits for the prompt. */
  private held: string[] | null = null;
  private above: HTMLElement | null = null;
  constructor(host: HTMLElement, o: Options) {
    this.host = host;
    this.o = o;
    const t = (this.term = new Terminal({
      allowProposedApi: true,
      fontFamily: font,
      fontSize: size(),
      lineHeight: 1.35,
      letterSpacing: 0,
      theme: theme(),
      cursorBlink: true,
      cursorStyle: "bar",
      cursorWidth: 2,
      cursorInactiveStyle: "none",
      scrollback: 20_000,
      minimumContrastRatio: 4.2,
      macOptionIsMeta: true,
      drawBoldTextInBrightColors: false,
      rescaleOverlappingGlyphs: true,
      rightClickSelectsWord: false,
      linkHandler: { activate: (_, uri) => this.follow(uri), allowNonHttpProtocols: true },
    }));
    t.loadAddon(this.fitter);
    t.loadAddon(this.finder);
    t.loadAddon(new Unicode11Addon());
    t.unicode.activeVersion = "11";
    t.loadAddon(new WebLinksAddon((_, uri) => this.follow(uri)));
    t.registerLinkProvider({ provideLinks: (y, done) => done(this.links(y)) });
    t.attachCustomKeyEventHandler((e) => this.key(e));
    // In a box of its own: the fit takes the whole height of what is around it for room, the padding too, and the last row was cut.
    const box = host.appendChild(document.createElement("div"));
    box.style.height = "100%";
    t.open(box);
    // xterm would take it as it is. From above, this comes before it.
    box.addEventListener(
      "paste",
      (e) => {
        e.preventDefault();
        e.stopPropagation();
        this.paste(e.clipboardData?.getData("text") ?? "");
      },
      true,
    );
    t.textarea?.setAttribute("aria-label", o.label);
    // Two windows may show one shell. It has the size of the one that is used.
    t.textarea?.addEventListener("focus", () => this.announce());
    // While old output is drawn again the terminal must not answer the questions in it.
    t.onData((d) => {
      if (this.old) return;
      if (this.held) return void this.held.push(d);
      this.echo.typed(d, this.now(), performance.now());
      this.guess();
      this.echo.sent(o.onInput(d));
    });
    t.onRender(() => this.compare());
    t.onBinary((d) => {
      if (!this.old) o.onInput(d);
    });
    // How tmux and vim copy (OSC 52). What the clipboard holds is never told to a program that asks.
    t.parser.registerOscHandler(52, (d) => {
      const text = d.slice(d.indexOf(";") + 1);
      if (this.old || text === "?") return true;
      try {
        const b = Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
        void navigator.clipboard.writeText(cleanText(new TextDecoder().decode(b))).catch(() => {});
      } catch {}
      return true;
    });
    t.onResize(({ cols, rows }) => this.tell(cols, rows));
    t.onSelectionChange(() => {
      if (prefs.terminalCopy && t.hasSelection()) void navigator.clipboard.writeText(t.getSelection()).catch(() => {});
    });
    this.watch = new ResizeObserver(() => this.fit());
    this.watch.observe(host);
    void document.fonts.load(`${size()}px "JetBrains Mono Variable"`).then(() => {
      if (!this.done) {
        t.options.fontFamily = font + ", monospace";
        this.fit();
      }
    });
  }
  /** Draws with the graphics card while it is in front. Browsers allow only a few such canvases. */
  front(on: boolean) {
    if (on && !this.gl)
      try {
        const g = new WebglAddon();
        g.onContextLoss(() => {
          g.dispose();
          if (this.gl === g) this.gl = null;
        });
        this.term.loadAddon(g);
        this.gl = g;
      } catch {
        this.gl = null;
      }
    else if (!on && this.gl) {
      this.gl.dispose();
      this.gl = null;
    }
    if (on) this.fit();
  }
  fit() {
    cancelAnimationFrame(this.frame);
    this.frame = requestAnimationFrame(() => {
      if (this.done || !this.host.offsetWidth || !this.host.offsetHeight) return;
      try {
        this.fitter.fit();
      } catch {}
    });
  }
  /** Says the size again, to a server that has just been reached. */
  announce() {
    this.last = "";
    this.tell(this.term.cols, this.term.rows);
  }
  private tell(cols: number, rows: number) {
    const s = `${cols}x${rows}`;
    if (s !== this.last && this.host.offsetWidth) {
      this.last = s;
      this.o.onSize(cols, rows);
    }
  }
  look() {
    this.term.options.theme = theme();
    this.term.options.fontSize = size();
    this.fit();
  }
  /** Text that comes in one piece. The shell shows it, and runs nothing. */
  paste(text: string) {
    if (this.old || this.held) return;
    const t = this.term;
    const clean = cleanPaste(text);
    const go = () => {
      const keys = this.held;
      this.held = null;
      t.paste(clean);
      for (const k of keys ?? []) t.input(k);
    };
    // Only at its prompt a shell takes several lines for text. Right after Enter it is not there yet, and far away that lasts: each line
    // would run. A program that is still at work after this wait gets them as it always would.
    if (t.modes.bracketedPasteMode || !this.o.shell || !/[\r\n]/.test(clean)) return go();
    this.held = [];
    const end = performance.now() + 1500;
    const look = () => {
      if (this.done) return;
      if (t.modes.bracketedPasteMode || performance.now() > end) go();
      else setTimeout(look, 20);
    };
    look();
  }
  focus() {
    this.term.focus();
  }
  get focused() {
    return this.host.contains(document.activeElement);
  }
  /** Something has taken the whole screen: vim, htop, less. */
  get full() {
    return this.term.buffer.active.type === "alternate";
  }

  /** The machine has what was typed up to this number. `prompt`: the shell was at its prompt then. */
  got(n: number, prompt: boolean) {
    this.echo.arrived(n, performance.now(), prompt);
    for (const ms of [SOON, SLOW]) setTimeout(() => this.done || this.compare(), ms);
  }
  private compare() {
    this.echo.seen(this.now(), performance.now());
    this.guess();
  }
  private now(): Now {
    const t = this.term;
    const b = t.buffer.active;
    const line = b.getLine(b.baseY + b.cursorY);
    return {
      x: b.cursorX,
      // A program with the whole screen to itself does with a key what it likes.
      y: this.full ? -1 : b.baseY + b.cursorY,
      cols: this.full ? 0 : t.cols,
      at: (x) => line?.getCell(x)?.getChars() || " ",
    };
  }
  /** Draws what is typed and has not come back yet (echo.ts), above the line and not into it. */
  private guess() {
    const t = this.term;
    const b = t.buffer.active;
    const s = b.viewportY === b.baseY ? this.echo.shown : null;
    if (!s) return void (this.above && (this.above.hidden = true));
    const screen = t.element!.querySelector<HTMLElement>(".xterm-screen")!;
    if (!this.above) {
      this.above = screen.appendChild(document.createElement("div"));
      this.above.className = "guess";
      this.above.ariaHidden = "true";
    }
    const [w, h] = [screen.clientWidth / t.cols, screen.clientHeight / t.rows];
    const { fontFamily, fontSize } = t.options;
    Object.assign(this.above.style, {
      ...{ left: s.x * w + "px", top: b.cursorY * h + "px", height: h + "px", lineHeight: h + "px" },
      ...{ width: Math.max(s.text.length, s.cursor - s.x) * w + 2 + "px", fontFamily, fontSize: fontSize + "px" },
    });
    this.above.hidden = false;
    this.above.replaceChildren(
      ...[...s.text].map((c, i) => {
        const cell = document.createElement("span");
        cell.textContent = c;
        cell.style.left = i * w + "px";
        return cell;
      }),
      Object.assign(document.createElement("i"), { style: `left: ${(s.cursor - s.x) * w}px` }),
    );
  }

  /** What the server sent. Unpacking takes a moment, so everything waits its turn. */
  receive(data: string | ArrayBuffer) {
    if (typeof data === "string") {
      const m = JSON.parse(data);
      if (m.replay !== undefined)
        this.line = this.line.then(() => {
          this.term.reset();
          this.packed = m.replay ? { size: m.replay, zip: m.zip } : null;
        });
      return;
    }
    this.line = this.line
      .then(async () => {
        const p = this.packed;
        this.packed = null;
        let b = new Uint8Array(data);
        if (p?.zip)
          b = new Uint8Array(
            await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(),
          );
        if (this.done) return;
        if (p) this.old = true;
        await new Promise<void>((next) => {
          this.term.write(b, () => {
            this.o.onDrawn(b.length);
            if (p) this.old = false;
          });
          next();
        });
      })
      .catch(fail);
  }
  write(text: string) {
    this.line = this.line.then(() => this.term.write(text));
  }

  /** Once everything is drawn: to the first error, with the line it came from. The last page of a long complaint explains nothing. */
  toError() {
    this.line = this.line.then(() =>
      this.term.write("", () => {
        const b = this.term.buffer.active;
        const text = (y: number) => b.getLine(y)?.translateToString(true) ?? "";
        let at = 0;
        while (at < b.length && !/\berror\b/i.test(text(at))) at++;
        const from = [4, 3, 2].find((n) => / required from here$/.test(text(at - n))) ?? 1;
        this.term.scrollToLine(at < b.length ? Math.max(0, at - from) : 0);
      }),
    );
  }

  /* ── Keys ──────────────────────────────────────────────────────────────── */
  private key(e: KeyboardEvent) {
    if (e.type !== "keydown") return true;
    const c = chord(e);
    const t = this.term;
    const take = () => {
      e.preventDefault();
      return false;
    };
    // Ctrl+C copies when something is selected and interrupts when nothing is, as terminals on Windows do.
    if (c === "Mod+Shift+C" || (c === "Mod+C" && t.hasSelection())) {
      if (t.hasSelection()) {
        void navigator.clipboard.writeText(t.getSelection()).catch(fail);
        t.clearSelection();
      }
      return take();
    }
    if (c === "Mod+V" || c === "Mod+Shift+V" || c === "Shift+Insert") return false; // The browser pastes, and xterm hears it.
    if (this.o.keep?.(c)) return take();
    if (c === "Mod+Shift+F") {
      this.o.onSearch?.();
      return take();
    }
    if (c === "Mod+Shift+ArrowUp" || c === "Mod+Shift+ArrowDown") {
      t.scrollLines(c.endsWith("Up") ? -1 : 1);
      return take();
    }
    return true;
  }
  search(text: string, back = false, typing = false) {
    const o = {
      incremental: typing,
      decorations: {
        matchBackground: css("--press"),
        matchBorder: css("--line-3"),
        matchOverviewRuler: css("--path"),
        activeMatchBackground: css("--path"),
        activeMatchColorOverviewRuler: css("--path"),
      },
    };
    if (!text) {
      this.finder.clearDecorations();
      return false;
    }
    return back ? this.finder.findPrevious(text, o) : this.finder.findNext(text, o);
  }
  onFound(f: (index: number, count: number) => void) {
    this.finder.onDidChangeResults((r) => f(r.resultIndex, r.resultCount));
  }

  /* ── Links ─────────────────────────────────────────────────────────────── */
  private follow(uri: string) {
    if (/^https?:/.test(uri)) void openLink(uri).catch(fail);
    else if (/^file:/.test(uri)) {
      const p = this.o.find(decodeURIComponent(new URL(uri).pathname));
      if (p) this.o.open({ path: p });
    }
  }
  private links(y: number): ILink[] | undefined {
    // A long line is several rows. Read them as one, and turn places in it back into rows and columns.
    const b = this.term.buffer.active;
    let from = y - 1;
    while (from > 0 && b.getLine(from)?.isWrapped) from--;
    let text = "";
    let row = from;
    const cells: [number, number][] = [];
    for (let l = b.getLine(row); l && (row === from || l.isWrapped) && row - from < 12; l = b.getLine(++row))
      for (let x = 0; x < l.length; x++) {
        const c = l.getCell(x);
        if (!c || !c.getWidth()) continue;
        const s = c.getChars() || " ";
        text += s;
        for (let i = 0; i < s.length; i++) cells.push([row, x]);
      }
    const out: ILink[] = [];
    const used: [number, number][] = [];
    for (const r of places)
      for (const m of text.matchAll(r)) {
        const g = m.groups!;
        const a = m.index;
        const z = a + m[0].length;
        if (used.some(([s, e]) => a < e && z > s) || text.slice(Math.max(0, a - 3), a).endsWith("://")) continue;
        const path = this.o.find(g.path);
        if (!path || (!g.line && !/\./.test(g.path))) continue;
        used.push([a, z]);
        out.push({
          text: m[0],
          range: {
            start: { x: cells[a][1] + 1, y: cells[a][0] + 1 },
            end: { x: cells[z - 1][1] + 1, y: cells[z - 1][0] + 1 },
          },
          activate: () =>
            this.o.open({ path, line: g.line ? +g.line : undefined, column: g.column ? +g.column : undefined }),
        });
      }
    return out.length ? out : undefined;
  }
  end() {
    this.done = true;
    cancelAnimationFrame(this.frame);
    this.watch.disconnect();
    this.term.dispose();
  }
}
