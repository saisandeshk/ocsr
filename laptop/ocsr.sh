#!/usr/bin/env bash
# Puts ocsr on this Linux laptop. The line to paste is the one ./ocsr prints on your machine:
#   curl -fsSL https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.sh | bash -s add you@machine
#
# It fetches the app of the newest release, checks it, puts it in ~/.local/share/ocsr and into the menu, and opens it. Some systems,
# Ubuntu among them, let a program shut websites in only when it is installed for everyone. There it is a package, and sudo asks
# for your password. To take ocsr off: delete that folder and the entry in the menu, or: sudo apt remove ocsr
# shellcheck disable=SC2015
set -uo pipefail
umask 077

raw=https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop
from=${OCSR_RELEASES:-https://github.com/saisandeshk/ocsr/releases}
if [ "${1:-}" = add ]; then shift; fi
to=${1:-}
share=${XDG_DATA_HOME:-$HOME/.local/share} dir=$share/ocsr menu=$share/applications/ocsr.desktop
image=$dir/ocsr.AppImage package=/opt/ocsr/ocsr-app
box=${XDG_CACHE_HOME:-$HOME/.cache}/ocsr-setup # nobody else on this laptop can write there

if [ -t 1 ]; then G=$'\e[32m' R=$'\e[31m' X=$'\e[0m'; else G='' R='' X=''; fi
line() { printf '  %s\n' "$@"; }
fail() {
  line "${R}The app could not be installed. $1$X" "Your desk also opens in Brave or Chromium. For that, paste this:" ""
  line "curl -fsSL $raw/browser.sh | bash -s add $to" ""
  exit 1
}

fetch() { # NAME: whole and checked, as $file. What broke off is kept, and goes on from there.
  local size sum entry="\"$1\": . \"size\": ([0-9]+), \"sha512\": \"([0-9a-f]+)\""
  [[ $list =~ $entry ]] || fail "The newest release has no $1."
  size=${BASH_REMATCH[1]} sum=${BASH_REMATCH[2]} file=$box/$version-$1
  mkdir -p "$box" || fail "Nothing can be written to $box."
  line "Fetching ocsr, $((size / 1000000)) MB."
  if [ "$(stat -c %s "$file" 2>/dev/null || echo 0)" -lt "$size" ]; then
    curl -fL -# --retry 5 -C - -o "$file" "$from/download/v$version/$1" || fail "The download broke off. Paste the line again."
  fi
  [ "$(sha512sum <"$file")" = "$sum  -" ] || { rm -f "$file"; fail "What arrived is damaged. Paste the line again."; }
}

before() { # an ocsr that opened in a browser (browser.sh): the app takes its place. Where the app has run, the folder is its own.
  [ -e "$dir/ocsr.sh" ] && [ ! -e "$dir/app" ] || return 0
  "$dir/ocsr.sh" uninstall >/dev/null 2>&1
  [ ! -e "$dir/ocsr.sh" ] || fail "The ocsr of before is still open. Close its window, then paste the line again."
}

# May a program shut websites in without being installed for everyone, and can one file be a whole app here?
alone() { unshare -Ur true 2>/dev/null && [ -e /dev/fuse ] && [ "$(command -v fusermount3 || command -v fusermount)" ]; }
install_image() {
  local entry=ocsr.desktop icon=usr/share/icons/hicolor/256x256/apps/ocsr-app.png
  fetch "ocsr-$1.AppImage"
  before
  chmod 755 "$file" && (cd "$box" && "$file" --appimage-extract "$entry" && "$file" --appimage-extract "$icon") >/dev/null 2>&1 &&
    mkdir -p "$dir" "${menu%/*}" && mv -f "$box/squashfs-root/$icon" "$dir/ocsr.png" && mv -f "$file" "$image" &&
    sed "s|^Exec=.*|Exec=\"$image\" -- %u|; s|^Icon=.*|Icon=$dir/ocsr.png|" "$box/squashfs-root/$entry" >"$menu" ||
    fail "It cannot be unpacked to $dir."
  update-desktop-database "${menu%/*}" 2>/dev/null
}
install_package() {
  [ "$(command -v apt-get)" ] && [ "$(command -v sudo)" ] || fail "This system lacks what it needs: apt, or FUSE and user namespaces."
  fetch "ocsr-$1.deb"
  before
  line "This system wants it installed for everyone, so sudo asks for your password on this laptop."
  # shellcheck disable=SC2024 # the log is ours, not root's
  sudo apt-get install -y "$file" </dev/null >"$box/log" 2>&1 || fail "$(grep -m 1 '^E: ' "$box/log" || tail -n 1 "$box/log")"
}

echo
list=$(curl -fsSL --retry 2 "$from/latest/download/latest.json")
version=$(sed -n 's/^  "version": "\([0-9.]*\)",$/\1/p' <<<"$list")
case $(uname -m) in
  x86_64) kinds=(x86_64 amd64) ;;
  aarch64) kinds=(arm64 arm64) ;;
  *) fail "There is none for $(uname -m)." ;;
esac
if [ -x "$package" ]; then
  # The package does not renew itself.
  [ -z "$version" ] || [ "$(dpkg-query -W -f '${Version}' ocsr 2>/dev/null)" = "$version" ] || install_package "${kinds[1]}"
elif [ ! -x "$image" ]; then
  [ "$version" ] || fail "GitHub does not answer."
  if alone; then install_image "${kinds[0]}"; else install_package "${kinds[1]}"; fi
fi
rm -rf "$box"

link=ocsr://open
if [ "$to" ]; then link="ocsr://add?to=$(printf %s "$to" | od -An -v -tx1 | tr -d ' \n' | sed 's/../%&/g')"; fi
if [ -x "$package" ]; then image=$package; fi
setsid "$image" -- "$link" >/dev/null 2>&1 </dev/null &
sleep 2
kill -0 $! 2>/dev/null || wait $! || fail "It ends as soon as it starts."
line "${G}ocsr is on this laptop and opens now. The password it asks for is the one of your machine.$X" "From here on it is ocsr in this laptop's menu." ""
