// The courses of the material, each from its first lesson to its last. In the desk a course is a route: its parts are the stages, and its
// lessons the steps. What is read in it counts at the stations of the map, and the other way round, for it is the same lesson.
import type { Atlas, Route } from "./types.ts";

/** A title without the words that say nothing about this one, since many here have them. */
export const brief = (title: string) => title.replace(/,?\s+from first principles$/i, "");

export function coursesOf(a: Atlas): Route[] {
  // Where a lesson is at home: at the first station that has it, going along the lines.
  const home = new Map<string, string>();
  for (const p of a.paths)
    for (const t of p.topics)
      for (const x of a.topics[t]?.parts ?? []) for (const l of x.lessons) if (!home.has(l.ref)) home.set(l.ref, t);
  return (a.courses ?? []).map((c) => {
    // It has the color of the line on which most of it lies.
    const lines = new Map<string, number>();
    for (const l of c.parts.flatMap((p) => p.lessons)) {
      const line = a.topics[home.get(l.ref) ?? ""]?.paths[0];
      if (line) lines.set(line, (lines.get(line) ?? 0) + 1);
    }
    const [path] = [...lines].sort((x, y) => y[1] - x[1])[0] ?? [""];
    return {
      id: c.id,
      title: brief(c.title),
      text: c.text,
      gives: "",
      path,
      stages: c.parts.map((p) => ({
        no: String(p.no),
        title: p.title,
        text: p.text,
        gives: "",
        steps: p.lessons.map((l) => ({
          kind: "lesson" as const,
          ref: l.ref,
          key: l.ref,
          title: l.title,
          no: l.no,
          topic: home.get(l.ref) ?? "",
          do: "",
        })),
      })),
      then: [],
      course: { more: c.more },
    };
  });
}
