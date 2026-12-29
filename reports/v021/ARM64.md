# AArch64 inspection · BLOCKED

No aarch64-linux-gnu-gcc, clang driver or ARM64 static sysroot was available in this host toolchain. Installed LLVM shared libraries alone cannot perform the requested C build. No toolchain or other package was installed. Both make arm64 and make arm64-linux returned nonzero. No target artifact, execution or phone result is claimed.

tools/arm64.sh builds doctor.c, nuclear.c and verified.c in a temporary directory, checks AArch64 ELF64 relocatables, verifies the five expected external definitions, and rejects unresolved imports and dynamic dependencies. The Linux target additionally builds and inspects static executables and generates a temporary ramdisk. The separate CI lane installs a target compiler and libc on the runner. It has not been run remotely.

Native Linux execution covers selector, bridge, verified adapter and diagnostic protocol. Native lab init was built and its archive parsed without booting it. No Android headers, Bionic, Android runtime or vendor payload was added. Physical ARM64 execution is deferred.
