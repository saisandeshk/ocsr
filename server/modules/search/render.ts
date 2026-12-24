// One of several threads that turn documents into plain text for the index.
import { createHash } from "node:crypto";
import { parentPort, workerData } from "node:worker_threads";
import { Library, worded } from "../content/library.ts";
export type Piece = { kind: "section" | "word"; anchor: string; head: string; words: string; body: string };
export type Rendered =
  | {
      ref: string;
      hash: string;
      kind: string;
      title: string;
      no: string;
      course: string;
      part: string;
      topics: string[];
      pieces: Piece[];
    }
  | { ref: string; error: string };

const lib = new Library(workerData.cache, workerData.sources);
const text = (html: string) =>
  worded(html)
    .replace(/<[^>]+>/g, " ")
    .replace(
      /&(lt|gt|amp|quot|#39|nbsp);/g,
      (_, e) => ({ lt: "<", gt: ">", amp: "&", quot: '"', "#39": "'", nbsp: " " })[e as "lt"]!,
    )
    .replace(/\s+/g, " ")
    .trim();
parentPort!.on("message", async (ref: string) => {
  try {
    const d = await lib.doc(ref);
    const words = [
      ...d.html.matchAll(
        /<tr><th scope="row" id="([^"]+)">([\s\S]*?)<\/th><td>([\s\S]*?)<\/td>(?:<td>([\s\S]*?)<\/td>)?/g,
      ),
    ].map((m) => ({ id: m[1], term: text(m[2]), means: text(m[3]), say: text(m[4] ?? "").replace(/^"|"$/g, "") }));
    const pieces: Piece[] = (await lib.sections(ref))
      .filter((s) => !/^new-words/.test(s.id))
      .map((s) => ({
        kind: "section",
        anchor: s.id,
        head: s.id ? s.title.replace(/^\d+\s+/, "") : "",
        words: s.id ? "" : words.map((w) => w.term).join(", "),
        body: s.text,
      }));
    for (const w of words)
      if (w.term && w.means)
        pieces.push({
          kind: "word",
          anchor: w.id,
          head: w.term,
          words: "",
          body: w.means + (w.say && w.say.toLowerCase() !== w.term.toLowerCase() ? ` “${w.say}”` : ""),
        });
    parentPort!.postMessage({
      ref,
      hash: createHash("sha1").update(JSON.stringify(pieces)).digest("hex").slice(0, 16),
      kind: d.kind,
      title: d.title,
      no: d.no ?? "",
      course: d.courseTitle ?? "",
      part: d.partTitle ?? "",
      topics: d.topics,
      pieces,
    } satisfies Rendered);
  } catch (e: any) {
    parentPort!.postMessage({ ref, error: String(e?.message || e) } satisfies Rendered);
  }
});
