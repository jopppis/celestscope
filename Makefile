.PHONY: help install lint format typecheck test test-cov clean dev-up dev-down pre-commit-install pre-commit

# Default target
help:
	@echo "Available targets:"
	@echo "  install           Install development dependencies"
	@echo "  pre-commit-install Install pre-commit hooks"
	@echo "  pre-commit        Run pre-commit on all files"
	@echo "  lint              Run linting (ruff check)"
	@echo "  format            Format code (ruff format)"
	@echo "  typecheck         Run type checking (pyright)"
	@echo "  test              Run tests"
	@echo "  test-cov          Run tests with coverage report"
	@echo "  clean             Clean up generated files"
	@echo "  dev-up            Start development environment"
	@echo "  dev-down          Stop development environment"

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
	docker compose up -d --build
	docker compose exec skyglass_backend bash /app/src/skyglass_backend/scripts/tests-start.sh
	@echo "✅ Tests completed"

# Run tests with coverage
test-cov:
	@echo "🧪 Running tests with coverage..."
	pytest --cov=src --cov-report=term-missing --cov-report=html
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

# Start development environment
watch:
	@echo "🚀 Starting development environment..."
	docker compose watch
