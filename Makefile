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
BUS_PYTHON ?= /usr/bin/python3
BUS_RUNS ?= 10
.PHONY: bus-local bus-clients arm64 arm64-linux
bus-local:
	PYTHONPATH=. $(BUS_PYTHON) tests/bus_local.py
	PYTHONPATH=. $(BUS_PYTHON) tests/bus_boundary.py
.PHONY: bus-policy bus-faults
bus-policy:
	PYTHONPATH=. $(BUS_PYTHON) tests/bus_faults.py policy
bus-faults:
	PYTHONPATH=. $(BUS_PYTHON) tests/bus_faults.py faults
bus-clients:
	PYTHONPATH=. $(BUS_PYTHON) tests/bus_clients.py
bus-test: bus-local
	BUS_PYTHON="$(BUS_PYTHON)" BUS_RUNS="$(BUS_RUNS)" sh tools/bus-test.sh
arm64:
	sh tools/arm64.sh core
arm64-linux:
	sh tools/arm64.sh linux
clean:
	$(MAKE) -C doctor clean

.PHONY: sanitize analyze reports package reproducible
sanitize:
	PYTHON="$(PYTHON)" sh tools/sanitize.sh
analyze:
	@case "$$($(CC) --version 2>&1 | head -1)" in *clang*) echo "skipping GCC-only -fanalyzer on clang";; *) for f in doctor/*.c; do $(CC) -std=c11 -Wall -Wextra -fanalyzer -Werror -Wno-error=analyzer-fd-leak -c "$$f" -o /dev/null || exit 1; done;; esac
	$(PYTHON) -c 'import pathlib; [compile(p.read_bytes(), str(p), "exec") for d in ("nuclear","tools","tests") for p in pathlib.Path(d).glob("*.py")]'
reports:
	PYTHONPATH=. $(PYTHON) tools/reports.py
package: reports
	$(PYTHON) tools/package.py
reproducible: package
	$(PYTHON) tools/package.py --compare
	$(PYTHON) tools/reproduce.py

.PHONY: cli-test
cli-test: doctor
	$(PYTHON) tools/cli_check.py
