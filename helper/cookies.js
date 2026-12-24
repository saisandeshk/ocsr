// Runs beside the page's own scripts. The browser sends a site's cookies with every request from the desk, but hides most of
// them from the scripts of a page that lies inside another one: a site would be signed in, and yet not find the token it has
// to send along, and ask about cookies again on every page. Here its scripts get what they would have in a tab, and no more:
// cookies that are closed to scripts everywhere (HttpOnly) never come here.
if (
  location.ancestorOrigins.length === 1 &&
  location.ancestorOrigins[0].startsWith("chrome-extension:") &&
  window.name !== "ocsr-app"
) {
  const { get, set } = Object.getOwnPropertyDescriptor(Document.prototype, "cookie"),
    nameOf = (/** @type {string} */ c) => c.split("=", 1)[0].trim();
  /** What the helper found, each as "name=value". @type {string[]} */
  let jar = [];
  document.addEventListener("ocsr:cookies", (/** @type {any} */ e) => {
    jar = JSON.parse(e.detail);
  });
  const over = (/** @type {string} */ v) => {
    const age = /;\s*max-age\s*=\s*(-?\d+)/i.exec(v),
      end = /;\s*expires\s*=\s*([^;]+)/i.exec(v);
    return age ? Number(age[1]) <= 0 : !!end && Date.parse(end[1]) <= Date.now();
  };
  Object.defineProperty(Document.prototype, "cookie", {
    configurable: true,
    enumerable: true,
    get() {
      const seen = get.call(this);
      if (this !== document || !jar.length) return seen;
      const now = seen ? seen.split("; ") : [],
        names = new Set(now.map(nameOf));
      return [...jar.filter((c) => !names.has(nameOf(c))), ...now].join("; ");
    },
    // Written in the one way the browser accepts from here, so its own rules (path, domain, lifetime) decide at once. The
    // helper then gives the cookie the attributes the page meant it to have.
    set(value) {
      const v = String(value);
      if (this !== document || !isSecureContext || /;\s*partitioned/i.test(v)) return set.call(this, v);
      set.call(this, v + "; SameSite=None; Secure");
      const name = nameOf(v.split(";", 1)[0]);
      if (over(v)) jar = jar.filter((c) => nameOf(c) !== name);
      document.dispatchEvent(
        new CustomEvent("ocsr:wrote", {
          detail: JSON.stringify({
            name,
            secure: /;\s*secure\b/i.test(v),
            sameSite: /;\s*samesite\s*=\s*(\w+)/i.exec(v)?.[1].toLowerCase() || "unspecified",
          }),
        }),
      );
    },
  });
}
