import { Globe } from "@lucide/svelte";
import { registerSource } from "../../core/registry";
import { siteName, split, titleOf } from "./address";
// Asked last: whatever nothing else claims is a page.
registerSource({
  kind: "site",
  label: "Website",
  icon: Globe,
  rank: -10,
  load: () => import("./Site.svelte"),
  claim: ({ href }) => {
    const { url, passage } = split(href);
    return { url, title: titleOf(url), by: siteName(url), ...(passage ? { at: { passage } } : {}) };
  },
});
if (parent !== window) void import("./helper.svelte").then((h) => h.helper.here && h.start());
