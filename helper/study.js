// The study tools on every page beside the code: find, a note from a selection, and a block of code into the editor.
// Nothing is added to the page until it is needed, and then only one closed element that the page cannot see into.
if (ocsr) study(ocsr);

function study(/** @type {NonNullable<typeof ocsr>} */ { say, on, field, closers, changed }) {
  const marks = new CSSStyleSheet(),
    paint = () => {
      const { path = "#6aa5ff", "on-path": ink = "#000" } = ocsr.now.colors;
      // The first rule tells Dark Reader that these colours are not the page's: it would make both marks the same dark blue.
      marks.replaceSync(
        `#__darkreader__ocsr {} ::highlight(ocsr-found) { background: color-mix(in srgb, ${path} 34%, transparent); } ::highlight(ocsr-here) { background: ${path}; color: ${ink}; }`,
      );
    };
  const mark = (/** @type {string} */ name, /** @type {Range[]} */ ranges) => {
    if (!ranges.length) return void CSS.highlights.delete(name);
    if (!marks.cssRules.length) paint();
    for (const r of ranges) {
      const { adoptedStyleSheets: worn } = /** @type {Document | ShadowRoot} */ (r.startContainer.getRootNode());
      if (!worn.includes(marks)) worn.push(marks);
    }
    const h = new Highlight(...ranges);
    h.priority = name === "ocsr-here" ? 2 : 1;
    CSS.highlights.set(name, h);
  };

  // Some sites draw their code inside elements of their own (MDN's <mdn-code-example>), each with a tree of its own.
  const up = (/** @type {Element} */ el) =>
    el.parentElement || /** @type {ShadowRoot | null} */ (el.parentNode)?.host || null;
  /** @returns {Generator<Text>} */
  function* texts(/** @type {Node} */ root) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = walk.nextNode(); n; n = walk.nextNode())
      if (n instanceof Text) yield n;
      else if (/** @type {Element} */ (n).shadowRoot) yield* texts(/** @type {Element} */ (n).shadowRoot);
  }

  /* ── Finding text ── */
  /** The visible text of the page as one string, with a line break between blocks, and which node each part came from. */
  function words() {
    const parts = /** @type {[number, Text][]} */ ([]),
      blocks = new Map();
    let text = "",
      last = null;
    const block = (/** @type {Element | null} */ el) => {
      let x = el;
      while (x && !blocks.has(x) && getComputedStyle(x).display.startsWith("inline")) x = up(x);
      const b = x && blocks.has(x) ? blocks.get(x) : x;
      blocks.set(el, b);
      return b;
    };
    // A folded menu, or words kept for a screen reader: there, but cut to nothing.
    const cut = new Map([[/** @type {Element | null} */ (document.body), false]]);
    const folded = (/** @type {Element | null} */ el) => {
      if (el && !cut.has(el))
        cut.set(
          el,
          ((el.clientHeight < 2 || el.clientWidth < 2) && getComputedStyle(el).overflow !== "visible") ||
            folded(up(el)),
        );
      return cut.get(el) ?? false;
    };
    for (const n of texts(document.body)) {
      const el = n.parentElement;
      if (
        !n.data.trim()
          ? !text || /\s$/.test(text)
          : !el ||
            /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TEXTAREA|OPTION)$/i.test(el.tagName) ||
            !el.checkVisibility({ visibilityProperty: true }) ||
            folded(el)
      )
        continue;
      const b = block(el);
      if (last && b !== last) text += "\n";
      last = b;
      parts.push([text.length, n]);
      text += n.data;
    }
    const at = (/** @type {number} */ i) => {
      let lo = 0,
        hi = parts.length - 1;
      while (lo < hi) {
        const m = (lo + hi + 1) >> 1;
        if (parts[m][0] <= i) lo = m;
        else hi = m - 1;
      }
      const [from, node] = parts[lo];
      return /** @type {[Text, number]} */ ([node, Math.min(i - from, node.length)]);
    };
    return {
      text,
      range(/** @type {number} */ a, /** @type {number} */ b) {
        const r = document.createRange(),
          [n, i] = at(a),
          [m, j] = at(b - 1);
        r.setStart(n, i);
        r.setEnd(m, Math.min(j + 1, m.length));
        return r;
      },
    };
  }
  const pattern = (/** @type {string} */ t) =>
    t
      .trim()
      .split(/\s+/)
      .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .join("\\s+");
  const see = (/** @type {Range} */ r) => {
    const b = r.getBoundingClientRect();
    if (b.top < 60 || b.bottom > innerHeight - 40 || b.left < 0 || b.right > innerWidth)
      r.startContainer.parentElement?.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
  };
  let found = /** @type {Range[]} */ ([]),
    here = 0,
    sought = "";
  on("find", (/** @type {{ text: string, step?: number }} */ { text, step }) => {
    if (!text.trim()) {
      found = [];
      sought = "";
      mark("ocsr-found", []);
      mark("ocsr-here", []);
      return say({ say: "found", n: 0, i: 0 });
    }
    if (text !== sought || !found[here]?.startContainer.isConnected) {
      sought = text;
      const w = words();
      found = [];
      for (const m of w.text.matchAll(new RegExp(pattern(text), "gi"))) {
        found.push(w.range(m.index, m.index + m[0].length));
        if (found.length >= 5000) break;
      }
      // Start from what is on the screen, not from the top.
      const from = found.findIndex((r) => r.getBoundingClientRect().bottom > 0);
      here = from < 0 ? 0 : from;
      mark("ocsr-found", found);
    } else if (step && found.length) here = (here + step + found.length) % found.length;
    mark("ocsr-here", found[here] ? [found[here]] : []);
    if (found[here]) see(found[here]);
    say({ say: "found", n: found.length, i: found.length ? here + 1 : 0 });
  });
  // The browser does this itself for its own tabs ("#:~:text=…"), but not in a frame.
  on("passage", (/** @type {{ text: string }} */ { text }) => {
    const [start, end] = text
        .split(",")
        .filter((p) => !p.endsWith("-") && !p.startsWith("-"))
        .map(decodeURIComponent),
      until = Date.now() + 6000;
    const look = () => {
      const w = document.body && words(),
        m = w && new RegExp(pattern(start) + (end ? `[\\s\\S]{0,20000}?${pattern(end)}` : ""), "i").exec(w.text);
      if (m) {
        const r = w.range(m.index, m.index + m[0].length);
        r.startContainer.parentElement?.scrollIntoView({ block: "center", behavior: "instant" });
        mark("ocsr-found", [r]);
        setTimeout(() => addEventListener("pointerdown", () => !sought && mark("ocsr-found", []), { once: true }), 300);
      } else if (Date.now() < until) setTimeout(look, 300);
    };
    if (start) look();
  });

  /* ── A selection ── */
  /** An address that leads back to these words. */
  function lead(/** @type {string} */ text) {
    const base = location.href.split(":~:")[0],
      lines = text
        .split("\n")
        .map((l) => l.trim())
        .filter(Boolean),
      q = (/** @type {string[]} */ w) => encodeURIComponent(w.join(" ")).replace(/-/g, "%2D"),
      first = lines[0].split(/\s+/),
      last = lines.at(-1).split(/\s+/);
    return (
      base +
      (base.includes("#") ? "" : "#") +
      ":~:text=" +
      (lines.length === 1 && first.length <= 10 ? q(first) : q(first.slice(0, 5)) + "," + q(last.slice(-5)))
    );
  }
  // The document knows nothing of a selection inside an element's own tree; that tree does.
  let tree = /** @type {Document | ShadowRoot} */ (document);
  const chosen = () => /** @type {Document} */ (tree).getSelection?.() ?? getSelection();
  /** The selection, grown to whole words, or null when there is none worth offering anything for. */
  function selected() {
    const s = chosen();
    if (!s?.rangeCount || s.isCollapsed) return null;
    const r = s.getRangeAt(0).cloneRange(),
      a = r.startContainer,
      z = r.endContainer;
    if (field(a.parentElement) || (a instanceof Element && field(a))) return null;
    if (a instanceof Text) {
      let i = r.startOffset;
      while (i > 0 && /[\p{L}\p{N}]/u.test(a.data[i - 1]) && /[\p{L}\p{N}]/u.test(a.data[i] || "")) i--;
      r.setStart(a, i);
    }
    if (z instanceof Text) {
      let i = r.endOffset;
      while (i > 0 && i < z.length && /[\p{L}\p{N}]/u.test(z.data[i]) && /[\p{L}\p{N}]/u.test(z.data[i - 1])) i++;
      r.setEnd(z, i);
    }
    const raw = s.toString();
    if (raw.trim().length < 2) return null;
    const probe = r.toString(),
      text = probe.includes(raw) && !raw.includes("\n") ? probe : raw;
    return { range: r, text: text.trim(), raw, block: blockOf(r.commonAncestorContainer) };
  }
  const note = () => {
    const s = selected();
    if (s) {
      say({ say: "note", text: s.text, url: lead(s.text) });
      chosen()?.removeAllRanges();
    }
    hideBar();
  };
  /** What one came for, without what surrounds it. */
  const core = () => {
    const main = document.querySelectorAll("main, article, [role=main]");
    return main.length === 1 && /** @type {HTMLElement} */ (main[0]).innerText.length > 600 ? main[0] : document;
  };
  const beside = "nav, footer, aside, [role=navigation]";
  const heads = () =>
    [.../** @type {NodeListOf<HTMLElement>} */ (core().querySelectorAll("h1, h2, h3, h4"))]
      .filter((h) => h.getBoundingClientRect().height && !h.closest(beside) && h.innerText.trim())
      .slice(0, 300);
  on("parts", () =>
    say({
      say: "parts",
      list: heads().map((h) => ({
        title: h.innerText
          .replace(/[¶#§🔗]\s*$/u, "")
          .replace(/\s+/g, " ")
          .trim()
          .slice(0, 140),
        depth: Number(h.tagName[1]),
        y: Math.round(h.getBoundingClientRect().top + scrollY),
      })),
    }),
  );
  on("look", (/** @type {{ all?: boolean, part?: number }} */ { all, part }) => {
    const s = selected();
    if (s && !all && part === undefined) return say({ say: "looks", text: "They selected:\n" + s.text });
    // The blocks of text that can be seen now, and a little above and below; or those of the whole page, or of one part of it.
    const kinds = "p, li, pre, h1, h2, h3, h4, h5, h6, td, th, dt, dd, blockquote, figcaption";
    const whole = all || part !== undefined;
    const most = whole ? 120_000 : 9000;
    const list = part === undefined ? [] : heads();
    const from = list[part ?? 0];
    const until = from && list.slice((part ?? 0) + 1).find((h) => h.tagName <= from.tagName);
    const out = [];
    let size = 0;
    for (const el of /** @type {NodeListOf<HTMLElement>} */ ((whole ? core() : document).querySelectorAll(kinds))) {
      const b = el.getBoundingClientRect();
      if (!b.height || el.querySelector(kinds)) continue;
      if (whole ? el.closest(beside) : b.bottom < -innerHeight * 0.3 || b.top > innerHeight * 1.3) continue;
      if (from && from !== el && !(from.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      if (until && (until === el || until.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) break;
      const text = el.innerText.trim();
      if (text) out.push(whole && /^H[1-4]$/.test(el.tagName) ? "\n## " + text : text);
      if ((size += text.length) > most) break;
    }
    say({ say: "looks", text: out.join("\n").trim() || document.body.innerText.slice(0, most) });
  });
  // What is folded together, or lies behind a tab, is there for the reader. All else that a page hides is not, nor what it has
  // struck through.
  on("page", () => {
    const keep =
      /^(h[1-6]|p|br|a|table|thead|tbody|tfoot|tr|td|th|[uod]l|li|d[td]|details|summary|div|section|article|aside|nav|header|footer|main|iframe)$/;
    const folds = /(^|[\s_-])(collapse|collapsible|accordion|panel|tab|tabs|toggle|expand\w*)([\s_-]|$)/i;
    const names = ["class", "id", "role", "colspan", "rowspan", "title", "aria-label", "aria-hidden"];
    const plain = (/** @type {string} */ s) =>
      s.replace(/[&<"]/g, (c) => (c === "&" ? "&amp;" : c === "<" ? "&lt;" : "&quot;"));
    const opened = new Set(
      [...document.querySelectorAll("[aria-controls]")].map((b) => b.getAttribute("aria-controls")),
    );
    let out = `<title>${plain(document.title)}</title>`;
    let left = 40_000;
    (function read(/** @type {Node} */ n) {
      if (n instanceof Text) return void (out += plain(n.data.replace(/\s+/g, " ")));
      if (!(n instanceof Element) || out.length > 3e6 || !left--) return;
      const tag = n.localName;
      if (/^(script|style|noscript|template|svg|select|textarea|video|audio|canvas|math|object)$/.test(tag)) return;
      if (tag === "img") return void (out += `<img alt="${plain(n.getAttribute("alt") ?? "")}">`);
      const c = getComputedStyle(n);
      if (c.visibility === "hidden" && !folds.test(n.className + "")) return;
      if (c.display === "none" && !folds.test(`${n.className} ${n.id}`) && !(n.id && opened.has(n.id))) return;
      if (c.textDecorationLine.includes("line-through")) return;
      const own = keep.test(tag);
      if (own) {
        out += "<" + tag;
        for (const name of names) {
          const v = n.getAttribute(name);
          if (v) out += ` ${name}="${plain(v.slice(0, 300))}"`;
        }
        if (n instanceof HTMLAnchorElement && n.href) out += ` href="${plain(n.href)}"`;
        if (n instanceof HTMLIFrameElement) out += ` src="${plain(n.src || n.dataset.src || "")}"`;
        out += ">";
      }
      const kids =
        n instanceof HTMLSlotElement && n.assignedNodes().length ? n.assignedNodes() : (n.shadowRoot ?? n).childNodes;
      for (const k of kids) read(k);
      if (own && tag !== "br") out += `</${tag}>`;
    })(document.body);
    say({ say: "page", html: out });
  });
  on("take", (/** @type {{ what: string }} */ { what }) => {
    const s = selected();
    if (what === "note") note();
    else if (s) send(s.block, s.raw);
  });

  /* ── Code ── */
  const kinds = "pre, table.highlight, textarea[readonly]";
  function blockOf(/** @type {Node | null} */ n) {
    const el = n instanceof Element ? n : n?.parentElement;
    if (!el || el.closest("[contenteditable]:not([contenteditable=false])")) return null;
    const b = el.closest(kinds);
    if (b) return b.closest("table.highlight") || b;
    const c = el.closest("code");
    return c && /^(block|grid|flex)$/.test(getComputedStyle(c).display) && c.textContent.includes("\n") ? c : null;
  }
  /** Many pages keep a prompt out of what one can select. It is read all the same: only it tells what was typed from what
      was answered (client/src/features/site/code.ts takes it off). */
  const prompt = /^\s*(>>>|\.\.\.:?|In \[\d+\]:|[$%])\s*$/;
  /** The code as its author wrote it: no line numbers, no buttons, a line for every line. */
  function textOf(/** @type {Element} */ block) {
    if (block instanceof HTMLTextAreaElement) return block.value;
    let out = "";
    const line = () => {
      if (out && !out.endsWith("\n")) out += "\n";
    };
    (function read(/** @type {Node} */ n) {
      if (n instanceof Text) {
        out += n.data;
        return;
      }
      if (!(n instanceof Element)) return;
      if (n.localName === "br") {
        out += "\n";
        return;
      }
      const c = getComputedStyle(n);
      if (
        n !== block &&
        (c.display === "none" ||
          (c.userSelect === "none" && !prompt.test(n.textContent)) ||
          /^(button|style|script|svg)$/.test(n.localName) ||
          /(^|[\s_-])(line-?num(ber)?s?|linenos?|gutter|ln)([\s_-]|$)/i.test(n.getAttribute("class") || ""))
      )
        return;
      const own = n !== block && /^(block|flex|grid|list-item|table-row)$/.test(c.display),
        was = out.length;
      if (own) line();
      n.childNodes.forEach(read);
      if (own) {
        if (out.length === was) out += "\n";
        else line();
      }
    })(block);
    return (
      out
        .replace(/\u00a0/g, " ")
        .replace(/[ \t]+$/gm, "")
        .replace(/^\n+|\s+$/g, "") + "\n"
    );
  }
  /** What the page says about a block of code: the names it gives it and what is around it. */
  function namesOf(/** @type {Element | null} */ block) {
    const chain = [];
    for (let x = block?.querySelector("code") || block, i = 0; x && i < 5; x = up(x), i++)
      chain.push(
        x.getAttribute("class") || "",
        x.getAttribute("data-lang") || x.getAttribute("data-language") || x.getAttribute("lang") || "",
        x.getAttribute("data-filename") || x.getAttribute("title") || "",
      );
    return chain.join(" ").replace(/\s+/g, " ").trim();
  }
  /** Commands to type rather than a program to keep: they stand at a prompt, or the page says that they are for a shell, or
      every line of them begins with a command one knows. */
  const command =
    /^\s*(#|$|(sudo|git|make|cd|ls|cat|curl|wget|pip3?|python3?|node|npm|npx|docker|cargo|rustup|go|gcc|g\+\+|clang|cmake|apt(-get)?|brew|conda|uv|mkdir|cp|mv|tar|unzip|chmod|export|source|ssh|qemu\S*|\.\/\S+)( |$))/;
  const isShell = (/** @type {string} */ text, /** @type {string} */ names) => {
    const lines = text.trim().split("\n");
    return (
      lines.length <= 15 &&
      !/^#!|^\s*(function )?\w+ ?\(\) ?\{/m.test(text) &&
      (lines.some((l) => /^\s*[$%] \S/.test(l)) ||
        /(^|[\s-])(bash|sh|shell|console|zsh|terminal|shell-?session)(\s|$)/i.test(names) ||
        lines.every((l) => command.test(l)))
    );
  };
  function send(/** @type {Element | null} */ block, /** @type {string} */ text = textOf(block)) {
    const names = namesOf(block);
    // A name is often written just above the code, or in its frame's first line.
    const near = [
      block?.previousElementSibling,
      block?.parentElement?.previousElementSibling,
      block?.closest("figure")?.querySelector("figcaption"),
      block?.parentElement?.firstElementChild,
    ]
      .map((e) => (e && e !== block && e.textContent.length < 160 ? e.textContent.trim() : ""))
      .join("\n");
    say({
      say: "code",
      text,
      hints: {
        names,
        near: near.trim(),
        title: document.title,
        url: location.href,
        ...(isShell(text, names) ? { shell: true } : {}),
      },
    });
  }

  /* ── What floats on the page ── */
  let ui = /** @type {any} */ (null);
  const pen =
      '<svg viewBox="0 0 24 24"><path d="M12 20h9M16.4 3.600a2 2 0 0 1 3 3L7.500 18.500 3.500 19.500l1-4z"/></svg>',
    arrow = '<svg viewBox="0 0 24 24"><path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/></svg>';
  function make() {
    if (ui?.host.isConnected) return ui;
    const host = document.createElement("ocsr-tools"),
      dom = host.attachShadow({ mode: "closed" }),
      css = new CSSStyleSheet();
    css.replaceSync(`:host { all: initial; position: fixed; inset: 0 auto auto 0; margin: 0; padding: 0; border: 0; width: 0; height: 0; overflow: visible; background: none; }
      div { position: fixed; display: flex; align-items: center; padding: 3px; gap: 1px; border-radius: 9px; background: var(--raised, #141417); box-shadow: 0 0 0 1px var(--line-2, #2b2b31), 0 8px 24px -8px rgb(0 0 0 / .45); animation: in .12s cubic-bezier(.2, .8, .2, 1); } div[hidden] { display: none; }
      @keyframes in { from { opacity: 0; translate: 0 -3px; } } @media (prefers-reduced-motion: reduce) { div { animation: none; } }
      button { all: unset; box-sizing: border-box; display: flex; align-items: center; gap: 6px; height: 26px; padding: 0 9px 0 8px; border-radius: 6px; color: var(--ink-2, #c8c8d0); font: 500 11.5px/1 "JetBrains Mono", ui-monospace, "Cascadia Mono", Consolas, monospace; letter-spacing: -.015em; white-space: nowrap; cursor: default; user-select: none; } button[hidden] { display: none; }
      button:hover, button:focus-visible { background: var(--press, #222227); color: var(--ink, #f4f4f5); } svg { width: 14px; height: 14px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round; }
      .code { padding: 2px; } .code button { padding: 0 6px; gap: 0; } .code span { max-width: 0; overflow: hidden; opacity: 0; transition: max-width .18s cubic-bezier(.2, .8, .2, 1), opacity .12s, margin .18s; } .code button:hover span, .code button:focus-visible span { max-width: 150px; margin-left: 6px; opacity: 1; }`);
    dom.adoptedStyleSheets = [css];
    dom.innerHTML = `<div class="bar" role="toolbar" aria-label="Selection" hidden><button data-do="note">${pen}Note</button><button data-do="code">${arrow}Open in the editor</button></div><div class="code" hidden><button data-do="block" aria-label="Open in the editor">${arrow}<span>Open in the editor</span></button></div>`;
    host.popover = "manual";
    document.documentElement.append(host);
    ui = {
      host,
      bar: dom.querySelector(".bar"),
      code: dom.querySelector(".code"),
      toCode: dom.querySelector("[data-do=code]"),
    };
    dress();
    dom.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      e.stopPropagation();
    }); // keeps the selection
    dom.addEventListener("click", (e) => {
      e.stopPropagation();
      if (!e.isTrusted) return;
      const what = /** @type {Element} */ (e.target).closest("button")?.dataset.do;
      if (what === "note") note();
      else if (what === "code") {
        const s = selected();
        if (s) send(s.block, s.raw);
        hideBar();
      } else if (what === "block" && over) {
        send(over);
        hideCode();
      }
    });
    return ui;
  }
  const dress = () => {
    if (ui)
      for (const [k, v] of Object.entries(ocsr.now.colors))
        ui.host.style.setProperty("--" + k, /** @type {string} */ (v));
  };
  changed.add(() => {
    dress();
    if (marks.cssRules.length) paint();
  });
  /** On top of everything, even of the page's own dialogs. */
  const raise = () => {
    try {
      if (ui.host.matches(":popover-open")) ui.host.hidePopover();
      ui.host.showPopover();
    } catch {}
  };

  function hideBar() {
    if (!ui || ui.bar.hidden) return false;
    ui.bar.hidden = true;
    return true;
  }
  closers.add(hideBar);
  function showBar() {
    const s = selected();
    if (!s) return void hideBar();
    const u = make(),
      r = s.range.getClientRects(),
      end = r[r.length - 1];
    if (!end || end.bottom < 0 || end.top > innerHeight) return void hideBar();
    u.toCode.hidden = !s.block && !/[;{}]\s*\n|^\s*(def|class|#include|import|fn|func|SELECT)\b.*\n/m.test(s.raw);
    const fresh = u.bar.hidden;
    u.bar.hidden = false;
    if (fresh) raise();
    hideCode();
    const b = u.bar.getBoundingClientRect(),
      below = end.bottom + 8 + b.height < innerHeight;
    Object.assign(u.bar.style, {
      left: Math.max(6, Math.min(innerWidth - b.width - 6, end.right - b.width / 2)) + "px",
      top: (below ? end.bottom + 8 : Math.max(6, end.top - b.height - 8)) + "px",
    });
  }
  let timer = 0;
  const soon = (/** @type {number} */ ms) => {
    clearTimeout(timer);
    timer = setTimeout(showBar, ms);
  };
  addEventListener(
    "pointerup",
    (e) => {
      if (e.target === ui?.host) return;
      tree = /** @type {Document | ShadowRoot} */ (/** @type {Node} */ (e.composedPath()[0]).getRootNode());
      soon(10);
    },
    true,
  );
  addEventListener(
    "keyup",
    (e) => {
      if (e.shiftKey || e.key === "Shift" || (e.ctrlKey && e.key === "a")) soon(120);
    },
    true,
  );
  addEventListener(
    "pointerdown",
    (e) => {
      if (e.target !== ui?.host) hideBar();
    },
    true,
  );
  document.addEventListener("selectionchange", () => {
    if (chosen()?.isCollapsed) hideBar();
  });
  addEventListener(
    "scroll",
    () => {
      if (ui && !ui.bar.hidden) {
        ui.bar.hidden = true;
        soon(160);
      }
      hideCode();
    },
    { capture: true, passive: true },
  );

  let over = /** @type {Element | null} */ (null);
  function hideCode() {
    if (ui) ui.code.hidden = true;
    over = null;
  }
  /** In the corner of the block, beside the page's own buttons when it has some there. */
  function showCode(/** @type {Element} */ block) {
    const r = block.getBoundingClientRect();
    if (r.width < 90 || r.height < 24) return;
    over = block;
    const u = make(),
      fresh = u.code.hidden,
      says = isShell(textOf(block), namesOf(block)) ? "Into a terminal" : "Open in the editor";
    u.code.firstElementChild.ariaLabel = u.code.querySelector("span").textContent = says;
    u.code.hidden = false;
    if (fresh) raise();
    const w = 30,
      right = Math.min(r.right, innerWidth),
      top = Math.max(r.top, 0) + Math.min(6, Math.max(0, (r.height - w) / 2));
    let x = right - w - 6;
    u.code.style.visibility = "hidden";
    for (let i = 0; i < 5; i++) {
      const hit = /** @type {Document | ShadowRoot} */ (block.getRootNode())
        .elementFromPoint(x + w / 2, top + w / 2)
        ?.closest("button, a, [role=button], clipboard-copy, .copy, [class*=copy i]");
      if (!hit || hit.contains(block)) break;
      x = Math.min(x, hit.getBoundingClientRect().left) - w - 4;
    }
    Object.assign(u.code.style, {
      visibility: "",
      top: top + "px",
      left: "auto",
      right: Math.max(4, innerWidth - x - w) + "px",
    });
  }
  const at = (/** @type {PointerEvent} */ e) => {
    if (e.target === ui?.host || e.buttons) return;
    const b = blockOf(/** @type {Element} */ (e.composedPath()[0]));
    if (b === over) return;
    if (b && ui?.bar.hidden !== false) return showCode(b);
    // The page's own button may stand just outside the block; do not run away from the pointer on its way there.
    if (over) {
      const r = over.getBoundingClientRect();
      if (e.clientX < r.left - 8 || e.clientX > r.right + 8 || e.clientY < r.top - 8 || e.clientY > r.bottom + 8)
        hideCode();
    }
  };
  addEventListener("pointerover", at, { capture: true, passive: true });
  // Scrolling hides the button, and a pointer that is still on the same code enters nothing when it moves again.
  addEventListener("pointermove", (e) => over || at(e), { capture: true, passive: true });
  document.documentElement.addEventListener("pointerleave", hideCode);
}
