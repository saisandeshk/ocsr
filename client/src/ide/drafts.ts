// What was typed and has not reached the server yet, kept in this browser. A draft is written while typing and dropped
// when the save is confirmed, so whatever ends the session (a dropped tunnel, a closed lid, a crash) loses nothing.
export type Draft = {
  ws: string;
  path: string;
  text: string;
  /** The text on disk the typing started from. */ base: string;
  at: number;
  owner: string;
};

// Each window holds a lock with its name. A draft whose window is still open is that window's business.
const owner = crypto.randomUUID();
const prefix = "ocsr:draft:";
void navigator.locks?.request(prefix + owner, () => new Promise(() => {}));
const id = (ws: string, path: string) => ws + "\n" + path;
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
const forget = (key: string) => {
  try {
    localStorage.removeItem(prefix + key);
  } catch {}
};

export const drafts = {
  async put(d: Omit<Draft, "owner">) {
    try {
      await ask((await store("readwrite")).put({ ...d, owner }, id(d.ws, d.path)));
    } catch (e) {
      console.error(e);
    }
  },
  async drop(ws: string, path: string) {
    forget(id(ws, path));
    try {
      await ask((await store("readwrite")).delete(id(ws, path)));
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
  /** Drafts of a workspace that no open window is looking after. */
  async list(ws: string): Promise<Draft[]> {
    const all = new Map<string, Draft>();
    try {
      for (const d of await ask<Draft[]>((await store("readonly")).getAll())) if (d.ws === ws) all.set(d.path, d);
    } catch {}
    for (const k of Object.keys(localStorage))
      if (k.startsWith(prefix + ws + "\n"))
        try {
          const d: Draft = JSON.parse(localStorage[k]);
          all.set(d.path, d);
        } catch {
          localStorage.removeItem(k);
        }
    const held = new Set((await navigator.locks?.query())?.held?.map((l) => l.name));
    return [...all.values()].filter((d) => d.owner === owner || !held.has(prefix + d.owner));
  },
};
