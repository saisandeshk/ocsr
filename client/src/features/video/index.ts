import { CirclePlay } from "@lucide/svelte";
import { clipOf, clipUrl, type SaidAt } from "../../../../shared/web";
import { api } from "../../core/api";
import { openLink } from "../../core/desk.svelte";
import { registerFinder, registerSlot, registerSource } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { clock } from "./lines";
import { away } from "./reels.svelte";
import { names } from "./words";
registerSource({
  kind: "video",
  label: "Video",
  icon: CirclePlay,
  rank: 5,
  load: () => import("./Video.svelte"),
  claim: (url) => {
    const c = clipOf(url);
    if (!c) return;
    const file = c.on === "file" && decodeURIComponent(new URL(c.id).pathname.split("/").pop()!);
    return {
      url: clipUrl(c),
      title: file || names[c.id ? c.on : "list"],
      ...(c.start ? { at: { seconds: c.start } } : {}),
    };
  },
});
/** Marks the words that were looked for, as a found passage has them. */
const marked = (text: string, q: string) =>
  q
    .split(/\s+/)
    .filter((w) => w.length > 1)
    .reduce(
      (t, w) =>
        t.replace(
          new RegExp(`(?<![\\p{L}\\p{N}\\x02])(${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}[\\p{L}\\p{N}]*)`, "giu"),
          "\x02$1\x03",
        ),
      text,
    );
registerFinder({
  id: "said",
  heading: "Said in a video",
  order: 64,
  find: async (q, signal) =>
    q.length < 4
      ? []
      : (await api.get<SaidAt[]>("/said?q=" + encodeURIComponent(q), { signal })).slice(0, 4).map((s) => ({
          title: s.title,
          text: `${clock(s.at)}  ${marked(s.text, q)}`,
          icon: CirclePlay,
          run: () => void openLink(clipUrl({ on: "youtube", id: s.id, start: Math.floor(s.at) })).catch(fail),
        })),
});
registerSlot({ place: "bar", id: "video", order: 10, when: () => !!away(), load: () => import("./Away.svelte") });
