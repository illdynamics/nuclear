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
NM=${ARM_NM:-nm}
AR=${ARM_AR:-ar}
if command -v aarch64-linux-gnu-nm >/dev/null; then NM=aarch64-linux-gnu-nm; fi
if command -v aarch64-linux-gnu-ar >/dev/null; then AR=aarch64-linux-gnu-ar; fi
inspect() {
    readelf -h "$1" > header
    cat header
    grep -Eq 'Class: +ELF64$' header
    grep -Eq 'Machine: +AArch64$' header
    grep -Eq "Type: +$2 " header
    readelf -lWd "$1" > linkage
    cat linkage
    if grep -Eq 'INTERP|DYNAMIC|NEEDED' linkage; then exit 1; fi
}
for part in doctor nuclear verified; do
    "$cc" $target -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -c "$part.c"
    inspect "$part.o" REL
done
"$AR" rcsD libnuclear-recovery.a doctor.o nuclear.o verified.o
printf '%s\n' doctor.o nuclear.o verified.o > members
"$AR" t libnuclear-recovery.a > actual
diff -u members actual
for part in doctor nuclear verified; do
    "$AR" p libnuclear-recovery.a "$part.o" > member.o
    cmp member.o "$part.o"
    inspect member.o REL
done
sha256sum doctor.o nuclear.o verified.o libnuclear-recovery.a
"$NM" -g libnuclear-recovery.a
"$NM" -g --defined-only libnuclear-recovery.a | awk 'NF==3 {print $3}' | sort > exports
printf '%s\n' nc_exit nc_recovery nc_verified nd_sample nd_select > expected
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
