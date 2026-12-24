#!/usr/bin/env bash
# Checks the say.c of the folder it is started in. The expected outputs lie beside this script:
here=$(cd "$(dirname "$0")" && pwd)

# Build say.c, then compare its output for no arguments, one word and two words.

echo "nothing is checked yet"
