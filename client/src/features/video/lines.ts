// Captions, made readable. They arrive as scraps of a few words, timed for the bottom of a picture.
import type { Line } from "../../../../shared/helper";

/** Cuts a scrap where a sentence ends inside it. Each piece gets its share of the time, by its letters. */
function pieces(l: Line): Line[] {
  const out: Line[] = [];
  let from = 0;
  const add = (to: number) => {
    const text = l.text.slice(from, to).trim();
    if (text) out.push({ at: l.at + (l.for * from) / l.text.length, for: (l.for * (to - from)) / l.text.length, text });
    from = to;
  };
  for (const m of l.text.matchAll(/[.!?…]["”’)]?\s+(?=["“‘(]?[\p{Lu}\d])/gu)) add(m.index + m[0].length);
  add(l.text.length);
  return out;
}
/** Joins scraps into passages: whole sentences, once there is enough to read. Machine captions have none, and are cut by length. */
export function passages(lines: Line[]): Line[] {
  const clean: Line[] = [];
  for (const l of lines) {
    // Captions made by a machine repeat each line while the next one rolls in.
    const text = l.text.replace(/\s+/g, " ").trim();
    const last = clean.at(-1);
    if (text && !(last && text.length > 8 && last.text.endsWith(text) && l.at - (last.at + last.for) < 0.5))
      clean.push({ ...l, text });
  }
  const ends = /[.!?…]["”’)]?$/;
  const sound = /^[[(♪]/;
  const whole = clean.filter((l) => /[.!?]/.test(l.text)).length > clean.length / 8;
  const [letters, long] = whole ? [420, 45] : [200, 24];
  const out: Line[] = [];
  let now: Line | undefined;
  for (const l of clean.flatMap(pieces)) {
    const full =
      !now ||
      now.text.length > letters ||
      l.at - now.at > long ||
      (now.text.length > 90 && ends.test(now.text)) ||
      sound.test(l.text) ||
      sound.test(now.text) ||
      l.at - (now.at + now.for) > 2.5;
    if (full) out.push((now = { ...l }));
    else {
      now!.text += " " + l.text;
      now!.for = Math.max(now!.for, l.at + l.for - now!.at);
    }
  }
  return out;
}
/** The passage being spoken: the last that has begun. */
export function lineAt(lines: { at: number }[], at: number) {
  let a = 0;
  let b = lines.length;
  while (a < b) {
    const m = (a + b) >> 1;
    if (lines[m].at <= at + 0.05) a = m + 1;
    else b = m;
  }
  return a - 1;
}

/** 75 → "1:15", 3675 → "1:01:15". */
export function clock(s: number) {
  const n = Math.max(0, Math.floor(s));
  const h = Math.floor(n / 3600);
  const m = Math.floor(n / 60) % 60;
  const z = String(n % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${z}` : `${m}:${z}`;
}
