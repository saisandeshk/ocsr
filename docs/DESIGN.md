# How ocsr looks, moves and speaks

The bar: someone opens this and feels it was made by one careful person who uses it every day. Calm, exact, fast. Nothing decorative, nothing unfinished.

## The one idea

**The line.** Every roadmap path has a color, like a metro line. Wherever you are, that color, `var(--path)`, marks *where you are and what is happening*: the station in the rail, the selected tab's underline, Run, the cursor, the line being executed, the moment on a timeline. Nothing else is colored, except syntax and the four states `--ok --warn --bad --info`. If you want to add color, you are probably solving the wrong problem. Use space, weight or order instead.

## Material

- Tokens only, from `styles/tokens.css`: `--bg` page, `--surface` reading side, `--raised` menus and dialogs, `--hover`, `--press`; `--line` between panes, `--line-2` around controls; `--ink` titles, `--ink-2` text, `--ink-3` secondary, `--ink-4` labels and hints. Never a raw color. Both themes must look right: check dark and light.
- Panes meet at 1px lines. No cards inside cards, no shadows except on things that float (menus, dialogs, the palette). Radii: 6px controls, 8px boxes in content, 12px floating sheets.
- Type: Inter for reading, titles, tabs and names. JetBrains Mono for code, small uppercase labels (`.label`), numbers (`.num`), and buttons with a verb. Sizes: 11 labels, 12 controls, 13 interface, 15.5 reading, 20 and 28 titles. Titles are weight 600 with slightly tight spacing.
- Heights: bar 44, tabs 36, tool rows 34, status 24. Controls 30 (26 in tool rows). Everything lines up across panes; look at the horizontal lines from left to right and make them meet.
- Icons: `@lucide/svelte`, size 14 to 16, strokeWidth 1.75. A language or a path is shown by its two-letter sign (`.sign`), not by a logo.

## Components

Use `ui/`: `Button` (solid = the one main action on a screen, path = acts on where you are, such as Run; line = the usual; quiet = in toolbars), `Menu`, `Dialog`, `Tabs`, `Split`, `Lazy`, `Toasts` via `toast()`, tooltips via `{@attach tip("Text", "Mod+K")}`. Every icon-only button has a `label`. If a component lacks something, improve it for everyone; do not make a second one.

Svelte 5 in its current form: runes, `{const x = $derived(…)}` in markup, `class={["a", { b }]}`, `{@attach …}`. No `class:`, `use:`, `{@const}`, stores or legacy events.

## Motion

120ms for hover and small state, 220ms for things that move, `var(--ease)`. Motion explains where something came from; it never makes anyone wait. Respect reduced motion.

## Every screen has five states

Empty (says what goes here and offers the first step), loading (keeps the layout; no spinner in the first 300ms, no jumping when content arrives), working, failed (what happened, in a sentence, and what to do now), and full (long names, hundreds of items, a narrow pane). Panes get as narrow as 320px and as wide as 2500px: use container queries, not the window's width.

A formula that is wider than its line loses nothing: it takes the room beside the text, then smaller letters down to four fifths, then a second line where a relation or a plus begins. Only what cannot be broken scrolls, and fades where it goes on (`features/lesson/room.ts`).

## Keyboard

Everything works without a mouse, focus is always visible, Esc goes back one step, arrow keys move inside lists, tabs and trees. New shortcuts are commands. Do not take keys the editor needs. Mod+K search, Mod+L open a link, Mod+Enter run, Mod+Shift+Enter record, F5 debug, Alt+1/2/3 what to show, Alt+[ ] sources, F6 between what one reads and the code, Alt+J K L the video, Alt+G on to whatever comes next. A page that is a list has numbers in its margin (`ui/quick.ts`), and a button that has a key says so to `tip`, for whoever holds Alt.

## Words

Plain words, short sentences, sentence case. Name things by what the reader sees and does, never by how they are built. Buttons say what happens ("Open", "Record", "Add to notes"), and the message afterwards uses the same verb. Errors say what happened and what to do, without apology and without codes. No exclamation marks, no jokes, no "simply" or "just". Do not explain what is visible.

## Speed

It travels over an SSH tunnel. Typing never waits for the network. Anything under the finger answers within 50ms; show the result of an action before the server confirms it when that is safe, and take it back with a message if it fails. Load heavy code when it is first needed.
