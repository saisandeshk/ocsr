# Setting up and looking after ocsr

Two computers take part. The **machine** is the Linux computer where ocsr runs and your work is. The **laptop** is what you sit at. They can be [the same one](MOVING.md#only-the-laptop).

## On the machine

```sh
git clone https://github.com/saisandeshk/ocsr ~/ocsr-code
~/ocsr-code/ocsr
```

The folder can be anywhere except `~/ocsr`, which is where your work goes.

It fetches Node if there is no version 24, installs and builds the app, starts it as a service and prints what to paste on the laptop. Run it again whenever you like: it does only what is missing, and otherwise tells you how things are. After the first time the command is `ocsr`.

You need `git`, `curl`, `tar` and an SSH server. For C and C++, install a compiler and a debugger too. On Ubuntu or Debian that is:

```sh
sudo apt install git curl openssh-server build-essential gdb manpages-dev
```

Python, Rust, Go, Zig and the language servers are fetched when they are first needed, unless the machine has them already. `ocsr doctor` lists it all.

**Starting by itself.** The service starts when you log in. To have it start with the machine and go on after you log out, run `loginctl enable-linger` once. Without systemd ocsr runs in the background until the machine restarts, and opening it from the laptop starts it again.

## On the laptop

Paste the line that `ocsr` printed. It looks like one of these, with your own address in it:

```powershell
$ocsr='you@machine'; irm https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.ps1 | iex
```

```sh
curl -fsSL https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.sh | bash -s add you@machine
```

It never needs an administrator, with one exception: if Windows has no SSH yet, Windows asks whether it may add it. You type your password for the machine at most once, because the laptop then gets a key of its own. That key can open the tunnel to your machine and nothing else.

Pasting the line again repairs a broken setup and changes nothing else.

**If the laptop cannot get the script from GitHub,** take it from the machine. Use the folder you cloned into:

```powershell
$ocsr='you@machine'; (ssh you@machine cat ocsr-code/laptop/ocsr.ps1) -join "`n" | iex
```

```sh
ssh you@machine cat ocsr-code/laptop/ocsr.sh | bash -s add you@machine
```

### The window

ocsr opens in a window of its own, in the first of these it finds: Brave, Edge, Chromium on Windows; Brave, Chromium, Edge on Linux. The window has its own profile, apart from the browser you use every day, and it comes with the helper, the small extension that lets any website stand beside your code. Sign in to a site there once and it remembers you.

- **To keep it on the taskbar,** pin the ocsr icon from the Start menu, not the open window. The icon also opens the tunnel.
- **To use your everyday browser instead,** with the sign-ins it already has, run `ocsr browser everyday` and follow its three steps. You load the helper by hand once.
- **Google Chrome** does not let a program load an extension, so it always needs those three steps. The same goes for a browser that Linux installed as a Snap, which cannot read the helper's folder at all: install Brave or Chromium another way.

### Commands on the laptop

| Command | |
| --- | --- |
| `ocsr` | open the desk, as the icon does |
| `ocsr status` | which machine, and whether the tunnel is up |
| `ocsr stop` | close the tunnel |
| `ocsr use` | list your machines; with a name, switch to that one |
| `ocsr add you@machine` | add another machine |
| `ocsr forget NAME` | drop one, and take this laptop's key off it |
| `ocsr browser` | which browser; `brave`, `edge`, `chromium`, `chrome`, a path, `everyday` or `own` changes it |
| `ocsr uninstall` | take ocsr off this laptop |

## Commands on the machine

| Command | |
| --- | --- |
| `ocsr` | set everything up, or say how it is |
| `ocsr laptop` | the line to paste on another laptop |
| `ocsr laptop remove NAME` | lock a laptop out |
| `ocsr key new` | a new key for the desk, if the old one got out |
| `ocsr update` | get the new version. If it does not work here, the old one stays |
| `ocsr backup [FILE]` | all of `~/ocsr` as one file, also while you are working |
| `ocsr restore FILE` | put a backup in place. What was there is kept beside it |
| `ocsr status`, `logs`, `down`, `up`, `restart` | look after the service |
| `ocsr doctor` | check everything, and say how to get what is missing |
| `ocsr get valgrind` | a program or a library for you alone, without `sudo` (Debian and Ubuntu) |
| `ocsr uninstall` | remove it. Your work stays in `~/ocsr` |

Most of this is also in the app, under **Settings, This desk**: the version and what is new in it, a backup, the line for another laptop, the disk, the courses and the tools.

## Settings

The look, the editor and the keys are in the app's settings. What belongs to the machine is in `~/ocsr/config.json`. After changing it, run `ocsr restart`.

| Setting | What it is | At first |
| --- | --- | --- |
| `port` | the port on the machine. Laptops follow a change by themselves | `4747`, or the next free one |
| `key` | the key that opens the desk. Change it with `ocsr key new` | made at random |
| `name` | what to call this machine | its host name |
| `address` | how laptops reach it, such as `"you@machine.example.org:2222"` | the address your SSH came in on |
| `books` | folders whose PDFs appear in the library, such as `["~/Books"]`. Also in the library itself | none |
| `sources` | where the courses come from, one by one | see [other courses](MOVING.md#other-courses) |
| `ask` | a program of your own that [answers questions](MOVING.md#someone-else-who-answers) | none |
| `fetch` | `"later"` fetches nothing by itself: the helpers for C and Python, about 70 MB, when you open such a file, and lessons that are not on this machine when you ask for them under **Settings, This desk** | right after the first start |

A complete one:

```json
{
  "port": 4747,
  "key": "leave this as it is",
  "name": "tower",
  "address": "you@tower.example.org",
  "books": ["~/Books"],
  "sources": { "courses": { "path": "~/code/learn" } }
}
```

How C and C++ are formatted is in `~/ocsr/.clang-format`, once you have opened such a file.

## What is where

| On the machine | |
| --- | --- |
| `~/ocsr/workspaces/` | your workspaces, as plain folders. The notes of each are its `notes.md` |
| `~/ocsr/library/` | PDFs you added. Folders named in `books` are read where they are |
| `~/ocsr/desk.db` | progress, reviews, marks and preferences (SQLite) |
| `~/ocsr/history.db` | earlier versions of your files, and the ones you deleted (SQLite) |
| `~/ocsr/snippets.yaml` | your snippets for the editor, once you have edited them |
| `~/ocsr/config.json` | the settings above |
| `~/ocsr/trash/` | workspaces and books you deleted, until you empty it under **This desk** |
| `~/.cache/ocsr/` | Node, compilers, language servers, courses, indexes, the log. It can all be deleted. Python packages you added from the app are here too, and have to be added again |
| `~/.config/systemd/user/ocsr.service` | the service, written by `ocsr` |
| `~/.local/bin/ocsr` | the command, a link into the repository |
| `~/.ssh/authorized_keys` | one line for each laptop, ending in `ocsr@` and its name |

| On the laptop | |
| --- | --- |
| `%LOCALAPPDATA%\ocsr` or `~/.local/share/ocsr` | everything: the script, the helper, its key, the window's profile |
| Start menu and desktop, or the applications menu | the icon |

## When something does not work

Whatever is wrong, `ocsr status` on the laptop and `ocsr doctor` on the machine say it in a sentence, with what to do.

| What you see | What it is |
| --- | --- |
| Red text with `503` or `504` right after pasting the line | GitHub could not send the script just then. Paste the line again. |
| "… does not answer. Is the VPN connected, and the machine on?" | The laptop cannot reach the machine. The window tries again by itself, so you can leave it open. |
| "… does not accept this laptop's key any more" | The laptop was removed, or the machine's `authorized_keys` was replaced. Paste the line again. |
| "… is not the machine it was before" | The machine was reinstalled, or it really is another one. If you know why, run the `ssh-keygen -R` command it shows. |
| "ocsr is not running on …" | Someone stopped it. Open the desk again to start it. |
| The paste line has the wrong address | Set `address` in `~/ocsr/config.json`. |
| The machine's port belongs to another program | Set another `port`, then run `ocsr`. |
| Websites open in a tab of their own, not beside your code | The helper is not in this window. Open ocsr from its icon. In your everyday browser, load the helper again. |
| A compiler you installed is not found | Run `ocsr restart` in a terminal where it works. The service then takes over that terminal's `PATH`. |
| An update failed | You still have the version you had. `ocsr logs` says what went wrong. |

## Who can get in

- The desk listens on `127.0.0.1` only. From another computer the way in is SSH.
- Each laptop has a key of its own on the machine, limited to opening the tunnel (`restrict,port-forwarding`). It cannot start a shell.
- The desk asks for its own key as well, on every request. Other people with an account on the machine can reach the port, but not get past that.
- What your own programs serve on the machine (`localhost:8080`) reaches your laptop through the desk, behind the same two keys. No port is opened for it.
- Someone with both keys can run programs as you. If a laptop is lost, run `ocsr laptop remove NAME` and `ocsr key new` on the machine.
