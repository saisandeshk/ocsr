// Runs in every page opened beside the code, before the page's own scripts, and does nothing in any other tab.
// Here: where the page is, the keys, the links, the scroll, the width, the sound and the dark look. In study.js: finding, notes, code.
/** @import { Place } from "../shared/helper.ts" */
// The app (app/preload.cjs) loads this only where it belongs.
var ocsr =
  chrome.runtime.app ||
  ([...location.ancestorOrigins].at(-1) === "chrome-extension://" + chrome.runtime.id && window.name !== "ocsr-app")
    ? start()
    : null;

function start() {
  const port = chrome.runtime.connect({ name: window.name }),
    say = (/** @type {any} */ m) => {
      try {
        port.postMessage(m);
      } catch {}
    };
  // Kept from before Dark Reader is loaded: it puts one of its own in this place, which does not answer.
  const request = /** @type {(m: any) => Promise<any>} */ (chrome.runtime.sendMessage.bind(chrome.runtime));
  /** @type {any} */
  let now = { role: "", chords: [], links: [], files: [], colors: {}, dark: false, mute: false };
  const asked = new Map(),
    changed = new Set();
  const on = (/** @type {string} */ ask, /** @type {(m: any) => void} */ f) => asked.set(ask, f);
  port.onMessage.addListener((m) => asked.get(m.ask)?.(m));

  /* ── Nothing is shown until we know how: no white flash before a dark page ── */
  const veil = new CSSStyleSheet();
  veil.replaceSync("html { visibility: hidden !important }");
  document.adoptedStyleSheets.push(veil);
  const small = new CSSStyleSheet();
  small.replaceSync(
    ":where(html) { scrollbar-width: thin } img[data-ocsr=ink] { filter: invert(1) hue-rotate(180deg); background: none !important } img:is([data-ocsr=paper], [data-ocsr=sheet]) { filter: invert(.94) hue-rotate(180deg) } img[data-ocsr=sheet] { background: #fff !important } img[data-ocsr=bright] { filter: brightness(.86) }",
  );
  document.adoptedStyleSheets.push(small);
  // A page that is dark by itself seldom tells the browser, which then puts a white bar beside it.
  const bar = new CSSStyleSheet();
  bar.replaceSync(":where(html) { scrollbar-color: #6b6b6b transparent }");
  const bars = (/** @type {boolean} */ dark) => {
    const others = document.adoptedStyleSheets.filter((s) => s !== bar);
    document.adoptedStyleSheets = dark ? [...others, bar] : others;
  };
  const unveil = () => {
    if (!document.adoptedStyleSheets.includes(veil)) return;
    document.adoptedStyleSheets = document.adoptedStyleSheets.filter((s) => s !== veil);
    paper();
    document.readyState === "loading" ? addEventListener("DOMContentLoaded", greet) : greet();
  };
  /** The field a page begins with, as that of a search. It could not have the keyboard while nothing was to be seen, and in a frame
      the browser never gives it by itself. Only for whoever has gone to the page: nobody who writes elsewhere loses it. */
  const greet = () => {
    if (now.role !== "site" || location.hash.length > 1) return;
    for (const field of /** @type {NodeListOf<HTMLElement>} */ (document.querySelectorAll("[autofocus]")))
      if (document.hasFocus() && document.activeElement === document.body) field.focus();
  };
  setTimeout(unveil, 1500);
  on("settle", (m) => {
    const first = !now.role;
    now = m;
    if (first) {
      if (m.role === "site") follow();
      if (m.role === "player") captions();
      else if (m.role === "site") {
        size = { scale: m.scale ?? 1, needs: m.needs ?? 0 };
        scrolling();
        width();
        addEventListener("DOMContentLoaded", paper);
      }
      listen();
      written();
    }
    darken();
    hush(m.mute);
    changed.forEach((f) => f(m));
  });

  let heard = false;
  function listen() {
    if (now.role !== "player") links();
    keys();
    addEventListener("ocsr:heard", () => (heard = true));
  }
  /** A page can write itself anew when it is already there (document.open). That takes away everything that was put into it,
      also what listens. */
  function written() {
    let root = document.documentElement;
    new MutationObserver(() => {
      if (!document.documentElement || document.documentElement === root) return;
      root = document.documentElement;
      heard = false;
      dispatchEvent(new Event("ocsr:heard"));
      if (heard) return;
      document.adoptedStyleSheets.push(small);
      listen();
      if (worn) {
        worn = "";
        DarkReader.disable();
      }
      void darken();
    }).observe(document, { childList: true });
  }

  /* ── Where the page is ── */
  function follow() {
    const here = (/** @type {string} */ nav, /** @type {number | undefined} */ status = undefined) =>
      say({
        say: "here",
        url: location.href,
        key: navigation.currentEntry?.key || "",
        nav,
        status,
        type: document.contentType,
      });
    let title = "",
      icon = "";
    const name = () => {
      const loading = document.readyState === "loading",
        // Every chapter of some books has the title of the book. What this one is about stands at its top. (Its innerText is
        // empty as long as the page waits for its dark look.)
        head = loading
          ? ""
          : (document.querySelector("h1")?.textContent ?? "")
              .replace(/\s+/g, " ")
              .replace(/[¶#§]\s*$/, "") // the link to the heading itself, which one sees only under the pointer
              .trim()
              .slice(0, 200);
      if (document.title && document.title + head !== title) {
        title = document.title + head;
        say({ say: "title", title: document.title.slice(0, 300), ...(head ? { head } : {}) });
      }
      if (loading) return;
      const list = /** @type {HTMLLinkElement[]} */ ([...document.querySelectorAll('link[rel~="icon" i]')]),
        best =
          list.find((l) => /svg/.test(l.type + l.href)) ||
          list.find((l) => /32|48|64|96/.test(String(l.sizes))) ||
          list[0],
        url = best?.href || new URL("/favicon.ico", location.href).href;
      if (url !== icon) say({ say: "icon", url: (icon = url) });
    };
    const [asked] = /** @type {any[]} */ (performance.getEntriesByType("navigation"));
    here(navigation.activation?.navigationType || "push", asked?.responseStatus);
    navigation.addEventListener("currententrychange", (/** @type {any} */ e) => {
      if (e.navigationType) here(e.navigationType);
    });
    const begin = () => {
      name();
      new MutationObserver(name).observe(document.head || document.documentElement, {
        childList: true,
        subtree: true,
        characterData: true,
      });
    };
    document.readyState === "loading" ? addEventListener("DOMContentLoaded", begin) : begin();
    on("traverse", ({ key }) => navigation.traverseTo(key));
    on("reload", () => location.reload());
    // To and from cookies.js, which lives in the page's own world and cannot speak to the helper itself.
    on("cookies", ({ list }) =>
      document.dispatchEvent(new CustomEvent("ocsr:cookies", { detail: JSON.stringify(list) })),
    );
    // Only the cookie's own fields are forwarded, and "wrote" is fixed: the page's world dispatches this event, so a page
    // must not be able to name another message and have the app act on it.
    document.addEventListener("ocsr:wrote", (/** @type {any} */ e) => {
      try {
        const { name, secure, sameSite } = JSON.parse(e.detail);
        say({ say: "wrote", name, secure, sameSite });
      } catch {}
    });
  }

  /* ── The app's keys. In a text field of the page, the page comes first ──
     A page can make up any event: a key that nobody pressed would start a program here. So only what the reader did counts,
     and `isTrusted` says so: a page cannot set it. */
  const field = (/** @type {any} */ el) =>
    !!el?.closest?.(
      "textarea, select, [contenteditable]:not([contenteditable=false]), [role=textbox], input:not([type=checkbox], [type=radio], [type=button], [type=submit], [type=range])",
    );
  // As in the app: the letter on the key, or its place where that is no Latin letter.
  const chord = (/** @type {KeyboardEvent} */ e) => {
    if (e.key.length === 1 && e.getModifierState("AltGraph")) return e.key;
    const k = /^[a-z]$/i.test(e.key)
      ? e.key.toUpperCase()
      : e.key === "+"
        ? "="
        : e.code.startsWith("Key")
          ? e.code.slice(3)
          : e.code.startsWith("Digit")
            ? e.code.slice(5)
            : {
                BracketLeft: "[",
                BracketRight: "]",
                Slash: "/",
                Period: ".",
                Comma: ",",
                Backslash: "\\",
                Backquote: "Backquote",
                Space: "Space",
                Minus: "-",
                Equal: "=",
                Semicolon: ";",
                Quote: "'",
              }[e.code] ||
              { " ": "Space", "`": "Backquote" }[e.key] ||
              e.key;
    return [(e.ctrlKey || e.metaKey) && "Mod", e.altKey && "Alt", e.shiftKey && "Shift", k].filter(Boolean).join("+");
  };
  function keys() {
    const press = (/** @type {KeyboardEvent} */ e) => {
      const c = chord(e);
      if (!e.isTrusted || e.isComposing || !now.chords.includes(c)) return false;
      e.preventDefault();
      e.stopImmediatePropagation();
      say({ say: "key", chord: c });
      return true;
    };
    addEventListener(
      "keydown",
      (e) => {
        if (!field(e.composedPath()[0])) press(e);
      },
      true,
    );
    addEventListener("keydown", (e) => {
      if (e.defaultPrevented) return;
      const el = /** @type {HTMLElement} */ (e.composedPath()[0]);
      if (field(el) && press(e)) return;
      if (e.isTrusted && e.key === "Escape" && !e.isComposing && !document.fullscreenElement) {
        if ([...closers].some((f) => f())) return;
        if (field(el)) el.blur();
        else say({ say: "key", chord: "Escape" });
      }
    });
    // Ctrl and the wheel zoom this page, not the whole window. Listening only while Ctrl is down keeps scrolling smooth.
    const wheel = (/** @type {WheelEvent} */ e) => {
      if (!e.isTrusted || !e.ctrlKey) return;
      e.preventDefault();
      say({ say: "zoom", by: e.deltaY < 0 ? 1 : -1 });
    };
    if (now.role !== "player") {
      addEventListener(
        "keydown",
        (e) => {
          if (e.key === "Control" && !e.repeat) addEventListener("wheel", wheel, { passive: false });
        },
        true,
      );
      for (const n of ["keyup", "blur"])
        addEventListener(
          n,
          (/** @type {any} */ e) => {
            if (n === "blur" || e.key === "Control") removeEventListener("wheel", wheel);
          },
          true,
        );
    }
  }
  /** What Esc closes first: study.js adds its own things. Each says whether it closed something. @type {Set<() => boolean>} */
  const closers = new Set();

  /* ── Links: some open beside this page, some the app opens in its own way, and files go into the workspace ── */
  function links() {
    // A script may press a link for the reader who has just pressed its button, but not by itself. The browser's own word for
    // that (navigator.userActivation) says yes after a click anywhere in the desk: it travels with the helper's messages.
    let touched = 0;
    for (const n of ["pointerdown", "keydown"])
      addEventListener(n, (e) => e.isTrusted && (touched = Date.now()), { capture: true, passive: true });
    const follow = (/** @type {MouseEvent} */ e) => {
      if (e.defaultPrevented || e.button > 1) return;
      const a = /** @type {HTMLAnchorElement | undefined} */ (
        e.composedPath().find((n) => n instanceof HTMLAnchorElement && n.href)
      );
      if (!a || !/^https?:$/.test(a.protocol) || !(e.isTrusted || Date.now() - touched < 1000)) return;
      const is = (/** @type {string[]} */ list) => list.some((r) => new RegExp(r, "i").test(a.href)),
        file = now.files && (a.hasAttribute("download") || is(now.files));
      if (file && e.button === 0 && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        return say({ say: "take", url: a.href, name: a.download || undefined });
      }
      if (file || a.hasAttribute("download")) return;
      const aside = e.button === 1 || e.ctrlKey || e.metaKey,
        target = (a.target || document.querySelector("base")?.target || "").toLowerCase(),
        own = a.hostname !== location.hostname || /\.pdf$/i.test(a.pathname);
      if (
        aside ||
        (target && !["_self", "_top", "_parent"].includes(target) && !window.frames[target]) ||
        (own && is(now.links))
      ) {
        e.preventDefault();
        say({ say: "open", url: a.href, quiet: aside && !e.shiftKey });
      } else if (target === "_top" || target === "_parent") {
        e.preventDefault();
        if (now.role === "site") location.href = a.href;
        else say({ say: "open", url: a.href, quiet: false });
      }
    };
    addEventListener("click", follow);
    addEventListener("auxclick", follow);
    // The mouse's own back and forward buttons would move the whole window.
    addEventListener(
      "mouseup",
      (e) => {
        if (e.isTrusted && (e.button === 3 || e.button === 4)) {
          e.preventDefault();
          say({ say: "key", chord: e.button === 3 ? "Alt+ArrowLeft" : "Alt+ArrowRight" });
        }
      },
      true,
    );
  }

  /* ── The place on the page ── */
  function scrolling() {
    const page = () => document.scrollingElement || document.documentElement;
    let timer = 0,
      settling = 0;
    const path = (/** @type {Element} */ el) => {
      const p = [];
      for (let x = el; x && x !== document.body; x = x.parentElement) {
        if (x.id && document.querySelectorAll("#" + CSS.escape(x.id)).length === 1) {
          p.unshift("#" + CSS.escape(x.id));
          return p.join(">");
        }
        p.unshift(`${x.localName}:nth-child(${[...x.parentElement.children].indexOf(x) + 1})`);
      }
      return "body>" + p.join(">");
    };
    addEventListener(
      "scroll",
      (e) => {
        const t = e.target === document ? page() : /** @type {Element} */ (e.target);
        if (settling || (t !== page() && t.clientHeight < innerHeight * 0.5) || field(t)) return;
        clearTimeout(timer);
        timer = setTimeout(
          () =>
            t.isConnected &&
            say({
              say: "scroll",
              at: { y: Math.round(t.scrollTop), h: t.scrollHeight, ...(t === page() ? {} : { box: path(t) }) },
            }),
          180,
        );
      },
      { capture: true, passive: true },
    );
    // Pages grow while they load, so the place is kept for a few seconds, or until the reader moves.
    on("scroll", (/** @type {{ at: Place }} */ { at }) => {
      clearInterval(settling);
      const until = Date.now() + 6000,
        stop = () => {
          clearInterval(settling);
          settling = 0;
          for (const n of ["wheel", "pointerdown", "keydown"]) removeEventListener(n, stop, true);
        };
      for (const n of ["wheel", "pointerdown", "keydown"]) addEventListener(n, stop, { capture: true, passive: true });
      const move = () => {
        const t = at.box ? document.querySelector(at.box) : page();
        if (t) {
          const whole = t.scrollHeight >= at.h * 0.97;
          t.scrollTo({ top: at.y * (whole ? t.scrollHeight / at.h : 1), behavior: "instant" });
          if (whole && document.readyState === "complete") return stop();
        }
        if (Date.now() > until) stop();
      };
      settling = setInterval(move, 120);
      move();
    });
  }

  /* ── Its width: many course pages are made for a whole screen, and here they have half of one ── */
  let size = { scale: 1, needs: 0 };
  on("size", (m) => (size = m));
  const tight = new CSSStyleSheet();
  /** How wide the page has to be for its text to be whole, or 0 when it is. Only text counts: for a picture or a table that
      sticks out, nobody wants to read everything smaller. What a page rolls or cuts off by itself is left to it. */
  function needs() {
    const root = document.documentElement,
      body = document.body,
      page = document.scrollingElement;
    if (!body || !page || [root, body].some((e) => /hidden|clip/.test(getComputedStyle(e).overflowX))) return 0;
    if (size.scale === 1 && page.scrollWidth <= page.clientWidth + 2) return 0;
    const room = Math.round(innerWidth * size.scale) - (innerWidth - page.clientWidth);
    // One that stands smaller already is measured as if it did not. Nothing is drawn in between.
    if (size.scale !== 1) {
      tight.replaceSync(`html { width: ${room}px !important }`);
      document.adoptedStyleSheets.push(tight);
    }
    const known = new Map(),
      apart = (/** @type {Element | null} */ e) => {
        if (!e || e === body || e === root) return false;
        if (!known.has(e)) {
          const s = getComputedStyle(e);
          known.set(e, s.overflowX !== "visible" || s.position === "fixed" || apart(e.parentElement));
        }
        return known.get(e);
      },
      walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT),
      range = document.createRange(),
      /** Where each text ends, and how long it is. @type {[number, number][]} */
      ends = [];
    let all = 0;
    for (let n = 0, t; n < 3000 && (t = /** @type {Text | null} */ (walk.nextNode())); n++) {
      const long = t.data.trim().length;
      if (long < 2 || !t.parentElement.checkVisibility() || apart(t.parentElement)) continue;
      range.selectNodeContents(t);
      const r = range.getBoundingClientRect();
      if (!r.width) continue;
      ends.push([r.right + page.scrollLeft, long]);
      all += long;
    }
    document.adoptedStyleSheets = document.adoptedStyleSheets.filter((s) => s !== tight);
    let past = 0;
    const [end] = ends.sort((a, b) => b[0] - a[0]).find(([, long]) => (past += long) > all * 0.02) ?? [0];
    return end > room + 2 ? Math.ceil(end) + 12 : 0;
  }
  /** Says so when it has changed. */
  const check = () => {
    const n = needs();
    if (Math.abs(n - size.needs) < 3) return false;
    say({ say: "wide", needs: n });
    return true;
  };
  function width() {
    let timer = 0;
    const soon = () => {
        clearTimeout(timer);
        timer = setTimeout(check, 200);
      },
      begin = () => {
        check();
        new ResizeObserver(soon).observe(document.body);
      };
    document.readyState === "loading" ? addEventListener("DOMContentLoaded", begin) : begin();
    addEventListener("load", check);
    addEventListener("resize", soon);
  }

  /* ── Sound: a page behind another tab keeps going, silently ── */
  const hushed = new Set();
  let silent = false;
  const quiet = (/** @type {any} */ m) => {
    if (silent && m instanceof HTMLMediaElement && !m.muted) {
      m.muted = true;
      hushed.add(m);
    }
  };
  function hush(/** @type {boolean} */ v) {
    if (v === silent) return;
    silent = v;
    if (v) document.querySelectorAll("video, audio").forEach(quiet);
    else {
      hushed.forEach((m) => (m.muted = false));
      hushed.clear();
    }
  }
  addEventListener("play", (e) => quiet(e.target), true);
  addEventListener("volumechange", (e) => quiet(e.target), true);
  on("mute", (m) => hush(m.on));

  /* ── The dark look ── */
  let inked = /** @type {() => void} */ (() => {});
  const ink = new Promise((done) => (inked = () => done(undefined)));
  on("ink", inked);
  /** Whether the page asks its browser for dark paper. */
  const dim = () => {
    const root = document.documentElement,
      scheme = root ? getComputedStyle(root).colorScheme : "";
    return /dark/.test(scheme) && (!/light/.test(scheme) || matchMedia("(prefers-color-scheme: dark)").matches);
  };
  /** In the app a page that names no background is as clear as glass, and its black words would stand on the desk's black. So it
      says what it expects to lie under it, once there is something to see: no white sheet while its styles are on the way. */
  function paper() {
    if (now.role === "site")
      requestAnimationFrame(() => {
        const veiled = document.adoptedStyleSheets.includes(veil);
        say({ say: "paper", color: worn || veiled ? "" : dim() ? "#121212" : "#fff" });
      });
  }
  /** Whether the page is dark by itself: whether most of its text lies on something dark. Asked when it is about to be drawn
      for the first time, once its styles are in. A dark color on the body alone may be no more than a frame around white. */
  function isDark() {
    const base = dim() ? 0 : 1;
    const brush = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true }),
      known = new Map(); // a canvas reads every way to write a color
    const light = (/** @type {string} */ color) => {
      brush.clearRect(0, 0, 1, 1);
      brush.fillStyle = color;
      brush.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = brush.getImageData(0, 0, 1, 1).data;
      return a < 128 ? null : (0.299 * r + 0.587 * g + 0.114 * b) / 255;
    };
    const behind = (/** @type {Element | null} */ el) => {
      if (!el) return base;
      if (!known.has(el)) known.set(el, light(getComputedStyle(el).backgroundColor) ?? behind(el.parentElement));
      return known.get(el);
    };
    let dark = 0,
      all = 0;
    for (const el of [...document.querySelectorAll("p, li, td, dd, h1, h2, h3")].slice(0, 300)) {
      const r = el.getBoundingClientRect(),
        size = r.width * Math.max(0, Math.min(r.bottom, innerHeight * 2) - Math.max(r.top, 0));
      if (size > 0) {
        all += size;
        if (behind(el) < 0.3) dark += size;
      }
    }
    return all ? dark > all / 2 : behind(document.body || document.documentElement) < 0.3;
  }
  let worn = "",
    /** A page that colors its body alone means the whole sheet. Dark Reader gives the sheet a color of its own, and the body would
     *  be a box on it. */
    whole = false,
    turn = 0,
    /** What this site needs to look right. @type {any} */
    cure = null;
  async function darken() {
    const mine = ++turn;
    if (!now.dark) {
      bars(false);
      if (worn) {
        worn = "";
        DarkReader.disable();
        drawings.disconnect();
        fresh.disconnect();
        document.querySelectorAll("img[data-ocsr]").forEach((i) => i.removeAttribute("data-ocsr"));
        paper();
      }
      return unveil();
    }
    if (worn) return wear();
    // An older desk page does not know what this site needs. Then it gets what all sites get.
    [cure] = await Promise.all([cure ?? request({ fixes: document.baseURI }).catch(() => null), ink]);
    if (typeof DarkReader === "undefined") return unveil();
    await new Promise((done) => (document.hidden ? done(0) : requestAnimationFrame(done)));
    if (mine !== turn) return;
    if (now.force || !isDark()) wear();
    else bars(!dim());
    // A page that becomes smaller does so before it is seen.
    if (now.role === "site" && check())
      await new Promise((done) => {
        addEventListener("resize", done, { once: true });
        setTimeout(done, 150);
      });
    requestAnimationFrame(unveil);
  }
  // Pictures are looked at shortly before they come into view (inside a frame, the margin counts only from the document).
  // The helper does the looking: a page may not read another site's pictures.
  const looked = new WeakMap(),
    drawings = new IntersectionObserver(
      (seen) => {
        for (const { isIntersecting, target } of seen) {
          if (!isIntersecting) continue;
          const i = /** @type {HTMLImageElement} */ (target),
            src = i.currentSrc;
          drawings.unobserve(i);
          void request({ drawing: src }).then(
            (k) => {
              if (worn && i.currentSrc === src)
                k && (k !== "sheet" || i.width > 140) ? i.setAttribute("data-ocsr", k) : i.removeAttribute("data-ocsr");
            },
            () => {},
          );
        }
      },
      { root: document, rootMargin: "800px" },
    );
  const pictures = () => {
    for (const i of document.images)
      if (looked.get(i) !== i.currentSrc && /^(https?|data):/.test(i.currentSrc) && i.width > 12) {
        looked.set(i, i.currentSrc);
        drawings.observe(i);
      }
  };
  let later = 0;
  const soon = () => {
      clearTimeout(later);
      later = setTimeout(pictures, 200);
    },
    fresh = new MutationObserver(soon);
  addEventListener("load", () => worn && soon(), true);
  function wear() {
    const { surface, "ink-2": text, path } = now.colors,
      next = [surface, text, path].join();
    if (next === worn) return;
    if (!worn) {
      const [sheet, body] = [document.documentElement, document.body].map((e) => e && getComputedStyle(e)),
        clear = "rgba(0, 0, 0, 0)";
      whole = sheet.backgroundColor === clear && sheet.backgroundImage === "none" && body?.backgroundColor !== clear;
      fresh.observe(document, { childList: true, subtree: true });
      soon();
    }
    worn = next;
    paper();
    // Its own way asks for nothing that is not encrypted, but old pages on a secure address still link such sheets.
    DarkReader.Plugins = {
      fetch: async (/** @type {{ url: string, responseType: string }} */ { url, responseType }) => {
        const r = await request({ sheet: url });
        if (!r) throw new Error("No style sheet at " + url);
        if (responseType === "data-url") return r.data;
        return new TextDecoder().decode(Uint8Array.from(atob(r.data.split(",")[1]), (c) => c.charCodeAt(0)));
      },
    };
    const fixes = cure ?? { invert: [], css: "", ignoreInlineStyle: [], ignoreImageAnalysis: [], ignoreCSSUrl: [] };
    DarkReader.enable(
      {
        brightness: 100,
        contrast: 96,
        sepia: 0,
        darkSchemeBackgroundColor: surface,
        darkSchemeTextColor: text,
        selectionColor: path,
      },
      {
        ...fixes,
        css:
          fixes.css + (whole ? "\n@layer darkreader { :root:root { background-color: transparent !important } }" : ""),
        disableStyleSheetsProxy: true,
        disableCustomElementRegistryProxy: true,
      },
    );
  }

  /* ── A page that is only there for its video ── */
  /** @type {{ do: (what: string, at: number) => void } | null} */
  let film = null;
  on("film", (/** @type {{ do?: string, at?: number }} */ m) => {
    if (!/(^|\.)youtube\.com$/.test(location.hostname)) return;
    film ??= project();
    if (m.do) film.do(m.do, m.at ?? 0);
  });
  function project() {
    const only = new CSSStyleSheet();
    // Its player fills the window. What YouTube has to ask first (its cookies) stays to be seen.
    only.replaceSync(`html { overflow: hidden !important; background: #000 !important }
      body, body * { visibility: hidden !important }
      #movie_player, ytd-consent-bump-v2-lightbox { visibility: visible !important }
      #movie_player *, ytd-consent-bump-v2-lightbox * { visibility: inherit !important }
      #movie_player { position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important; z-index: 2147483000 !important; border-radius: 0 !important }
      #movie_player video { inset: 0 !important; width: 100vw !important; height: 100vh !important; object-fit: contain !important }`);
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, only];
    /** What is said, from the list that YouTube shows beside its videos: the captions themselves are handed out only once. */
    const words = async () => {
      const id = new URL(location.href).searchParams.get("v"),
        rows = () => [...document.querySelectorAll("transcript-segment-view-model, ytd-transcript-segment-renderer")],
        wait = (/** @type {number} */ ms) => new Promise((r) => setTimeout(r, ms));
      for (let i = 0; i < 40 && !rows().length; i++) {
        // The button is in the description, which comes after the video. Once is enough, and twice does no harm.
        if (i % 12 === 0)
          /** @type {HTMLElement | null} */ (
            document.querySelector("ytd-video-description-transcript-section-renderer button")
          )?.click();
        await wait(350);
      }
      await wait(300); // the last of them
      const seconds = (/** @type {string} */ t) => t.split(":").reduce((s, n) => s * 60 + Number(n), 0),
        said = (/** @type {Element} */ r, /** @type {string} */ what) =>
          (r.querySelector(what)?.textContent ?? "").replace(/\s+/g, " ").trim(),
        lines = rows()
          .map((r) => ({
            at: seconds(said(r, "[class$=Timestamp], .segment-timestamp")),
            text: said(r, "span[role=text], .segment-text"),
          }))
          .filter((l) => l.text && Number.isFinite(l.at));
      if (!lines.length || new URL(location.href).searchParams.get("v") !== id) return;
      say({
        say: "captions",
        video: id,
        lang: "en",
        lines: lines.map((l, i) => ({ ...l, for: Math.max(1, (lines[i + 1]?.at ?? l.at + 5) - l.at) })),
      });
    };
    /** The page plays by itself as soon as it can. Here somebody says when. It has to have begun, though: a player that is stopped
     *  before that never loads the rest of its film. So it begins without a sound, and then it waits. */
    let wanted = false,
      begun = false,
      loud = true,
      last = "",
      told = 0;
    const video = () => /** @type {HTMLVideoElement | null} */ (document.querySelector("#movie_player video")),
      advert = () => !!document.querySelector("#movie_player.ad-showing"),
      tell = () => {
        const v = video();
        if (!v) return;
        const sorry = /** @type {HTMLElement | null} */ (document.querySelector("#movie_player .ytp-error"))?.innerText;
        if (sorry) return stopped(sorry);
        const ad = advert(),
          phase = !wanted
            ? "idle"
            : v.ended && !ad
              ? "ended"
              : v.paused
                ? "paused"
                : ad || v.readyState < 3
                  ? "waiting"
                  : "playing",
          now = Date.now();
        if (phase === last && now - told < 200) return;
        last = phase;
        told = now;
        // While an advertisement runs, its time is not the lecture's.
        const time = ad ? {} : { at: v.currentTime, ...(Number.isFinite(v.duration) ? { length: v.duration } : {}) };
        say({ say: "film", phase, ...time, item: new URL(location.href).searchParams.get("v") ?? undefined });
      };
    /** It has given up. That is said once: the desk loads the page anew when somebody wants it to go on. */
    let over = false;
    const stopped = (/** @type {string} */ error) => {
      if (over) return;
      over = true;
      say({ say: "film", phase: "idle", error: error.replace(/\s+/g, " ").slice(0, 200) });
    };
    setInterval(() => document.querySelector("#movie_player .ytp-error") && tell(), 1000);
    for (const e of [
      "timeupdate",
      "play",
      "playing",
      "pause",
      "ended",
      "waiting",
      "seeked",
      "durationchange",
      "loadedmetadata",
    ])
      document.addEventListener(
        e,
        (m) => {
          const v = video();
          if (!v || m.target !== v) return;
          if (!wanted && !begun && !advert()) {
            if (e === "play" && !v.muted) {
              loud = false;
              v.muted = true;
            }
            if (e !== "timeupdate" || v.paused || !v.currentTime) return;
            begun = true;
            v.pause();
            if (!loud) v.muted = false;
          }
          tell();
        },
        true,
      );
    /** From now on it plays when somebody says so, here or in the picture itself. */
    const go = () => {
      wanted = true;
      const v = video();
      if (v && !loud && !begun) v.muted = false;
      begun = true;
    };
    for (const e of ["pointerdown", "keydown"]) addEventListener(e, (m) => m.isTrusted && go(), true);
    // The player may still be on its way.
    const until = Date.now() + 15_000,
      look = setInterval(() => {
        if (video()?.readyState) tell();
        if (video()?.readyState || Date.now() > until) clearInterval(look);
      }, 250);
    dispatchEvent(new Event("resize"));
    return {
      do(what, at) {
        const v = video();
        if (!v) return;
        if (what === "play") {
          go();
          void v.play().catch(() => {});
        } else if (what === "pause") v.pause();
        else if (what === "seek") v.currentTime = at;
        else if (what === "rate") v.playbackRate = at;
        else if (what === "words") void words();
      },
    };
  }

  /* ── A video player inside the app: the captions it has loaded, for the transcript ── */
  function captions() {
    if (!/(^|\.)youtube(-nocookie)?\.com$/.test(location.hostname)) return;
    const done = new Set();
    new PerformanceObserver((list) => {
      for (const { name } of list.getEntries())
        if (name.includes("/api/timedtext?") && !done.has(name)) {
          done.add(name);
          void read(new URL(name));
        }
    }).observe({ type: "resource", buffered: true });
    const read = async (/** @type {URL} */ url) => {
      url.searchParams.set("fmt", "json3");
      const r = await fetch(url)
        .then((r) => r.json())
        .catch(() => null);
      if (!r?.events) return;
      const lines = r.events
        .map((/** @type {any} */ e) => ({
          at: e.tStartMs / 1000,
          for: (e.dDurationMs || 0) / 1000,
          text: (e.segs || [])
            .map((/** @type {any} */ s) => s.utf8)
            .join("")
            .replace(/\s+/g, " ")
            .trim(),
        }))
        .filter((/** @type {any} */ l) => l.text);
      if (lines.length)
        say({
          say: "captions",
          video: url.searchParams.get("v"),
          lang: url.searchParams.get("tlang") || url.searchParams.get("lang"),
          lines,
        });
    };
  }
  return {
    say,
    on,
    field,
    closers,
    changed,
    get now() {
      return now;
    },
  };
}
