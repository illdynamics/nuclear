#!/bin/sh
# Use a private tree for every instrumented output, including failed builds.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R doctor nuclear hardware devices examples tests VERSION Makefile "$tmp/"
cd "$tmp"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
make -C doctor clean
make -C doctor test CFLAGS="-std=c11 -O1 -g -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -fno-pie" LDFLAGS="-no-pie"
"${PYTHON:-python3}" -m unittest discover -s tests -v
