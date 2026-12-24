#!/usr/bin/env bash
# Builds the say.c of the folder it is started in and compares what it prints, byte for byte.
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The new program goes to a folder of its own, so that no old one can stand in for it.
if ! cc -std=c17 -Wall -Wextra -g -o "$work/say" say.c; then
    echo "say.c does not build" >&2
    exit 1
fi

failures=0

# check <name> <arguments of say…>
check() {
    local name=$1 status=0
    shift
    "$work/say" "$@" >"$work/out" 2>"$work/err" || status=$?
    if [ "$(cat "$work/out")" = "$(cat "$here/$name.expected")" ] && [ ! -s "$work/err" ] && [ "$status" -eq 0 ]; then
        echo "$name ok"
    else
        echo "$name failed"
        failures=$((failures + 1))
    fi
}

check none
check one hello
check two hello world

[ "$failures" -eq 0 ]
