#!/usr/bin/env bash
# ocsr without the app (ocsr.sh), for a Linux laptop that refuses it: opens your desk in a window of your browser, and keeps the way
# to your machine open while it is there. It is set up with: curl -fsSL …/laptop/browser.sh | bash -s add you@machine
# After that this file, as ocsr.sh, and the helper come from the machine itself, so the two always fit. Windows has browser.ps1,
# which does the same in the same order: change them together.
#
# Everything is in ~/.local/share/ocsr:
#   settings          use=<machine>  browser=auto|brave|chromium|edge|chrome|/a/path  window=own|everyday
#   machines/<name>   to=you@host[:port] or here, port= and key= of its desk, local= the port on this laptop
#   key               opens nothing but these machines   helper/  the browser extension   profile/  the window's own browser profile
# `a && b || die` is meant as it reads here, and ~ in quotes is for the machine's shell, not this one.
# shellcheck disable=SC2015,SC2088
set -uo pipefail
umask 077

dir=${XDG_DATA_HOME:-$HOME/.local/share}/ocsr set=$dir/settings bin=$HOME/.local/bin/ocsr
menu=${XDG_DATA_HOME:-$HOME/.local/share}/applications/ocsr.desktop
at='' m='' to='' port='' key='' near='' host='' ssh=() browser=() kind='' tunnel=''

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then B=$'\e[1m' D=$'\e[2m' G=$'\e[32m' R=$'\e[31m' X=$'\e[0m'; else B='' D='' G='' R='' X=''; fi
line() { printf '  %s\n' "$@" | sed 's/ *$//'; }
row() { printf '  %s%-9s%s%s\n' "$D" "$1" "$X" "$2"; }
die() { # to the terminal, or as a notification when there is none (the icon)
  if [ ! -t 2 ] && [ "${1:-}" ] && [ "$(command -v notify-send)" ] && [ "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then notify-send -a ocsr ocsr "$*"; fi
  printf '\n  %s%s%s\n' "$R" "$1" "$X" >&2; shift; [ $# = 0 ] || printf '  %s\n' "$@" >&2; echo >&2; exit 1
}
me() { if [ "$(readlink -f "$(command -v ocsr || true)")" = "$dir/ocsr.sh" ]; then echo ocsr; else echo "$dir/ocsr.sh"; fi; }

get() { sed -n "s/^$2=//p" "$1" 2>/dev/null | head -n 1; }
put() { local f=$1 t=$1.$BASHPID; { grep -v "^$2=" "$f" 2>/dev/null; echo "$2=$3"; } >"$t" && mv "$t" "$f"; }
machine() { # the one in use
  at=$(get "$set" use) m=$dir/machines/$at; [ "$at" ] && [ -f "$m" ] || die "ocsr does not know your machine yet." "Run ./ocsr there, and paste the line it prints here."
  to=$(get "$m" to) port=$(get "$m" port) key=$(get "$m" key) near=$(get "$m" local); reach
}

# ── Reaching the machine ─────────────────────────────────────────────────────

reach() { # $to → how to call ssh
  local p=''; [[ $to =~ ^(([A-Za-z0-9_][^@[:space:]]*)@)?(\[([0-9a-fA-F:]+)\]|[A-Za-z0-9_][^:[:space:]]*)(:([0-9]+))?$ ]] || die "'$to' is not an address." "It looks like you@machine, or you@machine:2222 when SSH has another port."
  host=${BASH_REMATCH[1]}${BASH_REMATCH[4]:-${BASH_REMATCH[3]}} p=${BASH_REMATCH[6]}
  # Nothing in your own ssh settings may turn this into something else (a shared connection, a command of its own).
  ssh=(ssh -E "$dir/ssh.log" -i "$dir/key" -o ControlMaster=no -o ControlPath=none -o RemoteCommand=none -o RequestTTY=no -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=3 ${p:+-p "$p"})
}
quietly=(-o IdentitiesOnly=yes -o BatchMode=yes)
there() { # runs the machine's own ocsr, asking nothing
  if [ "$to" = here ]; then "$bin" "$@"; else : >"$dir/ssh.log"; "${ssh[@]}" "${quietly[@]}" -- "$host" "~/.local/bin/ocsr $*" </dev/null 2>>"$dir/ssh.log"; fi
}
why() { # what ssh said, as a sentence
  local h=${host#*@} log=$dir/${1:-ssh}.log; case $(cat "$log" 2>/dev/null) in
    *'IDENTIFICATION HAS CHANGED'*) echo "$h is not the machine it was before. If you reinstalled it, run: ssh-keygen -R $h" ;;
    *'Host key verification failed'*) echo "This laptop does not know $h yet. Connect once with ssh $host and say yes." ;;
    *'cannot listen to port'* | *'local forwarding'*) echo "Port $near is taken on this laptop." ;;
    *'Permission denied'*) echo "$h does not accept this laptop's key any more. Paste the line from ./ocsr laptop again." ;;
    *'Could not resolve'*) echo "This laptop cannot find $h. Is the VPN connected, and the name right?" ;;
    *refused*) echo "$h is there, but takes no SSH connections." ;;
    *'timed out'* | *'No route'* | *unreachable* | *'not responding'*) echo "$h does not answer. Is the VPN connected, and the machine on?" ;;
    *'.local/bin/ocsr: '*) echo "ocsr is not set up on $h. Log in there and run ./ocsr." ;;
    *) echo "The connection to $h was lost. $(grep . "$log" 2>/dev/null | tail -n 1)" ;;
  esac
}
learn() { # takes in what the machine said about its desk: name, port, key
  local said; said=$(sed -n '/^ocsr-laptop 1$/,$p' <<<"$1"); [ "$said" ] || return 1
  port=$(sed -n 's/^port //p' <<<"$said") key=$(sed -n 's/^key //p' <<<"$said") name=$(sed -n 's/^name //p' <<<"$said" | tr -cd 'A-Za-z0-9._-')
  [ "$port" ] && [ "$key" ] && [ "$name" ]
}
ask() { local said; said=$(there _hello "$@") && learn "$said" && put "$m" port "$port" && put "$m" key "$key" && if [ "$to" = here ]; then near=$port; fi && configure; }

# ── What the machine sent ────────────────────────────────────────────────────

unpack() { rm -rf "$dir/next" "$dir/next.new"; mkdir -p "$dir/next.new" && tar -xzf "$1" -C "$dir/next.new" 2>/dev/null && [ -s "$dir/next.new/version" ] && { cmp -s "$dir/next.new/version" "$dir/version" || mv "$dir/next.new" "$dir/next"; }; }
settle() { # puts it in place, but never under an open window: its page and its extension must be of one kind
  local f; [ -d "$dir/next" ] && ! window || return 0
  rm -rf "$dir/helper"; for f in helper helper-id ocsr.sh ocsr.png version; do rm -f "${dir:?}/$f" 2>/dev/null; [ ! -e "$dir/next/$f" ] || mv "$dir/next/$f" "$dir/$f"; done
  chmod 700 "$dir/ocsr.sh"; rm -rf "$dir/next"; configure
}
configure() { [ ! -d "$dir/helper" ] || [ ! "$key" ] || { printf '{ "origin": "http://127.0.0.1:%s", "key": "%s" }\n' "$near" "$key" >"$dir/config.new" && mv "$dir/config.new" "$dir/helper/config.json"; }; }
tell() { # how the tunnel is, for `status` and for the helper's page
  local t=${2:-}; echo "$1 $t" >"$dir/state"; [ ! -d "$dir/helper" ] || { printf '{ "state": "%s", "text": "%s" }\n' "$1" "${t//[\"\\]/}" >"$dir/status.new" && mv "$dir/status.new" "$dir/helper/status.json"; }
}
state() { cut -d' ' -f1 "$dir/state" 2>/dev/null; }

# ── The tunnel ───────────────────────────────────────────────────────────────

window() { local p; p=$(readlink "$dir/profile/SingletonLock" 2>/dev/null) && kill -0 "${p##*-}" 2>/dev/null; }
keeping() { ! (flock -n 8) 8>>"$dir/lock"; }
pick_port() { # the one this laptop used before, or the same as on the machine, or the next that is free
  local p; near=$(get "$m" local); for p in "${near:-$port}" {4748..4847}; do (exec 3<>"/dev/tcp/127.0.0.1/$p") 2>/dev/null || { near=$p; put "$m" local "$p"; configure; return; }; done; die "This laptop has no free port between 4748 and 4847."
}
check() { # asks the desk through the tunnel, with the version of the helper this laptop has: 0 it answers, 1 not yet, 2 nobody is there, 3 the tunnel is dead
  local code r have; have=$(cat "$dir/next/version" "$dir/version" 2>/dev/null | head -n 1)
  code=$(curl -s --noproxy '*' --speed-time 5 --speed-limit 1 -o "$dir/new.tgz" -w '%{http_code}' -K - "http://127.0.0.1:$near/api/system/laptop?have=$have" <<<"header = \"Authorization: Bearer $key\""); r=$?
  case $code in 200) unpack "$dir/new.tgz"; rm -f "$dir/new.tgz"; [ $r = 0 ] ;; 401) ask --still ;; 000) case $r in 7) return 1 ;; 28) return 3 ;; *) return 2 ;; esac ;; *) return 0 ;; esac
}
keep() { # one of these however many windows: holds the tunnel, and leaves when the last window has closed
  local pause=1 open_until=$((SECONDS + 90)) next now r was missing reason asked
  exec 9>"$dir/lock"; flock -n 9 || return 0; echo $$ >"$dir/keeper"; machine
  trap '[ -z "$tunnel" ] || kill "$tunnel" 2>/dev/null; tell off; [ "$(cat "$dir/keeper" 2>/dev/null)" != $$ ] || rm -f "$dir/keeper"' EXIT; trap 'exit 0' TERM INT HUP
  leftovers
  wanted() { [ "$(cat "$dir/keeper" 2>/dev/null)" = $$ ] || return 1; if [ "$(get "$set" window)" = everyday ] || window; then open_until=$((SECONDS + 10)); fi; [ $SECONDS -lt $open_until ]; }
  while wanted; do
    [ "$(state)" = down ] || tell connecting; : >"$dir/tunnel.log"
    "${ssh[@]}" -E "$dir/tunnel.log" "${quietly[@]}" -o ExitOnForwardFailure=yes -N -L "127.0.0.1:$near:127.0.0.1:$port" -- "$host" >/dev/null 2>&1 </dev/null 9>&- & tunnel=$!
    was=$port missing=0 next=0 reason='' asked=''
    while kill -0 $tunnel 2>/dev/null && wanted && [ "$was" = "$port" ]; do
      now=$SECONDS; if [ "$(state)" = up ] && [ $now -lt "$next" ]; then
        sleep 1; [ $((SECONDS - now)) -lt 4 ] || next=0; continue # the laptop slept: look at once
      fi
      check; r=$?; next=$((SECONDS + 3))
      case $r in
        0) [ "$(state)" = up ] || tell up; pause=1 missing=0 asked=1 ;;
        1) sleep .15 ;;
        2) # A desk that is down is started when we get there, and when someone opens it again. One that stops while we are here was stopped on purpose, or is being updated: leave it alone, but look whether it moved to another port.
          missing=$((missing + 1)) next=0
          if [ ! "$asked" ] || [ "$(state)" = connecting ]; then asked=1; ask || { reason=$(why); break; }; continue; fi
          if [ $missing -le 3 ] || [ $((missing % 10)) = 0 ]; then ask --still; fi
          [ $missing != 3 ] || tell down "ocsr is not running on $at. Open it again from its icon to start it."; sleep 1.5 ;;
        *) break ;;
      esac
    done
    wanted || break; [ "$was" = "$port" ] || { kill $tunnel 2>/dev/null; continue; }
    if ! kill $tunnel 2>/dev/null; then reason=$(why tunnel); fi; wait $tunnel 2>/dev/null; tunnel=''
    case ${reason:=$at does not answer. Is the VPN connected, and the machine on?} in 'Port '*) pick_port; continue ;; *' key '* | *'does not know'* | *'not the machine'*) pause=60 ;; esac # asking over and over could get this laptop locked out
    tell down "$reason"; now=$((SECONDS + pause)); while wanted && [ $SECONDS -lt $now ] && [ "$(state)" = down ]; do sleep .5; done; [ $pause -ge 4 ] || pause=$((pause + 1))
  done
}
leftovers() { pkill -f -- "-i $dir/key .*-N -L" 2>/dev/null; }
stop() { local i; rm -f "$dir/keeper"; for ((i = 0; i < 60; i++)); do keeping || break; sleep .1; done; leftovers; }

# ── The window ───────────────────────────────────────────────────────────────

find_browser() { # sets browser and kind: brave, chromium, edge, chrome, or the path you chose
  local want c n; want=$(get "$set" browser)
  if [[ $want == /* ]]; then [ -x "$want" ] || die "There is no browser at $want." "Choose another with: $(me) browser auto"; browser=("$want") kind=$want; return; fi
  for c in brave:brave-browser brave:brave brave:brave-browser-stable chromium:chromium chromium:chromium-browser edge:microsoft-edge edge:microsoft-edge-stable chrome:google-chrome chrome:google-chrome-stable; do
    n=$(command -v "${c#*:}") && { [ "${want:-auto}" = auto ] || [ "$want" = "${c%:*}" ]; } || continue
    # A Snap may not read this folder, so it can neither load the helper nor keep a profile here.
    case $(readlink -f "$n") in /snap/* | */bin/snap) kind=${c%:*}-snap browser=("$n"); continue ;; esac
    browser=("$n") kind=${c%:*}; return
  done; [ "$kind" ]
}
launch() {
  local url args=(--class=ocsr); find_browser || die "ocsr needs Brave, Chromium, Edge or Chrome, and found none of them." "Install Brave from https://brave.com, or name yours: $(me) browser /path/to/it"
  url="http://127.0.0.1:$near/?key=$key"
  case $kind in *-snap) ;; *)
    if [ -f "$dir/helper/manifest.json" ]; then url=chrome-extension://$(cat "$dir/helper-id")/desk.html; fi
    if [ "$(get "$set" window)" != everyday ]; then
      if [ ! -e "$dir/profile" ]; then
        # What the browser itself leaves there after its welcome. Brave would ask about its statistics; from this window it gets none.
        mkdir -p "$dir/profile"; touch "$dir/profile/First Run"; echo '{"brave":{"p3a":{"enabled":false,"notice_acknowledged":true}}}' >"$dir/profile/Local State"
        args+=(--start-maximized) # later it opens as it was left
      fi
      args+=(--user-data-dir="$dir/profile" --no-first-run --no-default-browser-check --hide-crash-restore-bubble --load-extension="$dir/helper" --disable-features=DisableLoadExtensionCommandLineSwitch)
    fi ;;
  esac
  setsid nohup "${browser[@]}" "${args[@]}" --app="$url" >/dev/null 2>&1 </dev/null 9>&- &
}
open() {
  local i wait=15; machine; settle
  if [ "$to" = here ]; then ask || die "ocsr does not start on this computer." "See: ocsr logs"; if [ "$(cat "$dir/version" 2>/dev/null)" != "$(there _version)" ]; then there _bundle >"$dir/new.tgz" && unpack "$dir/new.tgz"; rm -f "$dir/new.tgz"; settle; fi
  else
    if ! keeping; then pick_port; tell connecting; setsid nohup "$dir/ocsr.sh" _keep >/dev/null 2>&1 </dev/null &
    elif [ "$(state)" = down ]; then tell connecting; fi # the keeper tries again at once
    # Nearly always the tunnel is up at once, and then a newer helper is in place before the window opens. Otherwise the
    # window does not wait: its own page says what is going on. Without the helper there is no such page.
    [ -f "$dir/helper/manifest.json" ] || wait=120
    for ((i = 0; i < wait; i++)); do case $(state) in up) break ;; down) [ $wait = 15 ] || die "$(cut -d' ' -f2- "$dir/state")" ;; esac; sleep .1; done
    [ $wait = 15 ] || [ "$(state)" = up ] || die "$at does not answer. Is the VPN connected, and the machine on?"; settle
  fi
  launch
}

# ── Setting up ───────────────────────────────────────────────────────────────

add() {
  local said='' try name pub f n; to=${1:-}; [ "$(command -v curl)" ] && [ "$(command -v flock)" ] || die "ocsr needs curl and flock on this laptop." "Install the packages curl and util-linux, then paste the line again."
  if [ -z "$to" ]; then read -rp "  How do you reach your machine? (you@machine) " to </dev/tty || die "Nothing to connect to."; fi
  mkdir -p "$dir/machines"
  if [ "$to" = here ]; then said=$("$bin" _hello) || die "ocsr is not running on this computer." "Run ./ocsr first."
  else
    [ "$(command -v ssh-keygen)" ] || die "SSH is not installed on this laptop." "Install the package openssh-client (or openssh), then paste the line again."
    reach; [ -f "$dir/key" ] || ssh-keygen -q -t ed25519 -N '' -C "ocsr@$(uname -n | cut -d. -f1 | tr -cd 'A-Za-z0-9._-')" -f "$dir/key" || die "Cannot make a key in $dir."
    pub="'$(cat "$dir/key.pub")'"
    echo; line "Connecting to ${host#*@}."; : >"$dir/ssh.log"
    # First with the keys this laptop has. If that is not enough ssh asks, once; from then on ocsr's own key is used.
    said=$("${ssh[@]}" -o BatchMode=yes -- "$host" "~/.local/bin/ocsr _hello $pub" </dev/null 2>>"$dir/ssh.log") || for try in 1 2 3; do
      case $(cat "$dir/ssh.log") in *'Permission denied'* | *'Host key verification failed'*) ;; *) die "$(why)" ;; esac
      if [ $try = 1 ]; then line "Your password there is needed once. After that ocsr uses a key of its own."; else line "That was not accepted. Try again."; fi
      : >"$dir/ssh.log"; said=$("${ssh[@]}" -o NumberOfPasswordPrompts=1 -- "$host" "~/.local/bin/ocsr _hello $pub" </dev/null 2> >(tee -a "$dir/ssh.log" >&2)) && break; said=''
      [ $try != 3 ] || die "${host#*@} did not accept the password." "Check the name before the @, and that you can log in with: ssh $host"
    done
  fi
  learn "$said" || die "$(why)" "If ocsr is not on that machine yet, set it up there first: ./ocsr"
  # The same desk under a new address keeps its name; another machine with the same name gets a number.
  at=$name n=2; while [ -f "$dir/machines/$at" ] && [ "$(get "$dir/machines/$at" key)" != "$key" ] && [ "$(get "$dir/machines/$at" to)" != "$to" ]; do at=$name-$n n=$((n + 1)); done
  m=$dir/machines/$at; if keeping; then stop; fi
  there _bundle >"$dir/new.tgz" && unpack "$dir/new.tgz" || die "$name let you in, but not ocsr's own key." "$(why)"; rm -f "$dir/new.tgz"
  put "$m" to "$to"; put "$m" port "$port"; put "$m" key "$key"; put "$set" use "$at"
  if [ "$to" = here ]; then near=$port; else pick_port; fi
  configure; settle # an open window follows the new settings by itself; a newer helper waits for it to close
  mkdir -p "${menu%/*}" "${bin%/*}"; printf '[Desktop Entry]\nType=Application\nName=ocsr\nComment=Your learning desk\nExec="%s" open\nIcon=%s\nStartupWMClass=ocsr\nCategories=Education;Development;\nTerminal=false\n' "$dir/ocsr.sh" "$dir/ocsr.png" >"$menu"; chmod 644 "$menu"
  # On a computer that is also the machine, the name ocsr belongs to the machine's command, which passes ours on.
  if [ ! -e "$bin" ] || [ "$(readlink "$bin")" = "$dir/ocsr.sh" ]; then ln -sfn "$dir/ocsr.sh" "$bin"; fi
  echo; line "$G${B}ocsr is ready.$X" "" "It is in this laptop's menu, as ocsr. Opening it now." "In a terminal: $(me) help" ""
  find_browser; if [ "$kind" = chrome ]; then by_hand Chrome; else open; fi
}
by_hand() { # Google's own Chrome takes extensions only from someone clicking; so does the browser you use every day
  put "$set" window everyday; local name=${1:-your browser} page=chrome; case $kind in brave | edge) page=$kind ;; esac
  line "$B${name^} needs the helper loaded once, by hand:$X" "" "1  Open $page://extensions and turn on Developer mode, at the top right." "2  Press Load unpacked." "3  Choose this folder: $dir/helper" "" "Then open ocsr from the menu." ""
}
choose() {
  local want=${1:-}; case $want in
    '') find_browser; echo; row Browser "$(get "$set" browser | grep . || echo auto): ${browser[*]:-none found}"; row Window "$(if [ "$(get "$set" window)" = everyday ]; then echo "in the browser you use every day"; else echo "its own, apart from your browser"; fi)"; echo; line "Change it with $(me) browser auto, brave, chromium, edge, chrome, /a/path, everyday or own." ""; return ;;
    everyday) find_browser; echo; by_hand "" ;;
    own) find_browser; [ "$kind" != chrome ] || die "Chrome cannot load the helper by itself, so it has no window of its own." "Choose another first, for example: $(me) browser brave"; put "$set" window own; line "" "ocsr opens in a window of its own again." "" ;;
    auto | brave | chromium | edge | chrome | /*) put "$set" browser "$want"; kind=''; find_browser || die "$want is not installed here." "What there is: $(me) browser"; echo; line "ocsr now opens with ${browser[0]}." ""; if [ "$kind" = chrome ]; then by_hand Chrome; fi ;;
    *) die "ocsr does not know the browser '$want'." "Give its path instead: $(me) browser /path/to/it" ;;
  esac
}
use() {
  local n; if [ -z "${1:-}" ]; then echo; for n in "$dir"/machines/*; do [ ! -f "$n" ] || { if [ "${n##*/}" = "$(get "$set" use)" ]; then line "$G${n##*/}$X  $(get "$n" to)  in use"; else line "${n##*/}  $(get "$n" to)"; fi; }; done; echo; line "Switch with $(me) use NAME. Another machine: $(me) add you@machine" ""; return; fi
  [ -f "$dir/machines/$1" ] || die "No machine called $1." "What there is: $(me) use"; stop; put "$set" use "$1"; machine; rm -f "$dir/version"
  if [ "$to" = here ]; then near=$port; else pick_port; fi; configure; line "" "ocsr now opens $1.$(! window || echo ' Close the open window first.')" ""
}
forget() {
  [ "${1:-}" ] && [ -f "$dir/machines/$1" ] || die "Which machine?" "What there is: $(me) use"
  at=$1 m=$dir/machines/$1 to=$(get "$dir/machines/$1" to); if [ "$1" = "$(get "$set" use)" ]; then stop; put "$set" use ''; fi
  if [ "$to" != here ]; then reach; there _forget "'$(cut -d' ' -f2 "$dir/key.pub")'" || line "$1 could not be reached. To take this laptop's key off it, run there: ocsr laptop remove $(cut -d@ -f2 "$dir/key.pub")"; fi; rm -f "$m"; line "This laptop has forgotten $1."
}
status() {
  machine; settle; find_browser; echo; row Machine "$at, $to"; if [ "$to" = here ]; then row Tunnel "none needed"; else case $(keeping && state) in up) row Tunnel "${G}up$X, http://127.0.0.1:$near" ;; connecting) row Tunnel connecting ;; down) row Tunnel "$R$(cut -d' ' -f2- "$dir/state")$X" ;; *) row Tunnel "closed; it opens with the desk" ;; esac; fi
  row Browser "${browser[*]:-none found}"; row Helper "$(cat "$dir/version" 2>/dev/null)$([ ! -d "$dir/next" ] || echo ", a newer one is in place when you next open the desk")"; row Folder "$dir"; echo
}
uninstall() {
  local n; ! window || die "ocsr is open. Close its window first."; stop; for n in "$dir"/machines/*; do [ ! -f "$n" ] || forget "${n##*/}"; done
  if [ "$(readlink "$bin")" = "$dir/ocsr.sh" ]; then rm -f "$bin"; fi; rm -f "$menu"; [ ! -f "$set" ] || rm -rf "$dir"; line "" "ocsr is off this laptop. Your work is on the machine, untouched." ""
}
help() {
  line "" "${B}ocsr$X on this laptop" "" "ocsr                open the desk, as its icon does" "ocsr status         which machine, and whether the tunnel is up" "ocsr stop           close the tunnel" "ocsr use [NAME]     switch between machines" "ocsr add ADDRESS    another machine: you@machine, or you@machine:2222" "ocsr forget NAME    drop a machine" \
    "ocsr browser        which browser, and in a window of its own or not" "ocsr uninstall      take ocsr off this laptop" ""
}

main() {
  local cmd=${1:-open}; [ $# = 0 ] || shift; case $cmd in
    open) open ;; add) add "$@" ;; use) use "$@" ;; forget) forget "$@"; echo ;; stop) stop; line "" "The tunnel is closed." "" ;; status) status ;; browser) choose "$@" ;; uninstall) uninstall ;; help | -h | --help) help ;; _keep) keep ;;
    *) die "There is no '$cmd'." "What there is: $(me) help" ;;
  esac
}
main "$@"; exit $?
