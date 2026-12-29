# ARM64 build and inspection · blocked

No AArch64 GCC, Clang driver or target static libc was available. Both make arm64 and make arm64-linux returned 2. ARM_CC=cc make arm64 deliberately supplied a native compiler and the ELF machine check rejected its first x86-64 object. This negative check is not a target build.

The core target checks doctor.c, nuclear.c and verified.c objects, their exact archive members, the five exported symbols, imports and linkage. The Linux target also prints the compiler, target, sysroot, glibc macros and archive digest, builds the static agent and lab init and inspects copies extracted from the actual newc archive. It requires the two embedded binaries to match the separately built executables before inspecting their ELF metadata. The extraction helper was independently tested on native outputs including an intentional mismatch. See logs/embedded.txt. No ARM64 artifact was produced or executed.
