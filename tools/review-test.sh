#!/bin/sh
# Exercise detached verification with an ephemeral, local test identity.
set -eu
umask 077
dir=$(mktemp -d ./.review.XXXXXXXX)
trap 'rm -f "$dir/test.pem" "$dir/public.pem" "$dir/example.json" "$dir/test.sig"; rmdir "$dir"' EXIT
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out "$dir/test.pem"
openssl pkey -in "$dir/test.pem" -pubout -out "$dir/public.pem"
python3 -m nuclear resolve lab/alpha > "$dir/example.json"
openssl dgst -sha256 -sign "$dir/test.pem" -out "$dir/test.sig" "$dir/example.json"
sh tools/verify-review.sh lab/alpha "$dir/public.pem" "$dir/test.sig"
if sh tools/verify-review.sh lab/beta "$dir/public.pem" "$dir/test.sig" >/dev/null 2>&1; then
    exit 1
fi
echo 'Wrong board refused.'
