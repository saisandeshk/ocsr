// Find in the notes: one line at the top, a count, and Enter to move on.
import {
  closeSearchPanel,
  findNext,
  findPrevious,
  getSearchQuery,
  SearchQuery,
  setSearchQuery,
} from "@codemirror/search";
import type { EditorView, Panel, ViewUpdate } from "@codemirror/view";
import { ChevronDown, ChevronUp, Search, X } from "@lucide/svelte";
import { draw } from "./icons";

export function finder(view: EditorView): Panel {
  const dom = document.createElement("div");
  dom.className = "find";
  dom.innerHTML = `${draw(Search)}<input type="text" placeholder="Find in these notes" aria-label="Find in these notes" spellcheck="false" main-field="true"><span class="num" aria-live="polite"></span><button type="button" aria-label="Previous">${draw(ChevronUp)}</button><button type="button" aria-label="Next">${draw(ChevronDown)}</button><button type="button" aria-label="Close">${draw(X)}</button>`;
  const input = dom.querySelector("input")!;
  const count = dom.querySelector("span")!;
  const [prev, next, close] = dom.querySelectorAll("button");
  input.value = getSearchQuery(view.state).search;
  const tally = () => {
    const q = getSearchQuery(view.state);
    if (!q.search) {
      count.textContent = "";
      return;
    }
    let n = 0;
    let at = 0;
    const here = view.state.selection.main;
    for (const c = q.getCursor(view.state) as Iterator<{ from: number; to: number }>; n < 999;) {
      const r = c.next();
      if (r.done) break;
      n++;
      if (r.value.from === here.from && r.value.to === here.to) at = n;
    }
    count.textContent = n ? `${at || "–"} of ${n}` : "None";
  };
  // Going to a match selects what is in the field, and the next letter would replace it.
  input.oninput = () => {
    const at = input.selectionStart;
    view.dispatch({ effects: setSearchQuery.of(new SearchQuery({ search: input.value, literal: true })) });
    if (input.value) {
      view.dispatch({ selection: { anchor: view.state.selection.main.from } });
      findNext(view);
      input.setSelectionRange(at, at);
    }
    tally();
  };
  dom.onkeydown = (e) => {
    if (e.key === "Enter") (e.shiftKey ? findPrevious : findNext)(view);
    else if (e.key === "Escape") {
      closeSearchPanel(view);
      view.focus();
    } else return;
    e.preventDefault();
    e.stopPropagation();
  };
  prev.onclick = () => findPrevious(view);
  next.onclick = () => findNext(view);
  close.onclick = () => {
    closeSearchPanel(view);
    view.focus();
  };
  return {
    dom,
    top: true,
    mount: () => {
      input.select();
      tally();
    },
    update: (u: ViewUpdate) => {
      if (u.docChanged || u.selectionSet) tally();
    },
  };
}
