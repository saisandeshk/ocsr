# What a document looks like

`GET /api/doc/<ref>` returns a `Doc` (`shared/types.ts`). Its `html` is the whole document in reading order, without the title. Everything else in the `Doc` repeats a part of it for use elsewhere (an outline, a hover card, the review deck), so nothing has to be added to the page from the other fields.

Rules that always hold:

- **Only these elements and classes.** The HTML is built from Markdown by our own renderer. Raw HTML in the sources passes an allowlist: no scripts, no event handlers, no styles of theirs, no form controls. It is safe to insert with `{@html}`.
- **No colors except syntax**, which is `style="color:var(--s-keyword)"` and so follows the theme by itself.
- **Every `id` is an anchor.** `<ref>#<id>` opens the document there. Ids of questions and headings stay the same when other parts of the text change.
- **Nothing moves after it is shown.** Figures carry `width` and `height`; formulas are already drawn.
- Load `katex/dist/katex.min.css` once. Nothing else is needed.

## Refs

| Ref | Document |
| --- | --- |
| `computer-systems/linked-structures` | a lesson: course, anchor of its heading |
| `computer-systems/part-04` | the opening of a part, with links to its lessons |
| `computer-systems/appendix-glossary` | an appendix of a course |
| `computer-systems/about` | what the course is |
| `oser/lru-cache/linked-list`, `oser/lru-cache` | an exercise, and the project it belongs to |
| `trentorch/linear-regression-mse-loss` | a problem |
| `web/github.com/karpathy/micrograd/blob/master/demo.ipynb` | a notebook on the web. Its `html` is empty: the window makes the page from `Doc.notebook` |

## Lesson

```html
<p class="lead">…</p>                          the lesson in one sentence (also Doc.summary, as plain text)
<aside class="box box-setup">…</aside>          how the programs were built and what they need
<nav class="needs">                             "You will need"
  <p class="needs-name">You will need</p>
  <ul><li><a class="ref" data-ref="…"><span class="no">4.5</span> Structures</a> <span class="why">for a structure with …</span></li></ul>
  <p class="needs-more"><strong>Big Ideas:</strong> …</p>
</nav>
<section class="sec" data-sec="words">          one per standard section
  <h2 id="new-words-in-this-lesson">New words in this lesson</h2>
  …
</section>
<p class="more"><strong class="run-in">More practice.</strong> …</p>      the last paragraph
```

`data-sec` is one of: `words` `where` `question` `build` `picture` `trace` `example` `why` `lost` `hood` `code` `later` `model` `check`; in milestones `built` `ideas` `explain` `next`; in some courses `cost` `realize` `tradeoffs` `change` `goals`. A section of the lesson's own has none.

Headings: `h2` opens a section, `h3` and `h4` are inside it. All have an `id`, and `Doc.toc` lists `h2` (depth 1) and `h3` (depth 2).

**Steps.** Each numbered step is a block, so that it can be marked while it is being read:

```html
<div class="step" data-step="3"><h3 id="step-3-…"><span class="step-no">3</span> Searching, and counting words</h3> … </div>
```

## Text

| Markup | What it is |
| --- | --- |
| `<strong class="run-in">Check.</strong>` | bold words that open a paragraph and name what it does |
| `<code>` | inline code. `<code class="long">` may break across lines; the others should not |
| `<span class="math" data-tex="…">` | an inline formula (KaTeX HTML inside) |
| `<div class="math-block" data-tex="…">` | a formula on its own lines. Can be wider than the page: let it scroll. Copy `data-tex` |
| `<a class="ref" data-ref="computer-systems/arrays#step-2-…">` | a link to another document. `data-ref` never points at something that does not exist. `href` is `#/read/<ref>` |
| `<a class="file" data-file="computer-systems/wf/v5/wf.c">` | a file or folder of a course's code: `GET /api/course-file/<data-file>` |
| `<a class="ext" href="https://…">` | the web: use `openLink` |
| `<span class="dead" title="…">` | a link whose target does not exist, or is in a course left off the desk |
| `<div class="table"><table>` | every table; the wrapper scrolls. `<table class="words">` is "New words": the first cell of a row is `<th scope="row" id="w-…">` with the word, the second its meaning, the third how to say it |

## Boxes

```html
<aside class="box box-insight"><p class="box-name">Key insight</p> … </aside>
<aside class="box box-word"><p class="box-name">New word</p><p class="box-title">sentinel</p> … </aside>
```

`box-title` is there when the box has a subject of its own.

| Class | Name shown | Holds |
| --- | --- | --- |
| `box-insight` | Key insight | the one sentence to take away |
| `box-word` | New word, Jargon | a term, its plain meaning and where the name comes from |
| `box-predict` | Pause and predict | a question to stop at, with its answer (see Questions) |
| `box-lost` | Where people get lost | a tempting wrong idea (the title) and why it is wrong |
| `box-idea` | Big Idea | an idea that returns through a course; `data-idea="BI-5"` |
| `box-definition` `box-theorem` `box-connection` | Definition, Theorem, Lemma, … | mathematics |
| `box-example` | Worked calculation, Example, Try it yourself, … | |
| `box-setup` | Code note | how to run the lesson's code |
| `box-voice` | the speaker | a line of dialogue |
| `box-note` | its own label | anything else |

A quotation without a label is a plain `<blockquote>`.

## Figures

```html
<figure class="fig" id="fig-4-9-1" data-themes>
  <img src="/api/figure/computer-systems/4-9-1.svg" width="860" height="330" alt="…" loading="lazy" decoding="async">
  <figcaption><span class="fig-no">Figure 4.9.1</span> Three nodes of 24 bytes …</figcaption>
</figure>
```

`src` is the figure as drawn, on white. `data-themes` says that `src + "?theme=dark"` is the same figure redrawn for a dark page: its background is clear, dark ink is light, and every color keeps its hue and its order of emphasis. Put that address in `src` (or in a second `img`) in the dark theme. Figures without `data-themes` need a light card. All are SVG and sharp at any size, and each carries the font of its words.

## Code

```html
<div class="code" id="c7" data-cell="c7" data-mode="run" data-lang="c">
  <div class="code-bar"><span class="code-no">5</span> <span class="code-lang">C</span> <span class="code-file">node.h</span> <span class="code-tag">stops with SIGSEGV</span></div>
  <pre class="code-text"><code>…</code></pre>
  <div class="out" data-varies><div class="out-bar">Output</div><pre>…</pre></div>
</div>
<pre class="diagram">…</pre>                   text drawn with characters: memory layouts, tables of bytes. Keep its line height tight and never wrap it
```

- `data-cell` is the `id` of a `Cell` in `Doc.cells`. The bar is empty for a block without a number, file or tag, and `code-no` is there only for blocks that run or write a file.
- Lines are separated by newlines; there is no element per line. `data-lines` has their number when it is over 40, for "Show all".
- `code-tag` says what is unusual: compiler flags, arguments, "does not compile, on purpose", "exits with 1".
- `out` is what the program really printed when the lesson was written. `data-varies`: it differs from run to run. In it `<span class="cut">` stands for lines left out, `<span class="ended">` for how the program ended.
- `<div class="out">` on its own is output shown without its program.

### Cells

`Doc.cells` has every code block except recorded output and diagrams.

- `mode`: `run` runs as written; `part` runs after the cells in `needs`; `file` only writes `file`; `show` does not run, and `why` says why not in a few words that continue "It …" ("is an excerpt: …").
- `needs` lists what must be in place first, in order. Ids are of this document, or `<ref>#<id>` for a cell of an earlier lesson.
- `attrs` are the ones written in the lesson (`cflags`, `args`, `stdin`, `exit`, `signal`, `compile`, `mask`, `copy`, …).
- `GET /api/cell/<ref>?cell=c7` returns everything needed to run it in an empty folder, `CellFiles` in `cells.ts`: `files` to write, `main` to open, and `note` when something has to be there that a folder cannot hold (a GPU, a data set).

## Questions

"Check your understanding":

```html
<ol class="questions">
  <li class="q" id="q-3f2a91c0"><p>…</p><details class="answer"><summary>Show the answer</summary>…</details></li>
</ol>
```

The box "Pause and predict" is a question too: `<aside class="box box-predict q" id="q-…">`. `Doc.questions` has the ones to remember, those of "Check your understanding" (and the review questions of exercises); `GET /api/question/<id>` finds either kind. Some lessons write a question as paragraphs; then it is `<div class="q" id="…">`. The id comes from the words of the question, so it survives other questions being added.

Any other `<details class="answer">` hides something to work out first.

## Traces

"Step through it" is `<ol class="trace">`. Each `<li>` is one step and may hold several blocks (a table of the state, code). `value` is set when a trace does not start at 1.

## Exercise

Sections, with the same boxes, code and links as above:

| `data-sec` | Holds |
| --- | --- |
| `task` | what to build. First comes `<p class="platform">` ("macOS or Linux · C17") |
| `behavior` | expected behavior, or an example session |
| `try` | something to work out on paper first |
| `concepts` | `<article class="concept" id="concept-…">` each: `h3`, an explanation, `<ul class="cites">`, `<ol class="questions">`, and `<p class="myth">` (a common misconception). An optional concept has `data-optional` |
| `tests` | how input and output are given, and a table of cases (`Doc.cases` has them too) |
| `scope` | what to leave out |

A citation is one `<li class="cite">`:

```html
<li class="cite" data-kind="book" data-book="CS:APP" data-at="§1.2, p. 4"><cite>CS:APP</cite> §1.2, p. 4</li>
<li class="cite" data-kind="book" data-book="Beej’s Guide to C" data-at="§18.1"><a class="ext" href="…"><cite>Beej’s Guide to C</cite> §18.1</a></li>
<li class="cite" data-kind="link"><a class="ext" href="…">printf(3)</a></li>
```

A project (`oser/lru-cache`) has the sections `task`, `try`, `steps` (`<ol class="steps">` of `ref` links, the final one with `class="final"`) and `read`.

## Problem

Sections `task` (with `Examples`, `Constraints` as `h3`), `hints` (`<details class="hint">` one by one), `theory` and `case` (what kind of work the problem comes from). `Doc.level`, and `Doc.files`: `starter` and `tests`. The statement never gives the solution away. `GET /api/doc/<ref>/solution` returns `{ files: [{ path, text }], html }`: the code in every language there is, Python first, and the explanation.

## Everything around the documents

| Request | Answer |
| --- | --- |
| `GET /api/atlas` | `Atlas`: the paths and the topics, each topic with its lessons, projects, problems, resources and the number of self-test questions |
| `GET /api/topic/<id>/units` | `Unit[]`: the self-tests of a topic. Question ids are `atlas/<unit>#<n>` |
| `GET /api/question/<ref>?at=<anchor>` | one question, wherever it was asked, with `ref` and `title` of that place |
| `GET /api/cell/<ref>?cell=c7` | `CellFiles`: what a block needs to run in an empty folder |
| `POST /api/cell/<ref>` | the same, written into a workspace: `{ workspace, folder, cell, fresh? }`. Files the reader already has there stay as they are unless `fresh` |
| `GET /api/doc/<ref>/solution` | `{ files, html }` of a problem |
| `GET /api/figure/<course>/<file>.svg?theme=dark` | a figure, redrawn for a dark page |
| `GET /api/course-file/<path>` | a file of a course's code, or `{ files }` for a folder |
| `GET /api/content` | which sources are on this machine, which are being fetched (`progress`), whose work they are, and `missing`: links in `content/links.yaml` to things that no longer exist |
| `POST /api/content/refresh` | fetches what is missing and brings our own copies up to date |

The event `content` says that something changed: no data after a source has changed, `{ source, progress }` while one is fetched, `{ source, error }` when that failed.

For other modules, `app.use<Content>("content")` is the same library: `doc`, `question`, `units`, `cell`, `solution`, `known()` (every document with its title and topics), `sections(ref)` (its text by heading, for search) and `prepare(...)`.

`node server/modules/content/audit.ts` renders everything there is and lists what is wrong with it.
