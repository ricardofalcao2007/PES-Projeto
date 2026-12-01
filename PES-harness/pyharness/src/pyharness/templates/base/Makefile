VENV := .venv/bin

.PHONY: setup format lint typecheck complexity test profile check sandbox-build sandbox-check

setup:
	python3 -m venv .venv
	$(VENV)/pip install --upgrade pip
	$(VENV)/pip install -e ".[dev]"
	$(VENV)/pre-commit install

format:
	$(VENV)/ruff format src tests

lint:
	$(VENV)/ruff check src tests

typecheck:
	$(VENV)/mypy --strict src

complexity:
	$(VENV)/radon cc src -a -nb

test:
	$(VENV)/pytest tests/unit tests/integration --cov=src --cov-report=term-missing

profile:
	$(VENV)/python -m cProfile -s cumtime -m pytest tests/unit > profile_report.txt
	@echo "Relatório de profiling guardado em profile_report.txt"

check: lint typecheck complexity test

sandbox-build:
	docker build -t project-sandbox .

sandbox-check: sandbox-build
	docker run --rm --network none project-sandbox pytest
