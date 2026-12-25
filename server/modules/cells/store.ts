// Pictures and long texts of results. Windows get a name for them and fetch them when they are in view.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import type { Data, Output, Ref, Shown } from "../../../shared/cells.ts";

type Kept = { type: string; body: Buffer; at: number };
const LONG = 24 << 10;
const PLOTLY = "application/vnd.plotly.v1+json";
const CONTROL = "application/vnd.jupyter.widget-view+json";
// Without its scripts it would be nothing. (Tables that Colab saved and scikit-learn's models have some they can do without.)
const LIVE = /<(?:script|iframe|object|embed|canvas)\b/i;
const STILL = /<table\b[^>]*\bdataframe\b|\bsk-top-container\b/;
const GRACE = 30_000; // a window may be fetching what was just replaced

export class Store {
  private all = new Map<string, Kept>();
  private files = new Map<string, Ref>();
  put(type: string, body: Buffer): Ref {
    const ref = createHash("sha1").update(type).update(body).digest("base64url");
    const old = this.all.get(ref);
    if (old) old.at = Date.now();
    else this.all.set(ref, { type, body, at: Date.now() });
    return { ref, size: body.length };
  }
  /** A file that a library brings, its script most of all. */
  file(type: string, path: string): Ref | undefined {
    try {
      const ref = this.files.get(path) ?? this.put(type, readFileSync(path));
      this.files.set(path, ref);
      return ref;
    } catch {
      return undefined;
    }
  }
  get(ref: string) {
    return this.all.get(ref);
  }
  text(d: string | Ref | undefined): string {
    return !d ? "" : typeof d === "string" ? d : (this.all.get(d.ref)?.body.toString() ?? "");
  }
  /** Results as Python or a notebook gives them: pictures in base64, the rest as text or JSON. */
  data(from: Record<string, unknown>): Data {
    const out: Data = {};
    for (const [kind, v] of Object.entries(from)) {
      if (v === null || v === undefined) continue;
      const text =
        typeof v === "string"
          ? v
          : Array.isArray(v) && v.every((x) => typeof x === "string")
            ? v.join("")
            : JSON.stringify(v);
      if (/^(image|audio|video)\/(?!svg)|\/pdf$/.test(kind)) out[kind] = this.put(kind, Buffer.from(text, "base64"));
      else out[kind] = text.length > LONG ? this.put(kind, Buffer.from(text)) : text;
    }
    return out;
  }
  /** Something shown, as windows get it. */
  shown(from: Record<string, unknown>): Shown {
    const data = this.data(from);
    const html = this.text(data["text/html"]);
    const live = data[PLOTLY] ? PLOTLY : LIVE.test(html) && !STILL.test(html) ? "text/html" : "";
    const control = (from[CONTROL] as { model_id?: unknown } | undefined)?.model_id;
    if (typeof control === "string") return { t: "show", data, control };
    if (!live) return { t: "show", data };
    const body = this.put(live, Buffer.from(this.text(data[live])));
    data[live] = body;
    return { t: "show", data, live: body };
  }
  /** Forgets what nothing shows any more. */
  sweep(shown: string[]) {
    const used = new Set([...shown, ...[...this.files.values()].map((r) => r.ref)]);
    const old = Date.now() - GRACE;
    for (const [ref, k] of this.all) if (k.at < old && !used.has(ref)) this.all.delete(ref);
  }
}
