// How the front page speaks about a workspace: when it was open, what is in it, and where in it you were.
import type { Source, WorkspaceCard } from "../../../../shared/types";

const near = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
const day = 864e5;
export function ago(at: number, now = Date.now()): string {
  const s = Math.max(0, now - at) / 1000;
  const midnight = new Date(now).setHours(0, 0, 0, 0);
  const days = Math.ceil((midnight - at) / day);
  if (s < 60) return "Now";
  if (s < 3600) return near.format(-Math.floor(s / 60), "minute");
  if (days <= 0 || s < 6 * 3600) return near.format(-Math.floor(s / 3600), "hour");
  if (days === 1) return "Yesterday";
  if (days < 7) return new Date(at).toLocaleDateString("en-GB", { weekday: "long" });
  return new Date(at).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    ...(now - at > 300 * day ? { year: "numeric" } : {}),
  });
}

/** "Page 12", "14:05": the place kept in a source, where it has one a reader would recognise. A PDF keeps `spot`: the page at the top edge, how far down it, and the number printed on the page being read. */
export function place(s: Source): string {
  const at = s.at ?? {};
  const page = at.spot?.[2] ?? at.spot?.[0] ?? at.page;
  if (page) return `Page ${page}`;
  if (at.stop >= 0) return `Stop ${at.stop + 1}`;
  const t = Math.floor(at.seconds ?? 0);
  if (!(t > 0)) return "";
  const two = (n: number) => String(n).padStart(2, "0");
  const h = Math.floor(t / 3600);
  const m = Math.floor(t / 60) % 60;
  return h ? `${h}:${two(m)}:${two(t % 60)}` : `${m}:${two(t % 60)}`;
}

/** The thing that was in front, unless it is the topic itself, whose name is already the workspace's. */
export const front = (w: WorkspaceCard) => {
  const s = w.sources.find((x) => x.id === w.active) ?? w.sources[0];
  return s && s.kind !== "topic" && s.kind !== "route" ? s : undefined;
};
/** A source by its title, or by its site where the workspace is already called that. */
export const named = (w: WorkspaceCard, s: Source) =>
  s.title !== w.name
    ? s.title
    : s.url && URL.canParse(s.url)
      ? new URL(s.url).hostname.replace(/^www\./, "")
      : s.by || s.title;
/** What is in it, the thing in front first. */
export const inside = (w: WorkspaceCard) => {
  const f = front(w);
  return [
    ...(f ? [named(w, f)] : []),
    ...w.sources.filter((s) => s !== f && s.kind !== "topic" && s.kind !== "route").map((s) => named(w, s)),
    ...w.files,
  ];
};

/** Workspaces that have every word somewhere: in the name, a source, a file. The ones named like it come first. */
export function match(list: WorkspaceCard[], q: string) {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const start = q.trim().toLowerCase();
  if (!words.length) return { named: [], other: [] };
  const hits = list.filter((w) => {
    const all = [w.name, ...w.sources.flatMap((s) => [s.title, s.by ?? "", s.url ?? ""]), ...w.files]
      .join("\n")
      .toLowerCase();
    return words.every((x) => all.includes(x));
  });
  const named = hits.filter((w) => w.name.toLowerCase().startsWith(start));
  return { named, other: hits.filter((w) => !named.includes(w)) };
}
