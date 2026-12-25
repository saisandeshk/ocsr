import { FolderDown } from "@lucide/svelte";
import { fileAt, offerOf, unpacked } from "../../../../shared/take";
import { command, run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { address } from "../../core/link";
import { registerFinder, registerLookup, registerSource, type Found } from "../../core/registry";
import { take, unpack } from "./take.svelte";

// An address that is a file to have, not a page to see: wherever it is opened from, it lands among the files.
registerSource({
  kind: "files",
  label: "Into the workspace",
  icon: FolderDown,
  rank: 5,
  load: () => Promise.reject(new Error("Files are not shown on the reading side.")),
  claim: ({ href }) => {
    const f = fileAt(href);
    return f && { url: href, title: unpacked(f.name) };
  },
  take: (s) => void take(s.url!),
});
const rows = (q: string): Found[] => {
  const url = address(q)?.href;
  const o = url && offerOf(url);
  return o
    ? [
        {
          title: `Put ${o.name || "this file"} into the workspace`,
          note: o.what[0].toUpperCase() + o.what.slice(1),
          icon: FolderDown,
          run: () => void take(url),
        },
      ]
    : [];
};
// Beside "open this page", for the address of a repository.
registerFinder({
  id: "take",
  heading: "Get the code",
  order: 1,
  find: (q) => (desk.ws && address(q) && !fileAt(address(q)!.href) ? rows(q) : []),
});
registerLookup({
  id: "take",
  placeholder: "The address of a repository, a folder in one, an archive or a file",
  none: "Paste the address of a repository on GitHub or GitLab, or of a file that a site offers for download.",
  find: rows,
});
on("unpack", ({ path }) => void unpack(path));
command({
  id: "take.open",
  title: "Get code or files from the web",
  also: "clone github repository download zip dataset unpack",
  group: "File",
  icon: FolderDown,
  when: () => !!desk.ws,
  run: () => run("palette.open", "", "take"),
});
