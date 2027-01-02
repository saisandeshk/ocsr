# ocsr

A learning desk for one person. On the left is whatever you are learning from: a lesson, a video, any website, a PDF, an exercise. On the right is a real IDE, with real files, compilers and debuggers. It runs on a Linux machine of yours, and you open it from your laptop like an app.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/paper-dark.png" />
  <img alt="A paper about grouped-query attention on the left. The pointer rests on the words Figure 2, and a card shows that figure with its caption. On the right the same idea as a class in PyTorch: at the end of every line stands the shape of what it made, from (4, 16, 512) to (4, 8, 16, 64) and back." src="docs/images/paper-light.png" />
</picture>

<sub>The paper is <a href="https://arxiv.org/abs/2305.13245">GQA</a> by Ainslie et al. (CC BY 4.0).</sub>

## Learn from anything

- **Everything opens in place.** Paste a link and it stands beside your code, with your own sign-ins. ocsr remembers where you were: the second in a video, the page of a book, the line of a lesson.
- **Several things at once.** Paste a whole list of links, and each gets a tab in one workspace, with notes and code of its own. Two of them can be seen beside each other (`Alt+4`): a video beside a lesson, a blog beside an exercise.
- **Any course becomes a route.** Open the page of a course with a schedule, a book on the web with its contents, or paste a playlist, and choose **Follow**. The desk shows the weeks and lectures it has found, with their videos, slides, readings and assignments. When the recordings are in a playlist, each goes to its lecture, and a playlist that you find later is added in the same way. Leave out what you do not want, and from then on you see how far you are and what comes next. A lecture that a page only has as a film, as at MIT OpenCourseWare, plays in the desk's own player. A route can also be put together by hand, from whatever you have open.
- **So does a book.** Any PDF of your library can be followed, chapter by chapter. The desk knows from its contents where every section begins, sees which one you are reading, ticks off what you have read, and opens the next one where it begins.
- **A lecture is more than a film.** Beside it stand what is said, line by line, its chapters, also where the lecturer has made none, and the links of its description: the notebook, the repository, the slides. A note remembers its second. `Ctrl+K` looks through what was said in every video you have watched.
- **In a paper, what a sentence points to comes to you.** Rest the pointer on `[2]`, and a card says which paper that is and where else it is cited; one click opens it beside this one. "Figure 2", "Table 1" or "Eq. (3)" show the thing itself, and a figure can stay in view while you read on. PDFs are dark when the desk is, pictures and all.
- **Any repository shows you around.** Paste its address and choose **Show me around** (`Alt+Shift+G`). The desk fetches the code and leads you through it, from where it starts to what comes out. Each stop marks its lines in the editor and says what they do and why they are written like that; rest the pointer on a name in the text, and it lights up in the code. Or ask for one thing, "how the cache is shared between requests", and the walk goes there. At the end it can quiz you, or make an exercise of what you have seen: after a walk through the kernel xv6 it asked for a small log that survives a power cut. It works for nanoGPT and for vLLM with its 8,600 files, for a single long file, and for code of your own from last year.
- **Ask about what is in front of you.** A passage, your code, a moment in a lecture, a test that fails. **Draw it** turns the answer into a picture, in the colours of the page, that can go into your notes.
- **Files come to the code, not to your laptop.** Click a course's `handout.tar` or a dataset and it lands in your workspace, unpacked. On GitHub, one button brings a repository, a folder or a file. What a site gives only to its members comes with your own sign-in. Point at code on any page and it goes to the editor, or to a terminal when it is something to type. (Ctrl+click on a file still saves it to the laptop.)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/course-dark.png" />
  <img alt="Stanford's course CS336 as a route of ten weeks. The first week is done, and in the second one lecture is ticked off. The next one, Attention alternatives and mixture of experts, stands on the button that opens it, with its recording and its slides below." src="docs/images/course-light.png" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/walk-dark.png" />
  <img alt="The seventh of eight stops on a walk through nanoGPT, from the data to the loss. On the left it is explained how each position looks back at earlier ones, with a question to think about. On the right the lines of the attention are marked in model.py, and softmax, on which the pointer rests in the text, is lit up in the code." src="docs/images/walk-light.png" />
</picture>

<sub>The program is <a href="https://github.com/karpathy/nanoGPT">nanoGPT</a> by Andrej Karpathy (MIT).</sub>

## Know whether you have understood it

What you bring along yourself is worked with like a lesson that was written for this desk. Whatever asks, answers or draws thinks with the `claude` command on your machine, or with a model of your own. It is off until you choose one, and all the rest works without it. Whoever has several accounts, `claude` and `claude-work`, goes on with the other in one press when the first has reached its limit.

- **Quiz me** (`Alt+Shift+Q`). Three questions about the chapter you have just heard, the section you have just read, or all of it. You answer in your own words, and it says what was right, what is missing, and where that is explained: one click leads back to the second or the paragraph. What you missed comes back in your reviews.
- **Give me an exercise** (`Alt+P`). A small task made from what is in front of you, in Python or C, with a starting point and tests. The tests have been tried on a solution before you see them, and on the empty start, where they have to fail. After it comes the same, one step harder.
- **Stay beside me.** After every check, one sentence about where to look, as somebody would say it who sits next to you. For exercises you get a hint and never the solution.
- **Problems that say what is wrong.** Every example of an algorithm problem is drawn, with the answer marked in it: cells, trees, linked lists, grids, graphs. When your answer is wrong, the check shows the smallest input on which it goes wrong, drawn as well, with a door to watch exactly that one run. When it is right, you see how its time grows beside that of the reference, and which line it goes into. What is worth knowing in a month comes back in your reviews.
- **A lesson ends with its problems.** They train what it teaches, the first ones first; each says in which lesson its idea is taught, and one leads to the next. Outside of the algorithms all of them were written anew for this desk, more than a thousand, from Python's names, tables and plots to attention, diffusion, agents and serving: one idea each, a page that fits on a screen, an example that really runs, and tests that catch the mistakes people make.
- **Labs that belong to a course.** A lesson that ends in a lab has a door to it: the task on the left, its files in the editor, and Check (`Alt+T`) runs the open tests in a blink and leads from a failing one to your line. Submit (`Alt+Y`) lets the hidden tests look as well, or the score on data you have not seen, and what it may cost. The page says from the beginning what counts, and after each try what is still missing. The solution opens when it is passed. In the terminal beside it `lab` does the same.
- **Today.** The front page says what there is to do now: what you are about to forget, the next lesson, a lab or a problem that goes with it, and three questions about it. `Alt+G` leads from each to the next. There is no plan to make and nothing to catch up on.
- **All practice in one place** (`Alt+P` on the front page). Every problem, project and mistake, found by a word, at its station or by how hard it is. What you have begun waits at the top, and **Surprise me** picks one for you.
- **Find the mistake.** Some 2,000 programs that somebody else has written, each with one mistake in it. Read them, watch them run, find it and mend it, as with any program that does not work.
- **Courses from beginning to end** (`Alt+U`). Every course that comes with the desk has a page with its parts, what each lesson is about and how far you are. It stays beside you while you read. The same lessons stand at the stations of the map, and what you read in one place counts in the other.
- **A map of computer science** with lessons, exercises and tests for its topics, notes that lead back to where you took them, and short reviews of what you are about to forget. What you solved comes back too, weeks later, from the empty starter.
- **Routes, for the question "and what do I do now?"** Seven ways through the map, put together by hand, with a few steps each, and something you have made at the end of every stage. A step says what to do and what to look out for, takes only the stretch of a lesson that you need, and is done when its tests pass. The first route is for whoever does not know yet where to go: one book, and six small programs for it, each from another corner of the field.
- **It knows every other way too.** Choose where you want to get, told as what you will be able to do there, and mark what you know already. The desk plans the stations in between, and the front page always shows the next one. **Your days** lists what you read, solved, watched and wrote, and leads back to each.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/route-dark.png" />
  <img alt="The second stage of the first route. On the left its stages along a line, in the middle what to do now and the page of the exercise, on the right a program in C that counts letters. The time machine below it stands where the letter d has just been counted." src="docs/images/route-light.png" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/way-dark.png" />
  <img alt="The way to a goal as a line with nineteen stations, from discrete math over C, data structures and operating systems to Linux device drivers." src="docs/images/way-light.png" />
</picture>

## Write it in a real IDE

- **Programs run for real:** C, C++, assembly, Python, Rust, Go, Zig, Java, JavaScript, TypeScript, shell and SQL. There is completion and documentation, a debugger, a terminal, git, and a view of the assembly your compiler made. A slip is said once, as what you meant, with the fix one key away: for `if (n = 3)` it says "To compare, write ==".
- **torch, numpy and whatever else you import** are known as in a big IDE. Type `torch.` and the names are there with the dot, those that people use most at the top, and beside them what the library says about each, with its formulas set. `DataLoader` brings its own import line, `np.` works before numpy is imported, and a call explains the parameter that comes next. A network that you call asks for what your own `forward` takes. Whatever package it is, the names that its own documentation uses most come first. Paste a program that has none of its imports, and `Alt+Shift+O` writes all of them. What a network returns is known as well, though torch itself does not say it: `out = net(x)` is a tensor with all its names, and `net(x, 3)` is marked before you run it. ocsr finds the Python that has what your program needs, also one that you made with conda; what is missing comes with one click.
- **Every line says what it made.** Run a program with arrays, and at the end of each line stands the shape: `q, k, v = self.att(h).chunk(3, dim=-1)` made each `(32, 16, 32)`, and `net = Net()` has 7,003 parameters. A program that stops tells which shapes met on that line. A check says them for the test that fails, and cells of a notebook have them as well.
- **What a program prints is a curve.** As soon as it says "step 10 loss 2.31" a few times, the loss is drawn beside it, live, with the last run behind it. Every run says what you changed for it, "lr 3e-3 → 1e-2", and how it ended. Nothing has to be imported or set up, and it works in any language.
- **Notebooks are at home here.** An `.ipynb` opens in the editor with its results and runs cell by cell, and so does a Python file with `# %%` lines. The editor knows what your names are at that moment: the columns of a table, the keys of a dictionary, the shape of a tensor. Paste a link to one on GitHub, Colab or Kaggle and it reads like a lesson. Press Run on a cell, and your own copy opens beside it and runs up to there; the packages it asks for are installed on the way.
- **The time machine** records a C, C++, Rust, Zig or Python program. Go back and forth through every line it ran and watch its memory as a picture.
- **What does every line cost?** `Ctrl+Alt+Enter` counts the instructions, the cache misses and the wrong guesses of a compiled program and writes them beside the code, and for Python how often each line ran and how long. A sentence says why: "While `k` moves, `b[k][j]` goes from row to row: each step jumps over a whole row". Change the code, count again, and see what it has saved.
- **What does it ask of the kernel?** `Alt+Shift+Enter` shows every system call while the program runs, in words and with its line: "Made a pipe: reads from 3, writes to 4", "Waited 1.2 ms for `ls`: it ended with 0". Each process has a lane, so a shell, a server or a deadlock can be seen at work. A reader that waits for ever is told who still holds the other end.
- **Your own web server opens there too.** Run it, and its page stands beside its code, WebSockets and all. `localhost:8080` means the machine where your programs run, wherever you are.
- **No administrator needed.** On Debian and Ubuntu, a library or a program that the machine lacks is one click away, for you alone: `readline`, `valgrind`, Java, 32-bit C, QEMU with a RISC-V compiler. Click a course's `sudo apt install …` line and the desk gets the same without `sudo`. In a terminal it is `ocsr get valgrind`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/train-dark.png" />
  <img alt="An exercise about building a GPT, beside a program that trains a small one. Each of its lines says the shape of what it made. Under it the printed losses, and beside them their curves over 800 steps, the last run in gray behind them. A list says what was changed for each run: dim 64 to 128, lr 1e-3 to 3e-3." src="docs/images/train-light.png" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/torch-dark.png" />
  <img alt="A small network in PyTorch. Behind the last word, torch.optim.Ada, stands a list with Adam at the top, and beside it what Adam takes and its whole algorithm, set as in a paper." src="docs/images/torch-light.png" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/desk-dark.png" />
  <img alt="A lesson on linked structures beside a C program. Below the program, the time machine shows the list as boxes and arrows at step 40 of 62." src="docs/images/desk-light.png" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/kernel-dark.png" />
  <img alt="A C program that makes a pipeline of ls and wc by hand, and beside it every system call in words: a pipe is made, two children are started, each closes the ends it does not need, one becomes ls and the other wc." src="docs/images/kernel-light.png" />
</picture>

## Set it up

**1. On the Linux machine**

```sh
git clone https://github.com/saisandeshk/ocsr ~/ocsr-code
~/ocsr-code/ocsr
```

**2. On your laptop,** paste the one line it prints, in PowerShell on Windows or in a terminal on Linux. It installs the ocsr app and opens it. The app asks once for your password on the machine, and the desk is there.

That is all. The machine needs `git`, `curl` and an SSH server, and `gcc` to run C. ocsr fetches the helpers for C and Python right after its first start, and the rest when it is first needed. `ocsr doctor` says what is missing and how to get it. Sitting in front of the Linux machine itself? Then step 2 is `ocsr icon`.

[docs/SETUP.md](docs/SETUP.md) has the details: settings, what goes where, what to do when something does not work, and the way for a laptop that refuses the app.

## Every day

Click the icon. The app opens the way to your machine, and closes it again when you close the window. It keeps itself up to date.

| Keys | |
| --- | --- |
| `Ctrl+K` | search everything, or paste a link |
| `Ctrl+Enter` | run the file, or the cell you are in |
| `Shift+Enter` | run the cell and go to the next |
| `Ctrl+Shift+Enter` | record it for the time machine |
| `Ctrl+Alt+Enter` | count what each line costs |
| `Alt+Shift+Enter` | watch what it asks of the kernel |
| `F5` | debug it |
| `Alt+T` | check it against the tests |
| `Alt+Q` | ask about what is in front of you |
| `Alt+Shift+Q` | be asked about it |
| `Alt+Shift+G` | be shown around in the code |
| `Alt+P` | an exercise made from it; on the front page, all there is to practise |
| `Alt+G` | on to the next lesson, problem, step or mistake |
| `Alt+U` | the courses |
| `Alt+Shift+O` | put the imports in order: add what is missing, take out what nobody uses |
| `Ctrl+Shift+G` | commit what changed, push it, settle a conflict |
| `Ctrl+Shift+V` | a Markdown file as a page, or its text |
| `Alt+1` `Alt+2` `Alt+3` | the page, both, the code |
| `Alt+4` | two sources beside each other, or one |
| `Ctrl+Shift+N` | notes |
| `F1` | every command, with its keys |
| `Alt+Shift+L` | have the page read aloud |
| hold `Alt` | every button shows its key; on the front page, `Alt` and a number opens a line |

When there is a new version, an **Update** button appears on the front page. The new version is built and tried beside the one you are using, and if it does not work here you keep the one you had.

## Where things are

| Place | What it holds |
| --- | --- |
| `~/ocsr` | everything of yours: workspaces, books, notes, progress and `config.json`, the settings |
| `~/.cache/ocsr` | what ocsr fetched or built. You can delete it; it comes back |
| `~/ocsr-code` | this repository |

Workspaces are plain folders, so any other program can work on them too. `ocsr backup` puts all of `~/ocsr` in one file, and so does **Settings, This desk, Back up**.

You are not tied to any of it: another machine, two machines, no second machine, another browser, port, compiler or course are each a step or two in [docs/MOVING.md](docs/MOVING.md).

## Who can get in

The desk listens only on the machine itself. The way in is SSH, with a key that can open this tunnel and nothing else, and the desk itself asks for a second key, which your laptop was given. Whoever has both can run programs as you. A backup contains the second one, so keep it private. On a machine that you share, the app goes through a socket in your own folder, so nobody else there can pose as your desk.

## Working on it

```sh
npm run build && npm run check && npm test
npm run format   # before a commit
```

Start with [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DESIGN.md](docs/DESIGN.md).

## Credits

ocsr stands on the work of others. The exercises come from [OSER](https://oser.cc/) by Gabriel Sampson and contributors (CC BY 4.0) and the problems from [TrenTorch](https://github.com/TrenTorch/TrenTorch) by its contributors (Apache-2.0). The editor is [Monaco](https://microsoft.github.io/monaco-editor/), the terminal [xterm.js](https://xtermjs.org/), books open with [PDF.js](https://mozilla.github.io/pdf.js/), websites turn dark with [Dark Reader](https://darkreader.org/), and the app on the laptop is made with [Electron](https://www.electronjs.org/). [NOTICE.md](NOTICE.md) names everyone, with their licences.

ocsr itself is under the [MIT licence](LICENSE).
