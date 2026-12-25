#!/usr/bin/env bash
# The machine for the test on a real Windows (app.ts and browser.ts beside this file): Ubuntu in WSL with a user, an SSH server that
# takes passwords, and ocsr set up the way the README says. Runs as root inside WSL: machine.sh OWNER/REPO COMMIT
set -euo pipefail
repo=$1 commit=$2

echo "::group::Ubuntu's own packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -yq openssh-server git curl build-essential gdb
echo "::endgroup::"

useradd -m -s /bin/bash ada
echo 'ada:open sesame' | chpasswd
printf 'Port 2222\nPasswordAuthentication yes\n' >/etc/ssh/sshd_config.d/00-test.conf
systemctl disable --now ssh.socket 2>/dev/null || true
systemctl daemon-reload
systemctl enable ssh
systemctl restart ssh
loginctl enable-linger ada
# For the second way in: `wsl -d Ubuntu-24.04` should be ada, not root.
printf '\n[user]\ndefault=ada\n' >>/etc/wsl.conf

su - ada <<END
set -e
git clone -q https://github.com/$repo ~/ocsr-code
git -C ~/ocsr-code reset -q --hard $commit
~/ocsr-code/ocsr
~/.local/bin/ocsr status
# Something to find in the window: a page of the web beside a program.
key=\$(sed -n 's/.*"key": *"\([^"]*\)".*/\1/p' ~/ocsr/config.json)
id=\$(curl -fsS -H "Authorization: Bearer \$key" -d '{"name":"Linked lists","sources":[{"id":"w","kind":"site","title":"Linked list","url":"https://en.wikipedia.org/wiki/Linked_list"}]}' http://127.0.0.1:4747/api/workspaces | grep -o '"id":"[^"]*"' | head -n 1 | cut -d'"' -f4)
cp ~/ocsr-code/test/trace/classics/reverse.c ~/ocsr/workspaces/\$id/
echo "workspace \$id"
END
