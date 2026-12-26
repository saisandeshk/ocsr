// Times the way one says them. `now` is passed where a list should keep one idea of "now".
const midnight = (t: number) => new Date(t).setHours(0, 0, 0, 0);
const two = (n: number) => String(n).padStart(2, "0");
export const clock = (t: number) => {
  const d = new Date(t);
  return `${two(d.getHours())}:${two(d.getMinutes())}`;
};
/** "Today", "Yesterday", "Monday", "3 March", "3 March 2025". */
export function day(t: number, now = Date.now()) {
  const n = Math.round((midnight(now) - midnight(t)) / 864e5);
  const d = new Date(t);
  if (n <= 0) return "Today";
  if (n === 1) return "Yesterday";
  return d.toLocaleDateString(
    "en-GB",
    n < 7
      ? { weekday: "long" }
      : {
          day: "numeric",
          month: "long",
          ...(d.getFullYear() === new Date(now).getFullYear() ? {} : { year: "numeric" }),
        },
  );
}
/** "today", "tomorrow", "on Monday", "on 3 March": a day that is still to come. */
export function due(t: number, now = Date.now()) {
  const n = Math.round((midnight(t) - midnight(now)) / 864e5);
  if (n <= 1) return n < 1 ? "today" : "tomorrow";
  return (
    "on " + new Date(t).toLocaleDateString("en-GB", n < 7 ? { weekday: "long" } : { day: "numeric", month: "long" })
  );
}
/** "at 14:05", "yesterday", "on Monday", "on 3 March": for what stands there for hours, and stays true. */
export function when(t: number, now = Date.now()) {
  const d = day(t, now);
  return d === "Today" ? `at ${clock(t)}` : d === "Yesterday" ? "yesterday" : `on ${d}`;
}
/** "just now", "12 min ago", "14:05", "yesterday", "3 March". */
export function ago(t: number, now = Date.now()) {
  const s = (now - t) / 1000;
  const d = day(t, now);
  return s < 50
    ? "just now"
    : s < 3000
      ? `${Math.max(1, Math.round(s / 60))} min ago`
      : d === "Today"
        ? clock(t)
        : d === "Yesterday"
          ? "yesterday"
          : d;
}
