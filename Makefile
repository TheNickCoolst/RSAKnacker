PYTHON ?= python3
BENCH_ARGS ?= --preset quick --timeout 12 --samples 3 --output-dir results
GUARD_ARGS ?= --base HEAD

.PHONY: test bench guard

test:
	$(PYTHON) -m pytest -q

bench:
	$(PYTHON) -m benchmarks.runner $(BENCH_ARGS)

guard:
	$(PYTHON) .github/scripts/slop_guard.py $(GUARD_ARGS)
