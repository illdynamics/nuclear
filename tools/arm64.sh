#!/bin/sh
# Build outside the native object directory. Never execute target binaries.
set -eu
export LC_ALL=C
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp tools/inspect_ramdisk.py doctor/*.c doctor/*.h doctor/Makefile doctor/ramdisk.py "$tmp/"
cd "$tmp"
cc=${ARM_CC:-aarch64-linux-gnu-gcc}
target=
if ! command -v "$cc" >/dev/null; then
    if [ "$1" = core ] && command -v clang >/dev/null; then
        cc=clang
        target=--target=aarch64-none-elf
    else
        echo 'Missing AArch64 GCC or applicable Clang driver' >&2
        exit 2
    fi
fi
"$cc" --version
"$cc" $target -dumpmachine
if [ "$1" = linux ]; then
    "$cc" -print-sysroot
    libc=$("$cc" -print-file-name=libc.a)
    test -f "$libc"
    sha256sum "$libc"
    "$cc" -dM -E -include features.h - </dev/null | grep -E '^#define __GLIBC(_MINOR)?__ '
fi
# Resolve target-prefixed binutils first (cross toolchains often ship only
# prefixed versions); fall back to unprefixed host binutils.
prefix="${cc%% *}"
prefix="${prefix%-gcc}"
if [ "$cc" = clang ]; then prefix=""; fi
NM=${ARM_NM:-${prefix:+${prefix}-}nm}
AR=${ARM_AR:-${prefix:+${prefix}-}ar}
READELF=${ARM_READELF:-${prefix:+${prefix}-}readelf}
if ! command -v "$NM" >/dev/null; then NM=nm; fi
if ! command -v "$AR" >/dev/null; then AR=ar; fi
if ! command -v "$READELF" >/dev/null; then READELF=readelf; fi
inspect() {
    "$READELF" -h "$1" > header
    cat header
    grep -Eq 'Class: +ELF64$' header
    grep -Eq 'Machine: +AArch64$' header
    grep -Eq "Data: +.*little endian" header
    if [ "$2" = EXEC ]; then
        grep -Eq "Entry point address: +0x0*[1-9a-fA-F][0-9a-fA-F]*$" header
    else
        grep -Eq "Entry point address: +0x0+$" header
    fi
    grep -Eq "Type: +$2 " header
    "$READELF" -lWd "$1" > linkage
    cat linkage
    if grep -Eq 'INTERP|DYNAMIC|NEEDED' linkage; then exit 1; fi
}
for part in doctor nuclear verified state; do
    "$cc" $target -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -c "$part.c"
    inspect "$part.o" REL
done
"$AR" rcsD libnuclear-recovery.a doctor.o nuclear.o verified.o state.o
printf '%s\n' doctor.o nuclear.o verified.o state.o > members
"$AR" t libnuclear-recovery.a > actual
diff -u members actual
for part in doctor nuclear verified state; do
    "$AR" p libnuclear-recovery.a "$part.o" > member.o
    cmp member.o "$part.o"
    inspect member.o REL
done
sha256sum doctor.o nuclear.o verified.o state.o libnuclear-recovery.a
"$NM" -g libnuclear-recovery.a
"$NM" -g --defined-only libnuclear-recovery.a | awk 'NF==3 {print $3}' | sort > exports
printf '%s\n' nc_exit nc_recovery nc_verified nd_sample nd_select nd_state_decode nd_state_encode nd_state_select nd_state_step nd_state_valid nd_state_write > expected
diff -u expected exports
"$NM" -u libnuclear-recovery.a > undefined
awk 'NF==2 {print $2}' undefined | sort -u > imports
comm -23 imports exports > unresolved
test ! -s unresolved
if [ "$1" = linux ]; then
    make CC="$cc" lab
    inspect doctor-agent EXEC
    inspect lab-init EXEC
    python3 inspect_ramdisk.py .
    inspect embedded-init EXEC
    inspect embedded-doctor-agent EXEC
    sha256sum lab-init doctor-agent lab.cpio.gz
fi
