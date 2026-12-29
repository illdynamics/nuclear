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
case "$(uname -s)" in
  Linux) nopie_cflags="-fno-pie"; nopie_ldflags="-no-pie" ;;
  *) nopie_cflags=""; nopie_ldflags="" ;;
esac
make -C doctor test CFLAGS="-std=c11 -O1 -g -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer $nopie_cflags" LDFLAGS="$nopie_ldflags"
"${PYTHON:-python3}" -m unittest discover -s tests -v
