PYTHON ?= python3
BENCH_ARGS ?= --preset quick --timeout 12 --samples 3 --output-dir results
GUARD_ARGS ?= --base HEAD

.PHONY: install install-dev test format lint typecheck bench guard hooks list

install:
	$(PYTHON) -m pip install -r requirements.txt

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest -q

format:
	$(PYTHON) -m ruff format .

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

typecheck:
	$(PYTHON) -m mypy

bench:
	$(PYTHON) -m benchmarks.runner $(BENCH_ARGS)

guard:
	$(PYTHON) .github/scripts/slop_guard.py $(GUARD_ARGS)

hooks:
	sh scripts/install_hooks.sh

list:
	$(PYTHON) -m benchmarks.runner --list-algorithms
