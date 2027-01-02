# The work of others in ocsr

ocsr's own code is under the [MIT licence](LICENSE). It uses the following, each under its own terms. The packages keep their licence texts in `node_modules/<name>/`.

## What you learn from

This material is not part of this repository. ocsr reads it from your own folders, or fetches it from where its authors publish it, and shows whose it is beside it.

| Material | By | Licence |
| --- | --- | --- |
| [OSER](https://oser.cc/), the exercises | Gabriel Sampson and OSER contributors | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the curriculum, MIT for the code |
| [TrenTorch](https://github.com/TrenTorch/TrenTorch), the problems and the program that checks them | TrenTorch contributors | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) |

What ocsr changes: OSER's instructions and TrenTorch's problems are laid out as ocsr's own pages, and the tests run in ocsr instead of on their sites. The tests under `content/tests/oser/` were written for ocsr and follow OSER's exercises. The words are the authors' own. The problems in `content/problems/` are the exception: they are based on TrenTorch's problems of the same names and were written anew for ocsr, with their own pages, starters, tests and solutions, under the same license.

Websites, videos and books you open belong to their authors. ocsr shows them to you and passes them on to nobody.

## Copied into this repository

| What | From | Licence |
| --- | --- | --- |
| `helper/darkreader.js`, `helper/fixes.txt` | [Dark Reader](https://darkreader.org/), Dark Reader Ltd. and contributors | MIT |
| `server/modules/lsp/cppreference.txt`, names and addresses of the C and C++ reference | [cppreference-doc](https://github.com/PeterFeicht/cppreference-doc) by Povilas Kanapickas, made from [cppreference.com](https://en.cppreference.com/) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), and so is this file |
| `server/modules/content/fonts/instrument*.ttf`, the letters of the figures | made from [Instrument Sans](https://github.com/Instrument/instrument-sans) by the Instrument Sans Project Authors | [SIL OFL 1.1](server/modules/content/fonts/OFL.txt) |
| `server/modules/content/fonts/sans*.ttf`, as wide as Helvetica and Arial | made from [Liberation Sans](https://github.com/liberationfonts) by Google and Red Hat | [SIL OFL 1.1](server/modules/content/fonts/OFL.txt) |
| `server/modules/content/fonts/mono*.ttf` and `signs.ttf` | made from [DejaVu](https://dejavu-fonts.github.io/) Sans Mono and Sans, by Bitstream, Tavmjong Bah and the DejaVu contributors | [their own, free](server/modules/content/fonts/DEJAVU.txt) |

The book in `content/exercises/words/data/book.txt` is *Alice's Adventures in Wonderland* by Lewis Carroll, which is in the public domain. It follows the text of [Project Gutenberg](https://www.gutenberg.org/ebooks/11), in plain letters and without their frame.

## Built into the app

| What | By | Licence |
| --- | --- | --- |
| [Monaco Editor](https://github.com/microsoft/monaco-editor) | Microsoft | MIT |
| [monaco-vim](https://github.com/brijeshb42/monaco-vim) | Brijesh Bittu | MIT |
| [CodeMirror](https://codemirror.net/) and [Lezer](https://lezer.codemirror.net/) | Marijn Haverbeke and others | MIT |
| [xterm.js](https://xtermjs.org/) and its addons | The xterm.js authors | MIT |
| [PDF.js](https://mozilla.github.io/pdf.js/) | Mozilla and contributors | Apache-2.0 |
| [Svelte](https://svelte.dev/) | Svelte contributors | MIT |
| [Lucide](https://lucide.dev/), the icons | Lucide contributors; some by Cole Bemis (Feather, MIT) | ISC |
| [Inter](https://rsms.me/inter/), the typeface for reading | The Inter Project Authors | SIL OFL 1.1 |
| [JetBrains Mono](https://www.jetbrains.com/lp/mono/), the typeface for code | The JetBrains Mono Project Authors | SIL OFL 1.1 |
| [DOMPurify](https://github.com/cure53/DOMPurify) | Cure53 and contributors | Apache-2.0 or MPL-2.0 |
| [marked](https://marked.js.org/) | MarkedJS, Christopher Jeffrey | MIT |
| [jsdiff](https://github.com/kpdecker/jsdiff) | Kevin Decker | BSD-3-Clause |

## In the app on the laptop

| What | By | Licence |
| --- | --- | --- |
| [Electron](https://www.electronjs.org/), with Chromium and Node.js in it | OpenJS Foundation and Electron contributors; The Chromium Authors | MIT; Chromium's parts are named in `LICENSES.chromium.html` beside the app |
| [Ghostery's adblocker](https://github.com/ghostery/adblocker) and its parts, which keep advertising away | Ghostery, Rémi Berson and contributors | MPL-2.0 |
| [tldts](https://github.com/remusao/tldts) | Rémi Berson | MIT |

[electron-builder](https://www.electron.build/) packs it.

## Used by the server

| What | By | Licence |
| --- | --- | --- |
| [Shiki](https://shiki.style/), the colors of code | Pine Wu, Anthony Fu and contributors | MIT |
| [KaTeX](https://katex.org/), mathematics | Khan Academy and contributors | MIT |
| [markdown-it](https://github.com/markdown-it/markdown-it) | Vitaly Puzrin, Alex Kocharin | MIT |
| [PGlite](https://pglite.dev/), PostgreSQL for SQL files | Electric | Apache-2.0; PostgreSQL itself under the PostgreSQL licence |
| [ts-fsrs](https://github.com/open-spaced-repetition/ts-fsrs), when to review | Open Spaced Repetition | MIT |
| [node-pty](https://github.com/lydell/node-pty), the terminals | Microsoft, Simon Lydell | MIT |
| [ws](https://github.com/websockets/ws) | Einar Otto Stangvik and contributors | MIT |
| [yaml](https://eemeli.org/yaml/) | Eemeli Aro | ISC |

[Vite](https://vite.dev/) and [TypeScript](https://www.typescriptlang.org/) build and check it, and [Playwright](https://playwright.dev/) drives the tests.

## Fetched to your machine when first needed

ocsr is not a source for these: it downloads them from their publishers, checks them against `server/pins.ts` and runs them as programs of their own, under their own licences. Among them are [Node.js](https://nodejs.org/), clangd (LLVM), basedpyright, Ruff, uv, debugpy, rust-analyzer, Rust, Go, gopls, Zig, zls, TypeScript, ShellCheck, shfmt and bash-language-server, types for pandas ([pandas-stubs](https://github.com/pandas-dev/pandas-stubs), BSD-3-Clause) and for scikit-learn, scikit-image and SymPy ([python-type-stubs](https://github.com/microsoft/python-type-stubs), Microsoft, MIT), and Python with NumPy, SciPy, pandas, Matplotlib, scikit-learn and pytest.
