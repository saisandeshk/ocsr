# How ocsr fits together

ocsr is one person's learning desk. The left side shows whatever they are learning from (a lesson, a video, any website, a PDF, an exercise). The right side is a real IDE on real files with real compilers. A small server runs on their own Linux machine; they open it from a Windows or Linux laptop in an app of its own, through an SSH tunnel.

## Pieces

| Folder | What it is |
| --- | --- |
| `server/` | Node 24, TypeScript run directly (type stripping: **erasable syntax only**, no enums, no parameter properties, import paths end in `.ts`). `http.ts` routes and guards, `store.ts` SQLite, `app.ts` what a module gets, `modules/` one file or folder per feature, `modules.ts` the list. |
| `client/` | Svelte 5 (runes) and Vite. `core/` state and plug-in points, `ui/` shared components, `shell/` the frame, `ide/` the editor, `features/<name>/` everything else. |
| `shared/` | Types and pure functions used by both. `types.ts` is the contract between modules. |
| `app/` | The desk as an application on the laptop: one window, and the way to the machine. |
| `helper/` | The page of that window, with the scripts for the sites in it. A browser extension brings the same page to Brave, Edge or Chromium. |
| `native/` | C sources compiled on the user's machine at setup. |
| `content/` | Where course material comes from, the hand-made links between it and the stations of the map (`links.yaml`), the routes (`routes/`), the desk's own exercises (`exercises/`), and the tests for exercises that came without (`tests/`). |
| `app/` | The app on the laptop, made with Electron: one window with the desk in it, a view of its own for every website, the way to the machine, and its own updates. Plain JavaScript with types in comments, no build step. |
| `laptop/` | What people paste. `ocsr.ps1` and `ocsr.sh` install the app. `browser.ps1` and `browser.sh` are for a laptop that refuses it: the tunnel, and the desk in a window of a browser. |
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

A workspace holds whatever a program can make. `plain.ts` puts a check before Node's own reading and writing, so that a named pipe or a link to a device says what it is instead of stopping the one thread that serves everybody. What a program has left in a folder of the desk's own is removed with `wipe`, and user folders are copied with `cp` from `node:fs/promises`: `cpSync` ends the whole process at a folder that nobody may read.

A repository from the web is read before it is trusted. Until the reader has run something in a workspace (a program, a test, a cell, a terminal), nothing that came along is started by itself: `ran.ts` keeps the mark, `ranHere` sets it wherever something is run, and whatever would start a workspace's own programs without being asked has to look at it first. So a `.venv` does not count until then, and rust-analyzer and zls do not build the project that they read. `test/attack.test.ts` lays a trap in each of these places.

The reader's programs start under `modules/run/guard.c`: `launch` where the desk starts them itself (Run, Check, recordings, notebooks), `held` before a debugger or a test runner that starts them. It limits processes and memory, and the kernel refuses them `kill(-1, …)`, which would end everything the reader has on this machine, and signals to the desk. **Never try that call out**: `test/guard.test.ts` builds the guard with a process in its place that does not exist.

**Programs and libraries without an administrator** (`server/libs.ts`, `ocsr get`). When a program misses a header, a library, 32-bit C or a tool, `run/lacks.ts` reads that from what the compiler said, and the output offers it. So does a terminal whose shell does not know a command, and a line such as `sudo apt install …` that is taken from a page goes here instead of to a prompt, unless the owner is an administrator. Which package has it comes from a short list or from the distribution's index of all files. apt says what belongs to it, fetches and checks it, which it does for anybody; the packages are unpacked into `<cache>/tools/libs` and mended to work beside a system that has the other half. Compilers, linkers, programs, terminals and clangd find them through the environment that the server sets for itself.

**The editor's languages** (`server/modules/lsp`, `client/src/features/languages`). `session.ts` holds one language server for a workspace and language, however many windows there are and whether one is there or not: the server always has the text of the window that spoke last. `servers.ts` is the list, with what is particular to each. A problem is said once, in words, with its fix (`slips.ts`, `wording.ts`, `absent.ts` for packages that are not here). `Spec.around` takes a question on its way: that is where the desk adds what a server does not know. A list goes out without what each name in it says about itself, which is asked for one name at a time, so that a thousand names come through the tunnel with every letter.

**Which Python** (`server/python.ts`, `environments.ts`). There is one rule for Run, the debugger, recordings, notebooks and the editor: `pick` takes the one that the reader has chosen for the workspace, or the `.venv` beside the program, or the first that has everything the program imports, of the desk's own, the courses' and those made with conda, virtualenv or pyenv. What none of them has goes with one click into an environment of the desk's own, never into somebody else's. The editor asks again as soon as a text imports something new, and says nothing about missing modules until that is settled.

**Python's modules in the editor** (`server/modules/lsp/python`). basedpyright knows the types. The rest is what an IDE knows beside them: `names.py` reads, without running anything, what every installed package offers, so that a name comes with its import (`names.ts` says from where, the likeliest first, and where the line goes); `about.py` finds the documentation where it is written, or asks the library itself; `docstring.ts` makes one page out of the two or three ways in which people write those, with formulas that the client sets; `popular.ts` puts what people use most at the top of a list. For packages that nobody has put in order there, `names.py` counts what their own documentation does with them: `G.` begins with `edges add_edge nodes`, in any package. `about.py` runs twice: one only reads and answers at once, the other loads the packages, ahead of the reader, for what has its documentation, its parameters or its very names only when it runs (`pyarrow.compute`). Before a name of a module is called a mistake, the running module is asked. What a module offers is asked once, ahead of the reader, in a text that no file has, and kept: the first `torch.` has its names in some ten milliseconds. `types.ts` brings types for packages that have none. `imports.ts` puts all imports of a file in order with one key. And `lent.ts` says better what a library leaves open: torch declares that calling a layer gives `Any`, so no editor knows what a network returns. The server gets a few files of the library with some of their lines changed, in its memory alone and with every line at its number, and then `net(x)` has the type that `forward` returns, also where nobody wrote one. A text that is open is searched for mistakes, which costs seconds in a large package. So for transformers there is `spelled.ts`: its names, taken from six hundred files, and some of its files with lines said better, in a folder beside the package's own (PEP 561, "partial"), read only where they are needed.

**What each line costs** (`server/modules/cost`, `client/src/features/cost`, `shared/cost.ts`). It is an ordinary run with `options.count`: `Counter.wrap` puts callgrind before a compiled program, or `lines.py` before one in Python, and reads what they leave when it has ended, by whatever way. Callgrind counts by instruction. `spots.ts` asks addr2line which lines stand behind each one, because an optimizing compiler puts functions into each other, and `callgrind.ts` gives the instruction to the innermost line that is the reader's own. So `push_back` counts for the line that calls it, and a function that nothing calls any more still has its row, with the one it was built into. Every sentence about a line is made in `say.ts`, a pure function of the numbers and the source.

**What a program asks of the kernel** (`server/modules/kernel`, `client/src/features/kernel`, `shared/kernel.ts`). It is an ordinary run with `options.watch`: `Kernel.wrap` puts strace before the program, which writes into a named pipe while the program runs. The pipe is read as fast as it can be and holds up a program that never stops asking, so nothing piles up. `reader.ts` makes calls out of the lines, whole or broken off: each with its own source line (`stacks.ts`, by the debug information), with the call that ended its wait, and with what it did to the open descriptors. What the loader does before `main` is a fold, what a library does for itself is marked `house`, a loop becomes one call with a count, and between the oldest and the newest calls of a long run there is a gap that keeps what was open. Windows get what has changed up to ten times a second and hold the same state (`story.ts`). `say.ts` makes every sentence, a pure function of a call and the story around it, and `lanes.ts` what is drawn beside them. strace spends most of its time on names of functions that nobody reads; `nameless.c`, loaded into strace alone, spares it that. The saved outputs in `test/kernel` have the line in place of the address, so the tests need neither strace nor a compiler to read them.

## The client

Features plug in through `core/registry.ts` from their `features/<name>/index.ts`, imported in `features/index.ts`:

- `registerSource({ kind, label, icon, load, claim, rank })`: something that opens on the reading side. `claim(url)` turns a pasted address into it.
- `registerPanel({ id, title, icon, order, load, when, badge, tools })`: a tab under the editor. Orders: output 10, terminal 20, tests 30, problems 40, time machine 50, cost 55, kernel 57, debug 60.
- `registerScreen({ view, title, load })`: a whole screen, by the first word of the address.
- `registerSlot({ place, id, order, load, when })`: room left by the frame: `bar`, `status`, `run`, `settings`, `rail`, `home`, and `reading`, a drawer under or beside what you read that is open while `when` holds.
- `registerFinder({ id, heading, order, find })`: results in the palette. `link(url)` says what else can be done with a pasted address, under "Open".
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
- `prefs` / `setPref`, `route` / `go(path)`, `on(event)`, `api.get/post/put/patch/del`, `sure(method, path, body)` for what the reader has done and must not be lost, `socket(path)` from `core/line.ts`, `toast(text, {action})`, `fail(error)`.

Need something these do not offer? Add it to them, small and general, and say so in your report. Do not reach around them.

## The machine is far away

Everything crosses a tunnel, at times one of 200 milliseconds there and back. What costs is not the size of an answer but the number of questions that have to wait for each other. So:

- **What a window asks next comes along.** `shared/next.ts` lists the addresses that a workspace or the front page will ask for, `server/along.ts` sends their answers with the first one, and `api.get` finds them there (`bring` in `core/api.ts`). They count for a few seconds, and not after the server has said that something of the kind changed. The page of the desk (`server/page.ts`) brings the same, and `?at=` says where it opens. A part that asks for something new as soon as it is shown should add its address there. Forgotten, it costs only time.
- **An address with a version is asked for once.** `c.forGood()` tells the browser to keep an answer; the map is `/atlas?v=…`.
- **One line for all that is said.** A browser opens WebSockets one after another. `socket(path)` gives a voice on the one that is there (`shared/voices.ts`); to both ends it looks like a WebSocket. Long messages are cut and take turns, so a key never waits behind them. `core/line.ts` makes the line anew when it is gone, and all voices with it. In a test, `routeVoice` (`test/lib/voices.ts`) takes the place of one.
- **The app is cut by where one is** (`client/chunks.ts`): `app`, `front`, `read`, `work`, `panels`, `book`, and what others have made in files of their own, which stay the same for months. A part that is shown as soon as a workspace opens belongs into the list there, or it is one more question; one that imports Monaco belongs to `work`, or what one reads waits for the editor.
- **A terminal shows letters before the shell does** (`features/terminal/echo.ts`), but only after the shell has drawn one of this line by itself, and fainter until it has drawn them all.
- **A page of a book comes whole** (`features/pdf/pieces.ts`): the server opens the file as PDF.js would, and sends all pieces that it asked for.
- **What was done waits.** Texts have their drafts, `sure` keeps the rest in the browser until the machine has it.

`node test/tools/evening.ts home train` walks through an evening over lines of `test/lib/line.ts` and says what was waited for, `--asks` which questions were asked; `node test/tools/start.ts` does it for the start of the app, over a real SSH connection.

## Workspaces, sources, places

A `Source` has a `kind`, a `ref` (inside ocsr) or `url` (outside), and `at`, the place where the reader left it. Every kind restores `at` exactly: the second in a video, the page and zoom of a PDF, the scroll of a lesson. An open source watches `source.at`: a note or a citation that leads to a place writes it there (`seconds`, `page`, `find` for a passage).

What is in front of the reader says so with `sight({ id, kind, order, title, get, offers, scopes })` from `core/sights.svelte.ts`, for as long as it is there: a question asked with **Ask** can take it along, and `get` is only called then. `emit("ask", { part, question })` opens it with a passage, or asks at once.

What the reader wants to keep goes to the notes: `emit("capture", { kind, title, text, url or ref, page, at, image, lang, note })`, the type is `Capture` in `shared/notes.ts`. `ref` forms: lesson `computer-systems/linked-structures`, exercise `oser/lru-cache/linked-list`, problem `trentorch/<name>`, topic `data-structures`, PDF a content hash.

**What was done, and what is next.** `progress` holds four times for each lesson, exercise and topic (opened, read, done, passed); `shared/progress.ts` works out from them where a topic stands, on both sides. The goal is a preference (`prefs.goal`: a line or a topic). `features/map/goal.svelte.ts` knows the way there, from what each topic needs, without what is known already; the front page, the end of a topic and the map ask it. The days (`server/modules/days.ts`, `features/days`) are put together from what is kept anyway: `progress`, the answers in reviews, the versions of files that were written into. Only what was open in front of the reader for a while is noted for them, in the table `seen`. A day begins at four in the morning (`shared/days.ts`).

## Whoever thinks along

`server/mind.ts` is the only place that talks to a model: `mind.think({ system, text, signal }, { text })` starts the `claude` command that the reader has chosen, without tools, settings or memory, or the program of their own from `config.json`, and streams what it says. Nothing asks it before the reader has chosen one: `asking.helped()` (`features/ask`) opens **Who should help you?** the first time. What it is told stands in a `words.ts` beside each module, and changes to those texts are changes to the product: try them on real material.

- **A stretch of what one reads.** A sight can also have `scopes()`: the chapter, the section, the page, what was watched so far, each with a stable id, its text and the way back to it. Questions and exercises are made of these. A website names its sections itself (`parts` and `look` in `helper/study.js`).
- **Ask** (`server/modules/ask`, `features/ask`). `draw` answers with a picture: SVG from which `drawing.ts` lets shapes and words through and nothing else, drawn as it arrives, in the desk's own colours; in the notes it is a file. `beside` says one thing after each check (`beside.svelte.ts`) and is not kept.
- **Questions** (`server/modules/quiz`, `features/quiz`, `shared/quiz.ts`). They are written one to a line, so the first is there while the others are thought up. A program whose output is asked for is run first, and what it really prints is the answer. An answer in one's own words is read and judged; each becomes a card in Review, with `about`, the way back to the place that explains it.
- **Exercises** (`server/modules/made`, `features/made`, `shared/made.ts`). The task is shown as it is written. Then `Maker.tried` lets its tests run on the solution, which must pass them all, and on the empty starter, which must not; what is wrong goes back, twice at most. One that is right becomes a folder of plain files in `~/ocsr/made`, with the ref `made/<name>`, and everything else treats it like any other problem.
- **The box** (`server/modules/practice/box.py`). Code that nobody has read runs before the reader sees it, and it may come from a page that wanted it so. Python is looked at first: only modules and names that belong into an exercise. Then Linux (Landlock) shuts the process in: it reads Python and its libraries, writes into its own folder, and reaches neither the network nor other programs. C is looked at by `lookC` and runs in the same box. The reader's own code for such an exercise runs in there too.
- **Videos.** `chapters.ts` finds the chapters of a lecture in its transcript, once; `said.ts` looks through all transcripts for the palette. A lecture that YouTube plays only on its own page stands in the desk as that page with nothing but its player to be seen (`film` in `helper/site.js`, `page` in `features/video/player.ts`), and its transcript comes from the list beside it.

## Routes, and exercises of the desk's own

A route is a file in `content/routes`, offered in the order of its name: stages with a few steps each, and every stage gives something that the reader has made. A step names a lesson, an exercise or a problem by its `ref`, or an address of the web, and says in `do` what to do with it. `from` and `until` are headings of a lesson: the reader is taken in at the one, and told at the other that the route needs no more. Titles come from the material, since these files are public and some of the lessons are not. `test/routes.test.ts` holds each route to what it promises, down to the words (no durations, nothing "simply").

Nothing about a route is stored. `features/route/route.svelte.ts` works out where the reader is from the same marks as everything else. A stretch of a lesson has a mark of its own (`ref@part`), because whoever has read it has not read the lesson, and where somebody was on a route is marked for that route (`route/<id>@…`). A route has one workspace (`Workspace.route`), so that what is made on it lies in one place, and three things to show it there: its page as a tab, the rail, and a strip above what is being read (the slot `guide`).

**A route of one's own** is a file in `~/ocsr/routes`, kept by `server/modules/courses` and shown by the same code: `roadmap.routes` has both kinds, and `Route.own` tells them apart. Its steps have no texts and no station but `links`, each of a kind (video, slides, reading…), and it lives for itself: when the page it was made from changes or goes away, nothing on it changes until the reader looks again. A link's `key` is made of its address (`named` in `content/routes.ts`; for what is in ocsr it is the `ref`), and a step gets one from its first link or its name and keeps it, so that whatever was done is still done after the route was changed, read anew, or made once more. What was left out on purpose stands in the file as well (`left`, `without`), else it would come back with the next look. `again` only ever adds. A change says which state it began from (`own.changed`), and is refused when another window was faster.

**A page becomes a course** in two steps, both without the network and without a model. `shared/outline.ts` makes lines of its HTML: headings, rows, items, links, with their columns. `shared/course.ts` finds the course in these: tables whose columns say what they are (a schedule), and lists and lines below headings, each read into steps with a title, a number, a day and links by kind. The same step found twice becomes one. The stages are those that the page names, else the weeks of its days. Where the page itself gives nothing, the contents at its side are read (a book). `sure` says how much a page looks like a course, and from `SURE` on the desk offers to follow it. Some front pages only lead to the schedule: `elsewhere` names the pages of the same site that are worth a look, and the server reads them too. The page that is open says how it is built (`ask: "page"`, in `helper/study.js`), with all that scripts have put into it and without what is hidden; without the helper the server fetches it. `test/fixtures/courses` holds real pages as such lines, and `test/course.test.ts` says what has to be found in each. Whoever changes a rule for one page sees there what it does to the others. A playlist comes from the video module (`app.use("video")`).

Done by itself is only what is certain: a video that played up to its end (`features/course/run.ts`), a PDF whose last page was reached from the one before (the reader says `last-page`), an exercise whose tests pass. With a video, the slides and notes of the same step count as read.

`content/exercises/<project>/` has a `README.md` that names its steps, and a page for each, written like those of OSER and read by the same code (`content/exercise.ts`): `desk/words/count` is `content/exercises/words/count.md`, its tests are in `content/tests/desk/words/count`, and what its programs read lies in `data/` beside the page. The page only names these files, and the server puts them into the workspace (`POST /api/given/<workspace>`), so that a book does not travel with every page. `links.yaml` puts each at its station. The solution that the tests were tried with is offered after the first check, as with problems (`/api/doc/<ref>/solution`), also for exercises of OSER. An exercise may have been begun in another workspace, at its station or on another route: `/api/begun/<ref>` says where, the page offers to go on with it, and the search opens it there.

### Programs with a mistake

`content/hunts/` says which programs with one mistake the reader may be given (`server/modules/hunts`, `features/hunt`). Those in `typical.yaml` are the `wrong-*` references of the exercises, each with the sentence that is shown at the end. A reference that has no sentence there is not offered, so a new one needs a line. Those in `made.jsonl` are solutions of TrenTorch with one place changed: the file holds the hash of the solution, the place and both pieces, and what no longer fits the solution on this machine is left out. `node content/hunts/make.ts` makes the file again and says how at its top. The program lies in `hunts/…` in the workspace and is held to the tests of the exercise it comes from, but passing them never marks that exercise as solved.

## Notebooks

A notebook is Python text with `# %%` lines in the one editor there is, never one editor for each cell. So completion, search, Vim, the history and merging work in it without knowing of it. The file stays what its author made: `server/modules/cells/notebook.ts` knows where every cell stands in the JSON and writes only what changed, byte for byte the way the file is written elsewhere. The files module calls this a *guise* (`files.guises`): a file whose text is not its content.

- **The session** (`native/cells/`, standard library only) is run by the workspace's own Python, holds the names, and speaks to `server/modules/cells/book.ts` over pipes. It belongs to workspace and file, and outlives the window. What people type in cells that is not Python (`!ls`, `%pip`, `%%bash`, `np.dot?`) is translated in `shared/cells.ts`, one rule for the session, the colors and the language servers.
- **In the editor** (`client/src/features/cells/stage.svelte.ts`) results are view zones, drawn only near the view. Whatever gets its height later must not move what is being read or written: every change of layout goes through `still()`.
- **What the names are now**: `native/cells/ocsr_cells/know.py` tells the editor of the session's objects: columns, keys, attributes, shapes, signatures, documentation. It looks and never runs anything of the reader's: no property, no `__getattr__`, no `repr`, no call of a class it does not know. While a cell runs there is no answer. For names in a list one that takes longer than 100 ms is none; for what only the session can say, 600 ms. `shared/know.ts` reads from the text what is meant at the cursor. `client/src/features/cells/know.ts` puts the answers into Monaco's list, help and parameters: one list out of the session's and the language server's, which between quotes does not wait for the server. `name?` opens the panel About.
- **Controls** are the workspace's own `ipywidgets`, which believes to be in Jupyter: `native/cells/ocsr_cells/widgets.py` carries what it says about each slider over the session's wire. Their state lives in `server/modules/cells/controls.ts`, so every window sees the same and a window that comes later finds them where they stand. There the newest value waits while Python is busy: a function under a slider never runs behind the hand. `client/src/features/cells/widgets/` draws them, one component for each family; nothing of Jupyter's own scripts runs. A notebook file keeps the state of what its results show in `metadata.widgets`, as everywhere.
- **From the web** (`server/modules/cells/web.ts`, `shared/notebooks.ts`) a notebook is a document like a lesson, with the ref `web/github.com/…`. The server sends its cells, results and colors; `client/src/features/lesson/notebook.ts` makes the page of them and cleans what strangers wrote. So highlights, notes, the outline and Ask work on it. `dialects.ts` is for books with a Markdown of their own. The reader's copy is an ordinary file; `.ocsr/taken.json` in the workspace remembers where it came from.

## The app

`app/` is an Electron program that stays small, because everything else comes from the machine: the desk itself over the tunnel, and with it, when it is newer, the page of the window and the scripts for sites. It is plain JavaScript with types in comments and has its own `package.json`; `npm install` in `app/`, then `npx electron app/`.

| File | What it does |
| --- | --- |
| `main.js` | One instance, one window, what the desk can ask of the laptop, and what comes from outside: links, files on the icon. |
| `window/host.js` | Stands in the place of `helper/host.js`: a site is a `<webview>`, so it is nobody's frame and no site refuses it. |
| `preload.cjs` | Two things in one file. In the window's page it gives `shell`. In every site, and in a player inside the desk, it is the line to the window: it gives `site.js` and `study.js` the few functions of an extension that they use. |
| `sites.js` | What sites get: a session of their own that never sees the desk's key, requests, permissions, files, the windows they open. |
| `quiet.js` | Keeps advertising, trackers and cookie notices out, with the lists of EasyList and uBlock Origin. |
| `menu.js` | The menu of the right mouse button. The desk draws it (`features/app/Menu.svelte`), the app does what is chosen. |
| `folder.js` | The one folder on the laptop that belongs to ocsr. |

The desk finds out in `hello` that an app holds its window (`helper.app`), and what the laptop is like in `helper.state`; it asks with `shell({ app: "zoom", by: 1 })`. All of it is in `features/app/`. Its top bar is the window's title bar: `--bar-left` and `--bar-right` keep the room of the system's buttons, and where the bar is empty the desk says so, and strips of the window's page lie there by which the window is moved.

Two processes share the keyboard, and it is easily lost between them: `retake` in `site/helper.svelte.ts` says how. A shortcut pressed in a site is told by its page; where none is there yet, or it hangs, the main process gives the key to the desk (`heed` in `sites.js`). Look at it with `test/app.keys.test.ts`, which types with real keys. Playwright attached to the app bends the focus, and draws sites at the wrong width in its pictures.

What must hold (`test/attack.app.test.ts` tries to break it):

- **The key** goes only into requests of the desk's own page (`sites.js`), and only to a desk that has shown that it knows it: `/health?prove=<word>` answers with an HMAC over the word and the desk's port (`server/http.ts`, `meet` in `link.js`, `knock` in `helper/host.js`). On a shared machine anyone can listen on that port while the desk is away. So the app does not go there at all: the desk also listens on `~/ocsr/desk.sock`, which only its owner can open, and the SSH connection leads to that (`open` in `ssh.js`). The port is for machines that do not allow it, for `ssh -L` and for the browser.
- **A site gets one thing for one touch**, and by itself nothing: one window or tab, one mail, one file, one question for a name (`earned` in `sites.js`). Whether there was a touch the main process hears from Electron, never from the page. A file that comes without one is offered.
- **The laptop and the reader's programs** (`localhost`, `p8080.localhost`) are out of reach for a site. Who sends a page there is asked of Electron (`led`): a site can steer a small window that stands on such a program.
- **Nothing of a site looks like the desk**: a full window, a small window and what a page says with `alert()` each name their site.
- Only the window's page may ask anything of `main.js` (`ours`), nothing that a site says is used as a path, a program or an address without being checked, and a site reaches the desk's address only when the desk has sent it there.

### Building and releasing it

`.github/workflows/app.yml` builds the app when `app/` or `helper/` changes on `main`, and every week with the newest Electron. It goes through the built app on Linux and, with `windows.yml`, on a real Windows, and only then publishes a release: the installers for Windows, an AppImage and a `.deb` for Linux, each for two kinds of processor, and `latest.json` with the version and the SHA-512 of every file (`app/release.js`). `app/update.js` and the scripts in `laptop/` read that. A version is `1.0.` and the number of the run.

The app updates itself without a library: the whole new file is fetched in the background, going on where a lost connection broke it off, and checked, and only then does it take the place of the old one when the app closes. On Linux that is one renamed file, on Windows the silent installer. Nothing is signed, because a certificate costs money every year.

To build it here: `npm install` and `npm run pack` in `app/`. `OCSR_BUILT_APP` lets `test/app.window.test.ts` run with what was built instead of with the folder, which is worth doing after a change to `builder.yml`: what is not packed is missed only there.

## The helper and the page

In the app the window shows `ocsr://window/desk.html`, in a browser `chrome-extension://<id>/desk.html`: the same page, and only `host.js` differs. What follows is about the browser, where sites are frames. That page holds two kinds of frames as direct children: the app (`http://127.0.0.1:<port>/`, filling the window) and one frame per open website, laid exactly over the rectangle the app gives it. Websites are direct children of the extension page because only there do the reader's own sign-ins reach them. The app and the helper talk with `postMessage`, always checking origin and source. Without the helper the app still works in any browser: sites that allow framing open in a plain frame, others offer a side window.

What the helper changes in the browser (`helper/rules.js`) is set by that page each time it opens, because the page is always read from the folder. Its background script is not: a browser that loads the helper from a folder keeps the first one it saw for good. So `background.js` holds only what need never change.

YouTube's player must be framed by our own page (it refuses an extension page), so the `video` source embeds it directly.

**The reader's own web servers.** `localhost:8080` is the machine, but in a browser on the laptop it would be the laptop. So the desk passes such a program on under `p8080.localhost:<port of the desk>` (`s8443.` for https): browsers send every `*.localhost` name to themselves, and so into the tunnel, and each program gets an origin of its own. `shared/ports.ts` translates; it happens only where an address leaves the app for a frame (`enter`) and where it comes back (`plain`), so everything else, notes included, knows only `localhost:8080`. The way in is `/api/ports/go`, behind the desk's key; after that a cookie holds the door open, or the helper's rule 6 where the browser leaves cookies out. `server/modules/ports.ts` rewrites what would betray the detour (Host, Origin, redirects, cookie domains, CORS answers), and announces a program that begins to listen.

**A page that is wider than its place** is made smaller until its text is whole. `needs()` in `helper/site.js` measures where the text ends (98% of it; a picture or a table that sticks out changes nothing) and says it as `wide`; `size()` in `helper/desk.js` makes the zoom of it and tells the desk with `fit`. What the reader chooses for a site comes first. The next page of the same host begins at the size of the last one, so that nothing jumps.

**Files a site offers** go into the workspace. `shared/take.ts` knows what an address has: a file that a browser would only save (`fileAt`), or the code behind a page of a repository (`repoAt`). `helper/site.js` tells the app of a click on such a link instead of letting it go; opened anywhere else, the address is claimed by the source kind `files`, which has a `take` in place of a view. The server (`server/modules/take/`) fetches it, or lets git do it, into `<workspace>/.ocsr/take-…`, takes archives apart (`archive.ts`, our own reader for zip and tar, because these come from strangers), and moves the result into place when it is complete; nothing of the reader's is ever written over. When a site refuses the machine, the helper fetches the file with the reader's sign-in (`fetch`), but only one that a click has led to or that is on the site of an open page, and the window hands it on. `client/src/core/signed.ts` is that way, for PDFs too.

## The way to the machine

In the app (`app/`, Electron) the connection is part of the program, and nothing else is needed on the laptop. The window still shows `helper/desk.html`; `app/window/host.js` takes the place of `helper/host.js`.

```
desk.html ── http ──▶ 127.0.0.1:<local> (door.js) ── one SSH connection (ssh.js) ──▶ the desk's port there
    ▲ status, questions ── link.js ── addresses and known keys (hosts.js), files of the laptop (folder.js)
```

- `link.js` is the only one that decides: which machine, when to try again, what to say. It has one state (`shared/link.ts`), says it whenever it changes, and is told what a person answered. The window draws what it hears and keeps nothing.
- **A machine that is new** goes through five steps, and each is said when it is true: found (its key is compared, or a person says yes to it), signed in, ocsr set up there if it is missing, the laptop's own key left there, the desk started. A password is only passed on: it is never written down or logged, and there are never more than three tries, because machines lock people out. From then on only the laptop's own key is used.
- **The local port stays the same for years**, since a browser keeps what it remembers by address. The door outlives the connection: while that is made anew, whoever knocks waits a moment, so a short break is not seen. A few connections to the desk are always open already, since each takes a way there and back.
- **What went wrong** is a `Trouble`: a code to act on and a sentence to show. After a refused key it waits a minute, otherwise a few seconds. A desk that was stopped is started only when someone has just opened the app or asks for it. The app renews itself and the desk does not, so a desk can be too old to show that it is the right one: then the window offers to bring it up to date (`renew`, which is `ocsr update` there), and does it without a word when the machine is only now being added. The other way round, a desk can be newer than the app: its page (`helper/`) asks for a `level` in `helper/app.json`, and an app that has a lower one stays with the page it came with. `test/app.past.test.ts` opens the desk with the app of the last release.
- What `~/.ssh/config` says about name, user, port and keys is read. Where it asks for more (a jump host, a condition), and for a Linux inside Windows, `ways.js` leaves the connection to the programs that are there.
- `bring.js` fetches the helper that belongs to the machine's version, and puts it in place at the next start, never under an open window.
- Everything the laptop keeps is in one folder: `settings`, `machines/<name>`, `key`, `known_hosts`, `link.log`, and `state` for other programs.

`test/lib/machine.ts` is a machine that does as it is told (asks twice, falls silent, shows another key), and `test/lib/window.ts` a window with nothing behind it, so every state of the first screen can be looked at.

## The time machine

A program runs once, under a recorder, and the window moves through what was written down. The rule that decides everything: it never shows a wrong value. What nobody has stored is `?`, what cannot be known says so, and text ends in `…` where it goes on unknown.

- **C, C++, Rust, Zig.** `shared/trace/dwarf.ts` turns the debug information into a plan (where to stop, where variables live). `native/recorder.c` follows the program with ptrace: at every line it compares the stack, the globals and the heap with how they were, and writes the differences. A zero stored over a zero changes nothing, so it also stops at the stores in the program's own code, and `native/shim.c`, loaded into the program, reports what the library stores, allocates and maps. A program without libraries is stopped at its system calls instead. `shared/trace/native.ts` turns the bytes back into values, in the browser. Always built without optimisation (`flagsFor`): optimised code has no place for many a variable. A test of an exercise may start the reader's program in a process of its own: until a line of theirs has run the recorder keeps all processes, and it records the one that comes to such a line first.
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
