# Sanitizer report

Default make sanitize failed at the first C test when LeakSanitizer could not trace. The native standalone leak probe also failed. The default target retains its normal behavior. Only the separate diagnostic run in log 17 used ASAN_OPTIONS=detect_leaks=0. That run passed the C regressions and 70 Python tests against address and undefined-behavior instrumented C binaries. It establishes no leak result.

The target copies required sources into a temporary directory, builds clean instrumented binaries and removes that directory through an exit trap. The native rescue binary had no sanitizer dependency after the failure. A clean ordinary rebuild passed. GCC analysis reported only the previously reviewed PID 1 dup2 lifetime warning in lab-init.c. The standard descriptors are retained across the child restart loop.
