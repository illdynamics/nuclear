CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror -pedantic
# `-no-pie` exists only on Linux ELF toolchains.  Darwin Clang rejects it.
uname_s := $(shell uname -s 2>/dev/null || echo Linux)
NOPIE := $(if $(filter Linux,$(uname_s)),-no-pie,)
all: libnuclear-recovery.a doctor-agent nuclear-rescue
doctor.o: doctor.c doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c doctor.c
doctor-agent: agent.c
	$(CC) $(CFLAGS) $< $(LDFLAGS) $(NOPIE) -o $@
test-policy: tests/policy.c doctor.c doctor.h
	$(CC) $(CFLAGS) -I. tests/policy.c doctor.c $(LDFLAGS) $(NOPIE) -o $@
test: all test-policy test-bridge test-verified test-state test-selector
	./test-verified
	./test-bridge
	./test-policy
	./test-selector
	./test-state
	python3 tests/protocol.py
	python3 tests/protocol_v025.py
clean:
	rm -f state.o verified.o test-verified libnuclear-recovery.a nuclear.o nuclear-rescue test-bridge doctor.o doctor-agent test-policy test-state test-selector lab-init lab.cpio.gz
.PHONY: all test clean
.PHONY: lab
lab:
	$(CC) $(CFLAGS) -static $(NOPIE) lab-init.c -o lab-init
	$(CC) $(CFLAGS) -static $(NOPIE) agent.c -o doctor-agent
	python3 ramdisk.py
nuclear.o: nuclear.c nuclear.h doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c nuclear.c
state.o: state.c state.h
	$(CC) $(CFLAGS) -ffreestanding -c state.c
libnuclear-recovery.a: doctor.o nuclear.o verified.o state.o
	$(AR) rcs $@ $^
nuclear-rescue: rescue.c agent.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -DNUCLEAR_LINKED $^ $(LDFLAGS) $(NOPIE) -o $@
test-bridge: tests/bridge.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -I. $^ $(LDFLAGS) $(NOPIE) -o $@
verified.o: verified.c verified.h nuclear.h doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c verified.c
test-state: tests/state.c state.c state.h supervisor.h
	$(CC) $(CFLAGS) -I. tests/state.c state.c $(LDFLAGS) $(NOPIE) -o $@
test-selector: tests/selector.c doctor.c doctor.h
	$(CC) $(CFLAGS) -I. tests/selector.c doctor.c $(LDFLAGS) $(NOPIE) -o $@
test-verified: tests/verified.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -I. $^ $(LDFLAGS) $(NOPIE) -o $@
