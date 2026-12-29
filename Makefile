PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE=1
.PHONY: all test check demo lab clean doctor bus-test
all: doctor
doctor:
	$(MAKE) -C doctor all
test: doctor
	$(MAKE) -C doctor test
	$(PYTHON) -m unittest discover -s tests -v
check: test
	$(MAKE) lab
	$(PYTHON) tests/ramdisk.py
demo: doctor
	$(PYTHON) -m nuclear demo
	$(PYTHON) -m nuclear doctor report
lab:
	$(MAKE) -C doctor lab
bus-test:
	PYTHONPATH=. /usr/bin/python3 tests/bus_local.py
	dbus-run-session -- sh tools/bus-test.sh
clean:
	$(MAKE) -C doctor clean
