#!/usr/bin/env bash
# Builds the say.c of the folder it is started in and compares what it prints, byte for byte.
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

cc -std=c17 -Wall -Wextra -g -o say say.c

failures=0

# check <name> <arguments of say…>
check() {
    local name=$1 status=0
    shift
    ./say "$@" >"$work/out" 2>"$work/err" || status=$?
    if cmp -s "$work/out" "$here/$name.expected" && [ ! -s "$work/err" ] && [ "$status" -eq 0 ]; then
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
