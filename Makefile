.PHONY: help install run-api test test-cov test-unit test-integration test-e2e test-mutation lint format format-check type-check check build pre-commit sync-skills validate-skills clean

help:
	@echo "Available commands:"
	@echo "  make install          - Install dependencies with Poetry"
	@echo "  make run-api          - Run HTTP API server (FastAPI + Uvicorn)"
	@echo "  make test             - Run all tests"
	@echo "  make test-cov         - Run tests with coverage report"
	@echo "  make test-unit        - Run only unit tests"
	@echo "  make test-integration - Run only integration tests"
	@echo "  make test-e2e         - Run only e2e tests"
	@echo "  make test-mutation    - Run mutmut against the unit test suite"
	@echo "  make lint             - Check code with ruff"
	@echo "  make format           - Format code with ruff"
	@echo "  make format-check     - Check formatting with ruff"
	@echo "  make type-check       - Run mypy type checking"
	@echo "  make check            - Run format-check + lint + type-check"
	@echo "  make build            - Validate and build the package"
	@echo "  make pre-commit       - Run pre-commit hooks on all files"
	@echo "  make sync-skills      - Sync canonical Agent Skills into Codex skills"
	@echo "  make validate-skills  - Validate skills structure, sync, and smoke contracts"
	@echo "  make clean            - Remove cache and build files"

install:
	poetry install

run-api:
	poetry run api-bootstrapper-api

test:
	poetry run pytest -n auto --cov=src/api_bootstrapper_cli --cov-report=term-missing --cov-report=html --cov-report=xml

test-unit:
	poetry run pytest -n auto tests/unit

test-integration:
	poetry run pytest -n auto tests/integration

test-e2e:
	poetry run pytest -n auto tests/e2e

test-mutation:
	poetry run mutmut run

lint:
	poetry run ruff check src tests

format:
	poetry run ruff format src tests
	poetry run ruff check --fix src tests
	poetry run mypy src tests

format-check:
	poetry run ruff format --check src tests

type-check:
	poetry run mypy src tests

check: format-check lint type-check

build:
	poetry check
	poetry build

pre-commit:
	pre-commit run --all-files

sync-skills:
	poetry run python scripts/sync_skills_to_codex.py

validate-skills:
	poetry run python scripts/validate_skills.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov .coverage coverage.xml
