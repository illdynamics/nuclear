#!/bin/sh
set -eu
export PYTHONPATH=.
py=${BUS_PYTHON:-/usr/bin/python3}
"$py" -c 'from gi.repository import Gio, GLib; import sys; assert sys.version_info >= (3,10) and __debug__'
command -v dbus-daemon >/dev/null
command -v gdbus >/dev/null
case "${BUS_RUNS:-10}" in ''|*[!0-9]*) exit 2;; esac
runs=${BUS_RUNS:-10}
[ "$runs" -ge 1 ] && [ "$runs" -le 1000 ] || exit 2
if [ "$runs" -gt 500 ] && [ "${BUS_EXTENDED:-0}" != 1 ]; then
  echo "BUS_RUNS above 500 requires BUS_EXTENDED=1" >&2
  exit 2
fi
exec "$py" tests/endurance.py "$runs"
