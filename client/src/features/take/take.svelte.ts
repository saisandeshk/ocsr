// Puts what the web has for a workspace into it: an archive, taken apart; a dataset; the code of a repository.
import type { Offer, Taken, Taking } from "../../../../shared/take";
import { offerOf } from "../../../../shared/take";
import { api, ApiError } from "../../core/api";
import { run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { signed } from "../../core/signed";
import { change, dismiss, fail, toast } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";
import { terminals } from "../terminal/terminals.svelte";

const amount = (n: number) =>
  n < 1e6
    ? `${Math.max(1, Math.round(n / 1e3))} KB`
    : n < 1e9
      ? `${(n / 1e6).toFixed(n < 1e7 ? 1 : 0)} MB`
      : `${(n / 1e9).toFixed(1)} GB`;
/** What is on its way, by the name it has on the server. */
const ways = new Map<string, (e: Taking) => void>();
on("take", (e: Taking) => ways.get(e.job)?.(e));

/** Follows something from its start to its end: a message says how far it is, unless it is over in a moment. */
async function follow(name: string, start: (job: string) => Promise<Taken>): Promise<Taken | null> {
  const job = crypto.randomUUID().slice(0, 8);
  let id = 0;
  let text = `Getting ${name}`;
  let share: number | undefined;
  const late = setTimeout(() => {
    id = toast(text, {
      stay: true,
      share,
      action: { label: "Stop", run: () => void api.del(`/take/${job}`).catch(fail) },
    });
  }, 350);
  ways.set(job, ({ got, total, opening }) => {
    share = opening ? undefined : total ? Math.min(1, got / total) : undefined;
    text = opening
      ? `Unpacking ${name}`
      : `Getting ${name}, ${total ? `${amount(got)} of ${amount(total)}` : amount(got)}`;
    if (id) change(id, { text, share });
  });
  try {
    return await start(job);
  } catch (e) {
    if (e instanceof ApiError && e.status === 499) return null; // they stopped it
    throw e;
  } finally {
    clearTimeout(late);
    ways.delete(job);
    if (id) dismiss(id);
  }
}

export type How = {
  /** What the browser says it is. */ type?: string;
  /** What the page calls it. */ name?: string;
  sure?: boolean;
  /** Whoever asked for it knows what to do with it, and needs no offers. */ known?: boolean;
};
/** Says where it lies when it has come. */
export async function take(url: string, how: How = {}): Promise<string | undefined> {
  const ws = desk.ws;
  if (!ws) return;
  const offer: Offer | undefined = offerOf(url, how.type);
  const host = new URL(url).hostname.replace(/^www\./, "");
  const name = how.name || offer?.name || `a file from ${host}`;
  try {
    let r = await follow(name, (job) => api.post<Taken>(`/workspaces/${ws.id}/take`, { url, job, ...how }));
    if (r && "ask" in r && r.ask === "sign-in" && signed.fetch) {
      const got = await signed.fetch(offer?.raw ?? offer?.url ?? url);
      if (got) {
        const called = got.name || how.name || offer?.name || "file";
        r = await follow(name, (job) =>
          api.post<Taken>(`/workspaces/${ws.id}/taken/${encodeURIComponent(called)}?job=${job}`, got.data),
        );
      }
    }
    if (!r) return;
    if (!("ask" in r)) {
      await show(r, ws.id, ws.name, offer?.kind === "repo" && !how.known);
      return r.path;
    }
    if (r.ask === "size")
      toast(`${name} is ${amount(r.size!)}`, {
        ms: 20_000,
        action: { label: "Get it", run: () => void take(url, { ...how, sure: true }) },
      });
    else
      toast(
        `${host} did not give this file to the desk. Download it in your browser, and drop it on your files here.`,
        {
          kind: "bad",
          ms: 12_000,
        },
      );
  } catch (e) {
    fail(e);
  }
}
/** Opens an archive that lies among the files. */
export async function unpack(path: string) {
  const ws = desk.ws!;
  try {
    const r = await follow(path.split("/").at(-1)!, (job) =>
      api.post<Taken>(`/workspaces/${ws.id}/unpack`, { path, job }),
    );
    if (r) await show(r, ws.id, ws.name);
  } catch (e) {
    fail(e);
  }
}

async function show(r: Taken, id: string, workspace: string, program = false) {
  if ("ask" in r) return;
  const name = r.path.split("/").at(-1)!;
  if (desk.ws?.id !== id) return void toast(`${name} is in ${workspace}`);
  if (desk.ws.view === "read") desk.setView("both");
  await ide.refresh();
  emit("taken", { path: r.path });
  if (r.open && !(r.same && r.dir)) await ide.open(r.open, { preview: true, focus: false });
  const but = [
    r.shallow && "without its long history",
    r.left && (r.left === 1 ? "without one entry that led elsewhere" : `without ${r.left} entries that led elsewhere`),
  ].filter(Boolean);
  const text = r.same
    ? `${name} is in your workspace already`
    : r.beside
      ? `You have a ${r.beside} of your own, so this is ${name}`
      : `${name} is in your workspace${but.length ? ", " + but.join(", ") : ""}`;
  toast(
    text,
    r.parts && !r.same
      ? {
          ms: 15_000,
          action: {
            label: "Get its submodules",
            // They can be many and large, so the owner sees the command and starts it.
            run: () => void terminals.put("git submodule update --init --recursive", r.path).catch(fail),
          },
        }
      : program
        ? { ms: 15_000, action: { label: "Show me around", run: () => run("walk.open", r.path) } }
        : {},
  );
}
