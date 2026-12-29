#!/bin/sh
set -eu
/usr/bin/python3 -m nuclear.bus &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
gdbus wait --session --timeout 5 org.nuxel.Hardware1
call() {
    method=$1; shift
    gdbus call --session --dest org.nuxel.Hardware1 --object-path /org/nuxel/Hardware1 \
        --method "org.nuxel.Hardware1.$method" "$@"
}
call Describe | grep orientation
call Acquire orientation rotation
if call Acquire location maps; then exit 1; fi
