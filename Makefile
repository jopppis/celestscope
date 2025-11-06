.PHONY: help install lint format typecheck test test-cov clean dev-up dev-down pre-commit-install pre-commit

# Default target
help:
	@echo "Available targets:"
	@echo "  install           Install development dependencies"
	@echo "  pre-commit        Run pre-commit on all files"
	@echo "  lint              Run linting (ruff check)"
	@echo "  typecheck         Run type checking (pyright)"
	@echo "  test              Run tests"
	@echo "  test-cov          Run tests with coverage report"
	@echo "  clean             Clean up generated files"
	@echo "  down              Stop development environment"
	@echo "  build             Build development environment"
	@echo "  watch             Start watching development environment"
	@echo "  rewatch           Rebuild and restart development environment"

# Install development dependencies
install:
	uv venv
	uv sync
	pre-commit install
	@echo "✅ Development dependencies installed"

# Run pre-commit on all files
pre-commit:
	@echo "🔍 Running pre-commit on all files..."
	pre-commit run --all-files
	@echo "✅ Pre-commit completed"

# Lint code
lint:
	@echo "🔍 Running ruff format and check..."
	ruff format .
	ruff check .
	@echo "✅ Formatting and linting completed"

# Type checking
typecheck:
	@echo "🔍 Running type checking..."
	mypy src
	@echo "✅ Type checking completed"

# Run tests
test:
	@echo "🧪 Running tests..."
	pytest
	@echo "✅ Tests completed"

# Run tests with coverage report
test-cov:
	@echo "🧪 Running tests with coverage report..."
	pytest --cov-report=html
	@echo "✅ Tests with coverage completed"

# Clean up generated files
clean:
	@echo "🧹 Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	rm -rf dist/
	@echo "✅ Cleanup completed"

down:
	@echo "🛑 Stopping development environment..."
	docker compose down --remove-orphans

build:
	@echo "🏗️  Building development environment..."
	docker compose build

watch:
	@echo "🚀 Starting development environment..."
	docker compose watch

rewatch: down build watch
