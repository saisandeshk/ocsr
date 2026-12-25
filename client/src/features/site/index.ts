import { Globe } from "@lucide/svelte";
import { plain, portOf } from "../../../../shared/ports";
import { api } from "../../core/api";
import { command, run } from "../../core/commands.svelte";
import { desk, openLink } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { registerLookup, registerSource } from "../../core/registry";
import { toast } from "../../core/toast.svelte";
import { siteName, split, titleOf } from "./address";
// Asked last: whatever nothing else claims is a page.
registerSource({
  kind: "site",
  label: "Website",
  icon: Globe,
  rank: -10,
  load: () => import("./Site.svelte"),
  claim: ({ href }) => {
    const { url: said, passage } = split(href);
    const url = plain(said); // 0.0.0.0:8000 is what a server prints, and localhost:8000 where it is
    return { url, title: titleOf(url), by: siteName(url), ...(passage ? { at: { passage } } : {}) };
  },
});
if (parent !== window) void import("./helper.svelte").then((h) => h.helper.here && h.start());

/* ── Programs of the reader's that serve pages ───────────────────────────── */

type Serving = { workspace: string; port: number; by: string };
const beside = (port: number) => openLink(`http://localhost:${port}/`);
/** Ports where one expects a page. A name server or a game on another port is nobody's website. */
const pages = /^(80|3\d{3}|4200|4321|5000|5001|5173|5174|6006|7860|8\d{3}|9000|9090)$/;
on("port", (e: Serving) => {
  if (!pages.test(String(e.port)) || e.workspace !== desk.ws?.id) return;
  if (desk.sources.some((s) => s.url && portOf(s.url)?.port === e.port)) return;
  toast(`${e.by} answers at localhost:${e.port}`, {
    ms: 12_000,
    action: { label: "Open it beside the code", run: () => void beside(e.port) },
  });
});
registerLookup({
  id: "ports",
  placeholder: "A port of your machine, such as 8080",
  none: "None of your programs is waiting for visitors. Type a port, and its page opens as soon as one does.",
  find: async (q) => {
    const all = (await api.get<Serving[]>("/ports")).filter((p) => !q || String(p.port).startsWith(q));
    const typed = Number(/^:?(\d{2,5})$/.exec(q)?.[1]);
    if (typed && !all.some((p) => p.port === typed)) all.push({ port: typed, by: "", workspace: "" });
    return all.map((p) => ({
      title: `localhost:${p.port}`,
      note: p.by || "Nothing of yours yet",
      icon: Globe,
      run: () => void beside(p.port),
    }));
  },
});
command({
  id: "site.port",
  title: "Open a page that your program serves",
  also: "localhost port server forward",
  group: "Page",
  icon: Globe,
  when: () => !!desk.ws,
  run: () => run("palette.open", "", "ports"),
});
