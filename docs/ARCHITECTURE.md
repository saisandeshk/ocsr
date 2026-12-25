# How ocsr fits together

ocsr is one person's learning desk. The left side shows whatever they are learning from (a lesson, a video, any website, a PDF, an exercise). The right side is a real IDE on real files with real compilers. A small server runs on their own Linux machine; they open it in Brave from a Windows or Linux laptop through an SSH tunnel.

## Pieces

| Folder | What it is |
| --- | --- |
| `server/` | Node 24, TypeScript run directly (type stripping: **erasable syntax only**, no enums, no parameter properties, import paths end in `.ts`). `http.ts` routes and guards, `store.ts` SQLite, `app.ts` what a module gets, `modules/` one file or folder per feature, `modules.ts` the list. |
| `client/` | Svelte 5 (runes) and Vite. `core/` state and plug-in points, `ui/` shared components, `shell/` the frame, `ide/` the editor, `features/<name>/` everything else. |
| `shared/` | Types and pure functions used by both. `types.ts` is the contract between modules. |
| `helper/` | The browser extension that lets any site open inside the desk. |
| `native/` | C sources compiled on the user's machine at setup. |
| `content/` | The hand-made links between roadmap topics and course parts, and where course material comes from. |
| `laptop/` | What runs on the laptop: the tunnel and the window. |
| `test/` | `node --test` suites. `test/lib/desk.ts` starts a real server on a scratch home and drives a real browser. |

Personal data lives in `~/ocsr` (`OCSR_HOME`): `workspaces/<id>/` are plain folders, `desk.db` is progress and preferences, `library/` is PDFs. Everything in `~/.cache/ocsr` (`OCSR_CACHE`) can be deleted and is rebuilt. Moving to another machine means copying `~/ocsr` and running `./ocsr` there. Keep it that way: no absolute paths in saved data, no second place for personal state.

## The server

```ts
export default function (app: App) {
  app.route("GET", "/api/things/:id", (c) => ({ id: c.params.id }));     // return a value: JSON. Throw new Fail(404, "A sentence.") to refuse.
  app.socket("/ws/things/:id", (ws, c) => {});                            // a WebSocket
  app.emit("things", { id });                                             // to every open window; the client uses on("things", …)
  app.offer("things", api); app.use("workspaces");                        // functions for other modules
  app.onClose(() => {});                                                   // end child processes
}
```

`http.ts` already checks the host, the key and the origin for every route and socket. Paths from the client go through `inside(folder, path)`. `app.use<Workspaces>("workspaces").dir(id)` gives a workspace's folder. Child processes are killed as a group (`detached: true`, then `process.kill(-pid)`), and nothing outlives the server.

## The client

Features plug in through `core/registry.ts` from their `features/<name>/index.ts`, imported in `features/index.ts`:

- `registerSource({ kind, label, icon, load, claim, rank })`: something that opens on the reading side. `claim(url)` turns a pasted address into it.
- `registerPanel({ id, title, icon, order, load, when, badge, tools })`: a tab under the editor. Orders: output 10, terminal 20, tests 30, problems 40, time machine 50, debug 60.
- `registerScreen({ view, title, load })`: a whole screen, by the first word of the address.
- `registerSlot({ place, id, order, load, when })`: room left by the frame: `bar`, `status`, `run`, `settings`, `rail`, `home`, and `reading`, a drawer under or beside what you read that is open while `when` holds.
- `registerFinder({ id, heading, order, find })`: results in the palette.
- `registerLookup({ id, placeholder, find, leave })`: the palette's box used for one thing, as files, symbols and lines do. Open it with `run("palette.open", text, id)`. A row's `peek` shows it in place, and `leave` puts back what peeking moved.
- `command({ id, title, group, keys, when, run })`: anything the user can do. The palette, the keys and the buttons all go through `run("id")`. `here: true` wins over the app's own command on the same keys while `when` holds, as Mod+B does in the notes. `where: "code"` works only while the code has the focus, and wins there.

Everything is loaded lazily (`load: () => import("./X.svelte")`), so `index.ts` files stay tiny and import nothing heavy.

State to use, never to duplicate:

- `desk` (`core/desk.svelte.ts`): the open workspace. `desk.add(source)`, `desk.show(id)`, `desk.mark(id, { page: 12 })` to remember a place, `desk.set({…})`, `desk.size/resize` for pane sizes, `openLink(text)`.
- `ide` (`ide/ide.svelte.ts`): the editor. `open(path, {line})`, `openVirtual(id, {title, text})`, `write({path: text})`, `text(path)`, `save/saveAll`, `mark(owner, path, marks)` to draw on lines, `setProblems(owner, problems)`, `onGutter`, `onChange`, `show(panelId)`, `ide.monaco`, `ide.editor`. More of it:
  - Tabs live in one or two `groups`; `ide.editor`, `ide.active` and `ide.tab` mean the one with the focus. `open(path, { beside, preview, focus: false })` chooses where and how, and `openView(id, { title, load, props })` fills a tab with a component of yours.
  - `write` can be undone as one step and leaves the versions before it in the history. `hold(path)` keeps a text loaded without a tab until you call its `done`. `reveal(line)` moves the cursor; inside `glance(() => …)` that is not a place to come back to.
  - `beforeSave(f)` and `beforeMove(f)` let a feature act first (formatting, imports). `onMenu(f)` adds to the menu of the code.
  - Who completes a language also calls `offerSnippets` (`ide/snippets.ts`): Monaco stops asking at the first group of providers that answers.
- What is typed lives in `ide/docs.svelte.ts`: saved a moment later, kept in the browser while the server is away, and merged line by line (`shared/merge.ts`) with what changed on disk meanwhile. Only where both changed the same lines is the owner asked. Write files through `ide.write` or the server's `files`, never past them, or the history does not know.
- An error of the server may carry a command (`new Fail(status, message, type)`): what only a terminal can do, such as a sign-in. The message then offers to open one with it typed in.
- `prefs` / `setPref`, `route` / `go(path)`, `on(event)`, `api.get/post/put/patch/del`, `socket(path)`, `toast(text, {action})`, `fail(error)`.

Need something these do not offer? Add it to them, small and general, and say so in your report. Do not reach around them.

## Workspaces, sources, places

A `Source` has a `kind`, a `ref` (inside ocsr) or `url` (outside), and `at`, the place where the reader left it. Every kind restores `at` exactly: the second in a video, the page and zoom of a PDF, the scroll of a lesson. An open source watches `source.at`: a note or a citation that leads to a place writes it there (`seconds`, `page`, `find` for a passage).

What is in front of the reader says so with `sight({ id, kind, order, title, get, offers })` from `core/sights.svelte.ts`, for as long as it is there: a question asked with **Ask** can take it along, and `get` is only called then. `emit("ask", { part, question })` opens it with a passage, or asks at once.

What the reader wants to keep goes to the notes: `emit("capture", { kind, title, text, url or ref, page, at, image, lang, note })`, the type is `Capture` in `shared/notes.ts`. `ref` forms: lesson `computer-systems/linked-structures`, exercise `oser/lru-cache/linked-list`, problem `trentorch/<name>`, topic `data-structures`, PDF a content hash.

## The helper and the page

The laptop opens `chrome-extension://<id>/desk.html`. That page holds two kinds of frames as direct children: the app (`http://127.0.0.1:<port>/`, filling the window) and one frame per open website, laid exactly over the rectangle the app gives it. Websites are direct children of the extension page because only there do the reader's own sign-ins reach them. The app and the helper talk with `postMessage`, always checking origin and source. Without the helper the app still works in any browser: sites that allow framing open in a plain frame, others offer a side window.

What the helper changes in the browser (`helper/rules.js`) is set by that page each time it opens, because the page is always read from the folder. Its background script is not: a browser that loads the helper from a folder keeps the first one it saw for good. So `background.js` holds only what need never change.

YouTube's player must be framed by our own page (it refuses an extension page), so the `video` source embeds it directly.

**The reader's own web servers.** `localhost:8080` is the machine, but in a browser on the laptop it would be the laptop. So the desk passes such a program on under `p8080.localhost:<port of the desk>` (`s8443.` for https): browsers send every `*.localhost` name to themselves, and so into the tunnel, and each program gets an origin of its own. `shared/ports.ts` translates; it happens only where an address leaves the app for a frame (`enter`) and where it comes back (`plain`), so everything else, notes included, knows only `localhost:8080`. The way in is `/api/ports/go`, behind the desk's key; after that a cookie holds the door open, or the helper's rule 6 where the browser leaves cookies out. `server/modules/ports.ts` rewrites what would betray the detour (Host, Origin, redirects, cookie domains, CORS answers), and announces a program that begins to listen.

## The time machine

A program runs once, under a recorder, and the window moves through what was written down. The rule that decides everything: it never shows a wrong value. What nobody has stored is `?`, what cannot be known says so, and text ends in `…` where it goes on unknown.

- **C, C++, Rust, Zig.** `shared/trace/dwarf.ts` turns the debug information into a plan (where to stop, where variables live). `native/recorder.c` follows the program with ptrace: at every line it compares the stack, the globals and the heap with how they were, and writes the differences. A zero stored over a zero changes nothing, so it also stops at the stores in the program's own code, and `native/shim.c`, loaded into the program, reports what the library stores, allocates and maps. A program without libraries is stopped at its system calls instead. `shared/trace/native.ts` turns the bytes back into values, in the browser. Always built without optimisation (`flagsFor`): optimised code has no place for many a variable.
- **One test of an exercise.** Its main, the frames above the reader's functions and even malloc belong to the tests. What the tests store in their own variables is followed too, or an array they pass on would be `?`, and `native/include/heap.h` tells the shim which blocks it hands out.
- **Python.** `record.py` runs inside the program's interpreter and writes JSON, which `shared/trace/objects.ts` reads. It never runs the program's own code to look at a value (`__repr__`, `__len__`, properties) and keeps nothing of it alive.
- **The program must not notice.** Both start through `server/modules/trace/start.ts` under the guard that Run uses, so nothing outlives a recording. stdout waits for the end of its line as at a terminal; what waits is known (`held`) and shown as waiting.

`node test/trace/against-gdb.ts FILE…` runs the same binary under gdb and compares every variable of every frame at every stop (`--exercises`: all references under `content/tests`, some 20 minutes); `against-settrace.ts` does the same for Python with a second tracer. After a change to a recorder, run them on `test/trace/programs`; a short form is part of `npm test`.

## Working on it

```sh
npm run build && npm run check && npm test      # all three must be clean: zero type errors, zero warnings
node server/main.ts --dev                        # with OCSR_HOME, OCSR_CACHE and OCSR_PORT set to scratch values
```

Never run against the real `~/ocsr`, never use port 4747 in tests, never write into the user's other repositories (read them freely under `~/Resources`).
