#!/bin/sh
# Detached review signature for the local tree. Never grants installation.
set -eu
if [ "$#" -ne 3 ]; then
    echo "usage: sh tools/verify-review.sh BOARD REVIEWER_PUBLIC_PEM SIGNATURE" >&2
    exit 2
fi
umask 077
dir=$(mktemp -d ./.review.XXXXXXXX)
trap 'rm -f "$dir/profile.json"; rmdir "$dir"' EXIT
python3 -m nuclear resolve "$1" > "$dir/profile.json"
openssl dgst -sha256 -verify "$2" -signature "$3" "$dir/profile.json"
echo 'Local review snapshot matched. Deployment remains blocked.'
