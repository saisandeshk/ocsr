// Text on its way into a shell, and what a program puts on the clipboard.
//
// A paste comes to the shell between two marks, ESC [ 200~ and ESC [ 201~, and the shell shows it instead of running it. A text that
// has the second mark in it ends the paste early, and what follows is taken for typed: a line break then runs it. Whoever fills the
// clipboard could do that: a program (OSC 52), a page with its own idea of what is copied, the code of a lesson.

/** A paste without the marks. Nobody pastes them on purpose. */
export const cleanPaste = (text: string) => text.replace(/\x1b\[20[01]~/g, "");
/** Text without the signs that nobody sees: ESC and its like. Tabs and line breaks stay. */
export const cleanText = (text: string) => text.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, "");
