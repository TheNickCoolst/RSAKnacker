PYTHON ?= python3
BENCH_ARGS ?= --preset quick --timeout 12 --samples 3 --output-dir results
GUARD_ARGS ?= --base HEAD

.PHONY: install install-dev test bench guard

install:
	$(PYTHON) -m pip install -r requirements.txt

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest -q

bench:
	$(PYTHON) -m benchmarks.runner $(BENCH_ARGS)

guard:
	$(PYTHON) .github/scripts/slop_guard.py $(GUARD_ARGS)
