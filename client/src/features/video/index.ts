import { CirclePlay } from "@lucide/svelte";
import { clipOf, clipUrl } from "../../../../shared/web";
import { registerSlot, registerSource } from "../../core/registry";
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
registerSlot({ place: "bar", id: "video", order: 10, when: () => !!away(), load: () => import("./Away.svelte") });
