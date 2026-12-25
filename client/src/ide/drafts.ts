// What was typed and has not reached the server yet, kept in this browser. A draft is written while typing and dropped
// when the save is confirmed, so whatever ends the session (a dropped tunnel, a closed lid, a crash) loses nothing.
export type Draft = {
  ws: string;
  path: string;
  text: string;
  /** The text on disk the typing started from. */ base: string;
  /** What was sent since and never confirmed. */ tried?: string[];
  at: number;
  owner: string;
};

// Whoever has a workspace open holds a lock with a name of its own. A draft whose owner is still there is that one's business.
// Two windows may each have typed something else into the same file, so each keeps its own.
const prefix = "ocsr:draft:";
let owner = "";
let over = () => {};
const id = (ws: string, path: string) => [ws, path, owner].join("\n");
/** Windows whose end somebody here is waiting for. */
const awaited = new Set<string>();
let opening: Promise<IDBDatabase> | undefined;
const store = async (mode: IDBTransactionMode) => {
  opening ??= new Promise((done, fail) => {
    const r = indexedDB.open("ocsr", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("drafts");
    r.onsuccess = () => done(r.result);
    r.onerror = () => fail(r.error);
  });
  return (await opening).transaction("drafts", mode).objectStore("drafts");
};
const ask = <T>(r: IDBRequest<T>) =>
  new Promise<T>((done, fail) => {
    r.onsuccess = () => done(r.result);
    r.onerror = () => fail(r.error);
  });

export const drafts = {
  /** A workspace is opened: what was typed before now belongs to someone who is gone, even if that was this window. */
  begin() {
    over();
    const gone = new Promise<void>((done) => (over = done));
    owner = crypto.randomUUID();
    void navigator.locks?.request(prefix + owner, () => gone);
  },
  async put(d: Omit<Draft, "owner">) {
    try {
      await ask((await store("readwrite")).put({ ...d, owner }, id(d.ws, d.path)));
    } catch (e) {
      console.error(e);
    }
  },
  /** Forgets what this window kept of a file, or a draft that was found. */
  async drop(ws: string, path: string, key = id(ws, path)) {
    try {
      localStorage.removeItem(prefix + key);
    } catch {}
    try {
      await ask((await store("readwrite")).delete(key));
    } catch {}
  },
  /** The window is closing: there is no time to wait for a database. */
  now(d: Omit<Draft, "owner">) {
    try {
      localStorage.setItem(prefix + id(d.ws, d.path), JSON.stringify({ ...d, owner }));
    } catch {
      void this.put(d);
    }
  },
  /** Calls `f` when another window has just left a text here. On a busy machine it can arrive after the news that the window
   *  is gone. */
  arrive(ws: () => string, f: () => void) {
    addEventListener("storage", (e) => {
      if (e.newValue && e.key?.startsWith(prefix + ws() + "\n")) f();
    });
  },
  /** Drafts of a workspace that no open window is looking after. The browser may still count a window that was closed a moment
   *  ago, so `more` is called whenever one of the others is really gone. */
  async list(ws: string, more?: () => void): Promise<(Draft & { key: string })[]> {
    const all = new Map<string, Draft & { key: string }>();
    try {
      const s = await store("readonly");
      const [keys, found] = await Promise.all([ask(s.getAllKeys()), ask<Draft[]>(s.getAll())]);
      found.forEach((d, i) => d.ws === ws && all.set(String(keys[i]), { ...d, key: String(keys[i]) }));
    } catch {}
    for (const k of Object.keys(localStorage))
      if (k.startsWith(prefix + ws + "\n"))
        try {
          const key = k.slice(prefix.length);
          all.set(key, { ...JSON.parse(localStorage[k]), key });
        } catch {
          localStorage.removeItem(k);
        }
    const held = new Set((await navigator.locks?.query())?.held?.map((l) => l.name));
    for (const name of held)
      if (more && name?.startsWith(prefix) && name !== prefix + owner && !awaited.has(name)) {
        awaited.add(name);
        void navigator.locks.request(name, () => awaited.delete(name)).then(more, () => {});
      }
    return [...all.values()].filter((d) => d.owner !== owner && !held.has(prefix + d.owner));
  },
};
