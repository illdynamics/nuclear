CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror -pedantic
all: libnuclear-recovery.a doctor-agent nuclear-rescue
doctor.o: doctor.c doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c doctor.c
doctor-agent: agent.c
	$(CC) $(CFLAGS) $< $(LDFLAGS) -o $@
test-policy: tests/policy.c doctor.c doctor.h
	$(CC) $(CFLAGS) -I. tests/policy.c doctor.c $(LDFLAGS) -o $@
test: all test-policy test-bridge test-verified
	./test-verified
	./test-bridge
	./test-policy
	python3 tests/protocol.py
clean:
	rm -f verified.o test-verified libnuclear-recovery.a nuclear.o nuclear-rescue test-bridge doctor.o doctor-agent test-policy lab-init lab.cpio.gz
.PHONY: all test clean
.PHONY: lab
lab:
	$(CC) $(CFLAGS) -static -no-pie lab-init.c -o lab-init
	$(CC) $(CFLAGS) -static -no-pie agent.c -o doctor-agent
	python3 ramdisk.py
nuclear.o: nuclear.c nuclear.h doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c nuclear.c
libnuclear-recovery.a: doctor.o nuclear.o verified.o
	$(AR) rcs $@ $^
nuclear-rescue: rescue.c agent.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -DNUCLEAR_LINKED $^ $(LDFLAGS) -o $@
test-bridge: tests/bridge.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -I. $^ $(LDFLAGS) -o $@
verified.o: verified.c verified.h nuclear.h doctor.h
	$(CC) $(CFLAGS) -ffreestanding -c verified.c
test-verified: tests/verified.c libnuclear-recovery.a
	$(CC) $(CFLAGS) -I. $^ $(LDFLAGS) -o $@
