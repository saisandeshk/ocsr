/** For what grows while it is looked at: whoever hears that there is more calls this, as often as they like. It is asked for once at a
 *  time, and once more when something has changed meanwhile. Two answers on their way could overtake each other, and over a slow line
 *  the older one would stay. */
export function newest(ask: () => Promise<unknown>) {
  let busy: Promise<void> | null = null;
  let more = false;
  return () => {
    more = true;
    return (busy ??= (async () => {
      while (more) {
        more = false;
        await ask();
      }
    })().finally(() => (busy = null)));
  };
}
