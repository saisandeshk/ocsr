// Keeps advertising, trackers and cookie notices out of websites, and out of the videos beside the code, as Brave does. What to
// keep out stands in the lists that many people keep together (EasyList, uBlock Origin); Ghostery's engine reads them.
import { FiltersEngine, fullLists, Request } from "@ghostery/adblocker";
import { mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const DAYS = 3;
export class Quiet {
  /** @type {FiltersEngine | null} */
  engine = null;
  /** Hosts where the reader wants to see everything. @type {Set<string>} */
  loud = new Set();
  on = true;
  /** @param {string} file Where the lists are kept, already read. @param {(url: string) => Promise<any>} get */
  constructor(file, get) {
    this.file = file;
    this.get = get;
  }
  /** `fresh`: look for newer lists when these are old. */
  async start(fresh = true) {
    let old = Infinity;
    try {
      old = Date.now() - statSync(this.file).mtimeMs;
      this.engine = FiltersEngine.deserialize(new Uint8Array(readFileSync(this.file)));
    } catch {
      this.engine = null; // none yet, or from another version of the engine
      old = Infinity;
    }
    if (!fresh || old < DAYS * 86_400_000) return;
    try {
      const engine = await FiltersEngine.fromLists(this.get, fullLists, { enableCompression: true });
      this.engine = engine;
      mkdirSync(dirname(this.file), { recursive: true });
      writeFileSync(this.file + ".new", engine.serialize());
      renameSync(this.file + ".new", this.file);
    } catch {} // the next start tries again
  }
  /** Whether a page of this host is to be left as it is. GitHub always is: the lists bring scripts, and whoever could change a list
   *  could then act there in the name of the reader, whose account may publish programs, this one too. It has no advertising. */
  leaves = (/** @type {string} */ host) =>
    !this.on || !this.engine || this.loud.has(host) || /(^|\.)github\.com$/.test(host);
  /** What becomes of a request, or nothing when it may go on. `top` is the host of the page it is for.
   * @param {{ url: string, resourceType: string }} d @param {string} by @param {string} top */
  answer(d, by, top) {
    if (this.leaves(top) || d.resourceType === "mainFrame") return null;
    const { match, redirect } = this.engine.match(
      Request.fromRawDetails({ url: d.url, sourceUrl: by, type: /** @type {any} */ (d.resourceType) }),
    );
    // Some scripts are missed by the page that asked for them. They get one that does nothing.
    return redirect ? { redirectURL: redirect.dataUrl } : match ? { cancel: true } : null;
  }
  /** What a page wears against what is written into it: at its start, and later for what has come into it.
   * @param {string} url @param {string} top @param {{ classes: string[], ids: string[], hrefs: string[] }} [seen] */
  dress(url, top, seen) {
    const u = URL.parse(url);
    if (!u || this.leaves(top)) return null;
    const { active, styles, scripts } = this.engine.getCosmeticsFilters({
      url,
      hostname: u.hostname,
      domain: Request.fromRawDetails({ url }).domain,
      ...seen,
      getBaseRules: !seen,
      getInjectionRules: !seen,
      getRulesFromHostname: !seen,
      getRulesFromDOM: !!seen,
      getExtendedRules: false,
    });
    return active ? { styles, scripts } : null;
  }
}
