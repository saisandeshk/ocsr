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

Python, Rust, Go, Zig and the language servers are fetched when they are first needed, unless the machine has them already. `ocsr doctor` lists it all. The first Python file you open lets the desk get to know your packages, which takes a few seconds once; the line below the editor says so while it lasts.

**Starting by itself.** The service starts when you log in. To have it start with the machine and go on after you log out, run `loginctl enable-linger` once. The service, with every program that you start in it, may take four fifths of the machine's memory. When one goes beyond, that program is ended, and nothing else on the machine. Without systemd ocsr runs in the background until the machine restarts, and opening it from the laptop starts it again.

## On the laptop

Paste the line that `ocsr` printed. It looks like one of these, with your own address in it. The first is for PowerShell on Windows, the second for a terminal on Linux:

```powershell
$ocsr='you@machine'; irm https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.ps1 | iex
```

```sh
curl -fsSL https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.sh | bash -s add you@machine
```

It fetches the app, about 100 MB, and opens it. The app asks once for your password on the machine, in its own window. From then on the laptop has a key of its own, which can open the way to your desk and nothing else, and all you need is the ocsr icon.

**Without the line, on Windows:** download [ocsr-setup.exe](https://github.com/saisandeshk/ocsr/releases/latest/download/ocsr-setup.exe) and open it. ([This one](https://github.com/saisandeshk/ocsr/releases/latest/download/ocsr-setup-arm64.exe) is for a laptop with an ARM processor.) Windows warns about a program from a publisher it does not know: choose **More info**, then **Run anyway**. The app then asks for the address of your machine, such as `you@machine`.

**On Windows** the app is installed for you alone, without an administrator. **On Linux** it is one file with an entry in the menu. Ubuntu and some others let a program shut websites in only when it is installed for everyone. There it is a package, and `sudo` asks for your password on the laptop.

### With nothing installed

A browser and the `ssh` that every laptop has are enough, too. `ocsr laptop` prints this line with your own address in it, for PowerShell and for any terminal:

```sh
ssh -t -L 4747:127.0.0.1:4747 you@machine "~/.local/bin/ocsr tab"
```

It opens the way to the machine and says which address to open in your browser. The way stays open for as long as that window does. Your browser remembers the key, so after the first time `http://127.0.0.1:4747` is enough. Brave, Edge and Chrome can make a window of its own out of it: **Install ocsr** in the browser's menu.

It is the same desk, with the same files, notes and progress. Two things are missing: many websites refuse to be shown inside another page, so they open in a tab of their own and not beside your code, and in a tab the browser keeps a few keys for itself, such as `Ctrl+W`.

### Afterwards

- **It keeps itself up to date.** A new version is fetched while you work and put in place when you close the app. Only the Linux package cannot do that: under **Settings, This app** it says when there is a new version, and you paste the line again. If your desk is too old for a new app, the app says so and brings it up to date when you press the button.
- **Sign in to a site once** and the app remembers you. Its sign-ins are apart from those of your browser.
- **Your machines** are under **Settings, This app**. There you add another, switch between them, or forget one.
- **Nothing runs while it is closed.**

### Taking it off

On Windows: **Settings, Apps, Installed apps, ocsr, Uninstall**. That takes the app and everything it kept on the laptop.

On Linux, where it is one file:

```sh
rm -r ~/.local/share/ocsr ~/.local/share/applications/ocsr.desktop
```

and where it is a package:

```sh
sudo apt remove ocsr
rm -r ~/.local/share/ocsr
```

Your work is on the machine and stays there. `ocsr laptop remove NAME` on the machine takes the laptop's key off it.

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
| `~/.cache/ocsr/` | Node, compilers, language servers, courses, indexes, the log. It can all be deleted. What was built for a workspace goes by itself when the workspace is gone, or after a month without use. Python packages you added from the app are here too, and have to be added again |
| `~/.config/systemd/user/ocsr.service` | the service, written by `ocsr` |
| `~/.local/bin/ocsr` | the command, a link into the repository |
| `~/.ssh/authorized_keys` | one line for each laptop, ending in `ocsr@` and its name |

| On the laptop | |
| --- | --- |
| `%LOCALAPPDATA%\Programs\ocsr`, `~/.local/share/ocsr/ocsr.AppImage` or `/opt/ocsr` | the app |
| `%LOCALAPPDATA%\ocsr` or `~/.local/share/ocsr` | what it keeps: your machines, the laptop's key, the sign-ins of websites |
| Start menu and desktop, or the applications menu | the icon |

## When something does not work

Whatever is wrong, the app says it in its window and `ocsr doctor` on the machine says it in the terminal, in a sentence, with what to do.

| What you see | What it is |
| --- | --- |
| Red text with `503` or `504` right after pasting the line | GitHub could not send the script just then. Paste the line again. |
| "The app could not be installed", with a reason | Follow the reason, or paste the second line it shows: your desk then opens [in a browser](#in-a-browser-instead). |
| The icon does nothing, or Windows says the program was moved, right after you closed the app | A new version is being put in place. Try again after a few seconds. |
| "… does not answer. Is the VPN connected, and the machine on?" | The laptop cannot reach the machine. The app tries again by itself, so you can leave it open. |
| "… no longer lets this laptop in" | The laptop was removed, or the machine's `authorized_keys` was replaced. The app offers to get in again with your password. |
| "… is not the machine that this laptop knows" | The machine was reinstalled, or it really is another one. Go on only if you know why. |
| "Your desk is not running on …" | Someone stopped it. The app offers to start it. |
| The paste line has the wrong address | Set `address` in `~/ocsr/config.json`. |
| The machine's port belongs to another program | Set another `port`, then run `ocsr`. |
| Websites open in a tab of their own, not beside your code | You are in a browser without the helper. Open ocsr from its icon. |
| A compiler you installed is not found | Run `ocsr restart` in a terminal where it works. The service then takes over that terminal's `PATH`. |
| An update failed | You still have the version you had. `ocsr logs` says what went wrong. |

## In a browser instead

A laptop may refuse the app: Windows' Smart App Control stops every program it does not know, and so do the rules of some companies. Your desk then opens in a browser, in a window of its own. The line that could not install the app shows this one:

```powershell
$ocsr='you@machine'; irm https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/browser.ps1 | iex
```

```sh
curl -fsSL https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/browser.sh | bash -s add you@machine
```

It asks for your password in the terminal, and Windows may ask whether it may add its SSH. The window belongs to the first of these that is there: Brave, Edge or Chromium on Windows; Brave, Chromium or Edge on Linux. It has its own profile and the helper, the small extension that lets a website stand beside your code. Pin the icon from the Start menu, not the open window, because the icon also opens the way to your machine. Google Chrome and browsers that Linux installed as a Snap do not take the helper from a program: `ocsr browser everyday` shows how to load it by hand.

If the laptop cannot reach GitHub at all, take the script from the machine, from the folder you cloned into:

```powershell
$ocsr='you@machine'; (ssh you@machine cat ocsr-code/laptop/browser.ps1) -join "`n" | iex
```

```sh
ssh you@machine cat ocsr-code/laptop/browser.sh | bash -s add you@machine
```

This way there is an `ocsr` command on the laptop:

| Command | |
| --- | --- |
| `ocsr` | open the desk, as the icon does |
| `ocsr status` | which machine, and whether the way to it is open |
| `ocsr stop` | close it |
| `ocsr use` | list your machines; with a name, switch to that one |
| `ocsr add you@machine` | add another machine |
| `ocsr forget NAME` | drop one, and take this laptop's key off it |
| `ocsr browser` | which browser; `brave`, `edge`, `chromium`, `chrome`, a path, `everyday` or `own` changes it |
| `ocsr uninstall` | take ocsr off this laptop |

If the laptop takes the app later, paste the line [from above](#on-the-laptop) again. The app then takes the place of all this.

## Who can get in

- The desk listens on `127.0.0.1` only. From another computer the way in is SSH.
- Each laptop has a key of its own on the machine, limited to opening the tunnel (`restrict,port-forwarding`). It cannot start a shell.
- The desk asks for its own key as well, on every request. Other people with an account on the machine can reach the port, but not get past that.
- What your own programs serve on the machine (`localhost:8080`) reaches your laptop through the desk, behind the same two keys. No port is opened for it.
- A repository or an archive that you bring from the web is only read at first. Its build scripts, its macros and a Python that lies in it are not started until you have run something in that workspace yourself.
- Someone with both keys can run programs as you. If a laptop is lost, run `ocsr laptop remove NAME` and `ocsr key new` on the machine.
