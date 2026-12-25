// What the text editor itself can do, under names a reader understands and with VS Code's keys. They are commands like
// any other, so the palette finds them and the Keys page can give them other keys. The last word of a row is what
// people used to other editors look for.
import { command, type Command } from "../core/commands.svelte";
import { prefs } from "../core/prefs.svelte";
import { ide } from "./ide.svelte";

const table: Record<string, [id: string, title: string, keys?: string, also?: string][]> = {
  Edit: [
    ["undo", "Undo", "Mod+Z"],
    ["redo", "Redo", "Mod+Y Mod+Shift+Z"],
    ["editor.action.commentLine", "Comment or uncomment lines", "Mod+/", "toggle comment"],
    ["editor.action.blockComment", "Comment or uncomment a stretch", "Alt+Shift+A"],
    ["editor.action.moveLinesUpAction", "Move lines up", "Alt+ArrowUp"],
    ["editor.action.moveLinesDownAction", "Move lines down", "Alt+ArrowDown"],
    ["editor.action.copyLinesUpAction", "Copy lines up", "Alt+Shift+ArrowUp"],
    ["editor.action.copyLinesDownAction", "Copy lines down", "Alt+Shift+ArrowDown"],
    ["editor.action.deleteLines", "Delete lines", "Mod+Shift+K"],
    ["editor.action.insertLineAfter", "New line below"],
    ["editor.action.insertLineBefore", "New line above"],
    ["editor.action.joinLines", "Join lines"],
    ["editor.action.indentLines", "Indent lines", "Mod+]"],
    ["editor.action.outdentLines", "Outdent lines", "Mod+["],
    ["editor.action.duplicateSelection", "Duplicate the selection"],
    ["editor.action.transpose", "Swap the letters around the cursor"],
    ["editor.action.sortLinesAscending", "Sort lines, A to Z"],
    ["editor.action.sortLinesDescending", "Sort lines, Z to A"],
    ["editor.action.removeDuplicateLines", "Remove repeated lines"],
    ["editor.action.transformToUppercase", "Make upper case"],
    ["editor.action.transformToLowercase", "Make lower case"],
    ["editor.action.transformToSnakecase", "Make snake_case"],
    ["editor.action.transformToCamelcase", "Make camelCase"],
    ["editor.action.transformToPascalcase", "Make PascalCase"],
    ["editor.action.formatDocument", "Format the file", "Alt+Shift+F", "document beautify"],
    ["editor.action.formatSelection", "Format the selection"],
    ["editor.action.reindentlines", "Indent the file again"],
    ["editor.action.trimTrailingWhitespace", "Remove spaces at line ends"],
    ["editor.action.removeBrackets", "Remove the brackets around", "Mod+Alt+Backspace"],
    ["editor.action.triggerSuggest", "Suggest", "Mod+Space", "completion autocomplete intellisense"],
    ["editor.action.triggerParameterHints", "Show the parameters", "Mod+Shift+Space", "signature help"],
    ["editor.action.quickFix", "Fix or improve here", "Mod+.", "quick fix code action"],
    ["editor.action.refactor", "Refactor", "Mod+Shift+R"],
    ["editor.action.rename", "Rename everywhere", "F2", "symbol"],
    ["editor.action.linkedEditing", "Edit the matching tag too", "Mod+Shift+F2"],
    ["editor.action.pasteAsText", "Paste as plain text"],
  ],
  Select: [
    ["editor.action.addSelectionToNextFindMatch", "Select the next match too", "Mod+D", "multi cursor"],
    ["editor.action.selectHighlights", "Select every match", "Mod+Shift+L", "multi cursor"],
    ["editor.action.changeAll", "Change every match", "Mod+F2"],
    ["editor.action.moveSelectionToNextFindMatch", "Skip this match, select the next"],
    ["editor.action.insertCursorAbove", "Add a cursor above", "Mod+Alt+ArrowUp", "multi cursor"],
    ["editor.action.insertCursorBelow", "Add a cursor below", "Mod+Alt+ArrowDown", "multi cursor"],
    ["editor.action.insertCursorAtEndOfEachLineSelected", "Add a cursor to each selected line", "Alt+Shift+I"],
    ["cursorUndo", "Undo the last cursor move", "Mod+U"],
    ["editor.action.smartSelect.expand", "Select more", "Alt+Shift+ArrowRight", "expand selection"],
    ["editor.action.smartSelect.shrink", "Select less", "Alt+Shift+ArrowLeft", "shrink selection"],
    ["expandLineSelection", "Select the line", "Mod+L"],
    ["editor.action.selectToBracket", "Select to the bracket"],
  ],
  Go: [
    ["editor.action.revealDefinition", "Go to the definition", "F12 Mod+F12", "jump symbol"],
    ["editor.action.peekDefinition", "Look at the definition here", "Alt+F12", "peek"],
    ["editor.action.revealDeclaration", "Go to the declaration"],
    ["editor.action.goToTypeDefinition", "Go to the type", "", "type definition"],
    ["editor.action.goToImplementation", "Go to the implementation"],
    ["editor.action.goToReferences", "Show every use", "Shift+F12", "find references usages callers"],
    ["editor.action.jumpToBracket", "Go to the matching bracket", "Mod+Shift+\\"],
    ["editor.action.wordHighlight.next", "Next occurrence of this word", "F7"],
    ["editor.action.wordHighlight.prev", "Previous occurrence of this word", "Shift+F7"],
    ["editor.action.showHover", "Explain what is under the cursor", "", "hover documentation"],
  ],
  Find: [
    ["actions.find", "Find in this file", "Mod+F"],
    ["editor.action.startFindReplaceAction", "Replace in this file", "Mod+H"],
    ["editor.action.nextMatchFindAction", "Next match", "F3"],
    ["editor.action.previousMatchFindAction", "Previous match", "Shift+F3"],
    ["editor.action.nextSelectionMatchFindAction", "Find the selected text", "Mod+F3"],
  ],
  Fold: [
    ["editor.fold", "Fold", "Mod+Shift+["],
    ["editor.unfold", "Unfold", "Mod+Shift+]"],
    ["editor.toggleFold", "Fold or unfold"],
    ["editor.foldAll", "Fold everything"],
    ["editor.unfoldAll", "Unfold everything"],
    ["editor.foldLevel1", "Fold to the first level"],
    ["editor.foldLevel2", "Fold to the second level"],
    ["editor.foldAllBlockComments", "Fold comments"],
    ["editor.createFoldingRangeFromSelection", "Fold the selection"],
  ],
  View: [
    ["editor.action.toggleTabFocusMode", "Let Tab move between controls", "Mod+M"],
    ["editor.action.revealCursor", "Show the cursor"],
  ],
};
/** The editor that has the focus: one inside a comparison or a peek counts too. */
export const target = () => ide.monaco?.editor.getEditors().find((e) => e.hasTextFocus()) ?? ide.editor;
const list = Object.entries(table).flatMap(([group, rows]) =>
  rows.map(([id, title, keys, also]): Command => ({
    id: "edit:" + id,
    title,
    also,
    group,
    keys,
    where: "code",
    when: () => !!ide.tab?.doc || !!ide.tab?.shows,
    run: () => {
      const e = target();
      if (!e) return;
      e.focus();
      // The key that brings the list opens and closes, once it is there, what is said beside it.
      if (/triggerSuggest$/.test(id) && e.getDomNode()?.querySelector(".suggest-widget.visible"))
        return e.trigger("keys", "toggleSuggestionDetails", null);
      const a = e.getAction(id);
      return a ? a.run() : e.trigger("keys", id, null);
    },
  })),
);

export function install() {
  command(...list);
  // Monaco still answers to a key that was moved elsewhere, unless it is told not to.
  $effect.root(() => {
    $effect(() => {
      if (!ide.editor || !ide.monaco) return;
      const { KeyCode, KeyMod, editor } = ide.monaco as any;
      const moved = list.filter((c) => c.keys && prefs.keys[c.id] !== undefined);
      const code: Record<string, number> = {
        "[": KeyCode.BracketLeft,
        "]": KeyCode.BracketRight,
        "/": KeyCode.Slash,
        "\\": KeyCode.Backslash,
        ".": KeyCode.Period,
        Space: KeyCode.Space,
        Backspace: KeyCode.Backspace,
        ArrowUp: KeyCode.UpArrow,
        ArrowDown: KeyCode.DownArrow,
        ArrowLeft: KeyCode.LeftArrow,
        ArrowRight: KeyCode.RightArrow,
      };
      const rules = moved.flatMap((c) =>
        c.keys!.split(" ").map((k) => ({
          command: "-" + c.id.slice(5),
          keybinding: k
            .split("+")
            .reduce(
              (n, p) =>
                n |
                (p === "Mod"
                  ? KeyMod.CtrlCmd
                  : p === "Alt"
                    ? KeyMod.Alt
                    : p === "Shift"
                      ? KeyMod.Shift
                      : (code[p] ?? KeyCode["Key" + p] ?? KeyCode[p])),
              0,
            ),
        })),
      );
      if (!rules.length) return;
      const off = editor.addKeybindingRules(rules);
      return () => off.dispose();
    });
  });
}
