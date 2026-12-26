# Moving, switching and leaving

Nothing here is permanent. Your work is one folder, `~/ocsr`. Everything else can be fetched or built again, and each choice below can be changed on its own.

## To another machine

1. On the old machine, or in the app under **Settings, This desk, Back up**:

   ```sh
   ocsr backup
   ```

   It writes one file such as `ocsr-2026-12-25.tar.gz`. Copy it to the new machine. It contains the key to your desk, so do not leave it lying around.

2. On the new machine:

   ```sh
   git clone https://github.com/saisandeshk/ocsr ~/ocsr-code
   ~/ocsr-code/ocsr restore ocsr-2026-12-25.tar.gz
   ```

3. In the app on your laptop, add the new machine under **Settings, This app**. The icon now opens that one.

When you are satisfied, forget the old one in the same place and run `ocsr uninstall` on it. That leaves `~/ocsr` there for you to delete.

Some courses come from private repositories. For those the new machine has to be signed in to GitHub (`gh auth login`), or you copy the folder over and [name it in the settings](#other-courses).

Two things do not travel by themselves. Books in folders of your own (`books` in the settings) are not inside `~/ocsr`, so copy those too. And if you had set `address` in `~/ocsr/config.json`, it still names the old machine: correct it before you add the machine.

Copying `~/ocsr` yourself works as well. Stop the desk first with `ocsr down`, so that its databases are whole.

## Two machines

Add the second in the app, under **Settings, This app**. There you also switch between them; the icon opens the one you used last.

The machines know nothing of each other: each has its own workspaces and progress. If two have the same host name, give one a `name` in its settings before you add it.

## Only the laptop

You do not need a second computer.

- **Linux:** set ocsr up on the laptop, then run `ocsr icon`.
- **Windows:** set it up inside WSL. `ocsr` notices where it is and prints a line for PowerShell on the same computer. Windows then starts WSL and the desk when you click the icon.

Here the desk opens in a window of your browser and not in the app, which is made for a machine somewhere else.

Your work moves in both directions with a backup, as above.

## Another port

Change `port` in `~/ocsr/config.json` and run `ocsr restart`. Laptops find the new one by themselves. The port on the laptop is a different one and needs no attention: if it is taken, ocsr uses the next.

## Another browser

This is for a laptop where the desk opens [in a browser](SETUP.md#in-a-browser-instead) and not in the app.

```sh
ocsr browser                   # what it uses now
ocsr browser edge              # or brave, chromium, chrome, auto
ocsr browser "C:\path\to.exe"  # any other that is built on Chromium
ocsr browser everyday          # tabs in the browser you use anyway
ocsr browser own               # a window of its own again
```

The sign-ins of the window belong to the browser that made them, so after a switch you sign in again. The browser has to be built on Chromium, because the helper is made for it: without the helper, many websites open in a tab of their own and not beside your code.

## Other courses

What ocsr teaches comes from five repositories:

| Name in the settings | Repository | What it gives |
| --- | --- | --- |
| `roadmap` | `saisandeshk/cs-roadmap` | the map, its topics and what to read |
| `courses` | `saisandeshk/learn` | lessons |
| `oser` | `sampsn/oser` | exercises |
| `trentorch` | `TrenTorch/TrenTorch`, branch `TrenTorch-Web-Dev` | problems |
| `atlas` | `saisandeshk/ai-atlas` | self-tests |

Each one can be replaced by a folder of yours, a fork or a branch:

```json
"sources": {
  "courses": { "path": "~/code/learn" },
  "oser": { "repo": "you/oser", "ref": "my-branch" }
}
```

With a `path`, ocsr reads your folder and changes nothing in it, and what you edit there shows up in the app. Without one it fetches the parts it needs. **Settings, This desk, Fetch the newest** brings those up to date.

## Someone else who answers

**Ask**, the questions about what you read and the exercises that are made for you are off until you choose who does it: the desk asks the first time you want one of them, and **Settings, Asking** changes it. The choices are the `claude` commands on the machine, each with the plan it is signed in to. When there is none yet, `curl -fsSL https://claude.ai/install.sh | bash` brings it, and `claude` signs you in. Any other program can take their place, also one that runs on the machine itself. Name it in `~/ocsr/config.json` and choose it in the settings:

```json
"ask": { "command": "ollama run qwen3" }
```

It gets the question as plain text, with what you see around it, and writes the answer as Markdown.

## Another compiler

The desk uses the compilers a terminal would. Open one on the machine, make sure `gcc --version`, or whatever you are changing, says what you want, and run `ocsr restart` there. The service takes over that `PATH`, and **Settings, This desk** shows what it found.

- **Python:** a `.venv` in a workspace is used for the programs in it. Without one, ocsr takes the first that has what a program imports, also one that you made with conda, virtualenv or pyenv. The line below the editor says which that is; click it to choose another for the whole workspace. What is missing goes into that `.venv`, or into the one you chose; otherwise into an environment of the desk's own, never into another of yours.
- **Rust, Go and Zig:** the machine's own come first. Only without one does ocsr fetch its own.

## Another language server

If the machine has a recent enough `clangd`, `rust-analyzer`, `gopls`, `zls`, `ruff` or `shellcheck` on its `PATH`, ocsr uses that. Otherwise it fetches the version named in `server/pins.ts`, with its address and checksum. To move to another version, change it there. What was fetched is in `~/.cache/ocsr/tools`.

## Leaving

[Take the app off the laptop](SETUP.md#taking-it-off), then run `ocsr uninstall` on the machine.

What stays is `~/ocsr`, and you can read it without ocsr: workspaces are plain folders, each with its notes in `notes.md`, books are PDFs, and `desk.db`, with your progress and marks, is a SQLite database.
