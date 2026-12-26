// Stands between a window and its desk, and takes the place of one voice on their line (shared/voices.ts), as Playwright's
// routeWebSocket does with a whole socket.
import type { Page } from "playwright-core";
import { type Control, Voices } from "../../shared/voices.ts";

type Hear = (data: string) => unknown;
export type Voice = {
  path: string;
  onMessage: (f: Hear) => void;
  send: (data: string) => void;
  /** Lets it speak with the desk after all. What nobody has asked to hear goes through. */
  connectToServer: () => { onMessage: (f: Hear) => void; send: (data: string) => void };
};

export async function routeVoice(page: Page, like: RegExp, meet: (v: Voice) => unknown) {
  await page.routeWebSocket("**/ws/all", (window) => {
    const desk = window.connectToServer();
    const wire = (to: { send: (b: Buffer) => void }) => ({
      send: (b: Uint8Array) => to.send(Buffer.from(b)),
      ...{ bufferedAmount: 0, readyState: 1 },
    });
    const taken = new Map<number, { window?: Hear; desk?: Hear; through: boolean; early: string[] }>();
    const up = new Voices(wire(desk), (id, data, end) => {
      const t = taken.get(id);
      if (t?.desk && !end) t.desk(String(data));
      else down.say(id, data, end);
    });
    const down = new Voices(wire(window), (id, data, end) => {
      const m: Control | null = id ? null : JSON.parse(String(data));
      if (m && "open" in m && like.test(m.path)) {
        const t: NonNullable<ReturnType<(typeof taken)["get"]>> = { through: false, early: [] };
        taken.set(m.open, t);
        return void meet({
          path: m.path,
          onMessage: (f) => (t.window = f),
          send: (s) => down.say(m.open, s),
          connectToServer() {
            up.say(id, data, end);
            t.through = true;
            t.early.splice(0).forEach((s) => up.say(m.open, s));
            return { onMessage: (f) => (t.desk = f), send: (s) => up.say(m.open, s) };
          },
        });
      }
      const t = taken.get(id);
      if (t?.window && !end) t.window(String(data));
      else if (t && !t.through) t.early.push(String(data));
      else up.say(id, data, end);
    });
    window.onMessage((b) => down.take(new Uint8Array(b as Buffer)));
    desk.onMessage((b) => up.take(new Uint8Array(b as Buffer)));
  });
}
