.PHONY: help backend-install backend-pre-commit backend-lint backend-type-check backend-test backend-test-cov generate-client generate-icons clean down build watch rewatch frontend-dev frontend-build frontend-lint frontend-type-check frontend-test frontend-preview email-templates sync-infra release-check release

# Default target
help:
	@echo "Available targets:"
	@echo "  backend-install    Install development dependencies"
	@echo "  backend-pre-commit Run pre-commit on all files"
	@echo "  backend-lint       Run linting (ruff check)"
	@echo "  backend-type-check Run type checking (mypy)"
	@echo "  backend-test       Run tests"
	@echo "  backend-test-cov   Run tests with coverage report"
	@echo "  frontend-dev       Start frontend dev server"
	@echo "  frontend-build     Build frontend for production"
	@echo "  frontend-lint      Run frontend linting (biome)"
	@echo "  frontend-type-check Run frontend type checking (tsc)"
	@echo "  frontend-test      Run frontend unit tests (vitest)"
	@echo "  frontend-preview   Preview production build"
	@echo "  email-templates 	Build MJML email templates to HTML"
	@echo "  generate-client    Generate API client for frontend"
	@echo "  generate-icons     Generate PWA icons and logos"
	@echo "  clean              Clean up generated files"
	@echo "  down               Stop development environment"
	@echo "  build              Build development environment"
	@echo "  watch              Start watching development environment"
	@echo "  rewatch            Rebuild and restart development environment"
	@echo "  sync-infra         Sync and restart infra (RESTART_CONTAINER=all|grafana|prometheus|traefik)"
	@echo "  release-check      Preview release changes (VERSION=x.y.z)"
	@echo "  release            Create and deploy a release (VERSION=x.y.z)"

backend-install:
	uv venv
	uv sync
	pre-commit install
	@echo "✅ Development dependencies installed"

backend-pre-commit:
	@echo "🔍 Running pre-commit on all files..."
	pre-commit run --all-files
	@echo "✅ Pre-commit completed"

backend-lint:
	@echo "🔍 Running ruff format and check..."
	ruff format .
	ruff check .
	@echo "✅ Formatting and linting completed"

backend-type-check:
	@echo "🔍 Running type checking..."
	mypy src/celestscope_backend
	@echo "✅ Type checking completed"

backend-test:
	@echo "🧪 Running tests..."
	pytest
	@echo "✅ Tests completed"

backend-test-cov:
	@echo "🧪 Running tests with coverage report..."
	pytest --cov-report=html
	@echo "✅ Tests with coverage completed"

generate-client:
	uv run python -c "import celestscope_backend.main; import json; print(json.dumps(celestscope_backend.main.app.openapi()))" \
	> src/celestscope_frontend/openapi.json
	cd src/celestscope_frontend && npm run generate-client

generate-icons:
	@echo "🎨 Generating PWA icons..."
	scripts/generate_icons.py resources/logo/logo.png src/celestscope_frontend/public/assets/images/
	@echo "✅ Icons generated successfully"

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

watch: down
	@echo "🚀 Starting development environment..."
	docker compose watch backend scheduler mailcatcher

rewatch: down build watch

frontend-dev:
	npm run dev --prefix src/celestscope_frontend

frontend-build:
	npm run build --prefix src/celestscope_frontend

frontend-lint:
	npm run lint --prefix src/celestscope_frontend

frontend-type-check:
	npm run type-check --prefix src/celestscope_frontend

frontend-test:
	npm run test --prefix src/celestscope_frontend

frontend-preview: frontend-build
	npm run preview --prefix src/celestscope_frontend

email-templates:
	@echo "📧 Building MJML email templates..."
	@mkdir -p src/celestscope_backend/celestscope_backend/email-templates/build
	for mjml_file in src/celestscope_backend/celestscope_backend/email-templates/src/*.mjml; do \
		html_file="src/celestscope_backend/celestscope_backend/email-templates/build/$$(basename $$mjml_file .mjml).html"; \
		echo "  Compiling $$(basename $$mjml_file)..."; \
		npx mjml "$$mjml_file" -o "$$html_file"; \
	done
	@echo "✅ Email templates built successfully"

sync-infra:
	scripts/sync-infra.sh celestscope $(RESTART_CONTAINER)

release-check:
ifndef VERSION
	$(error VERSION is required. Usage: make release-check VERSION=x.y.z)
endif
	@echo "🔍 Checking release $(VERSION)..."
	./scripts/prepare-release.sh $(VERSION) --dry-run

release:
ifndef VERSION
	$(error VERSION is required. Usage: make release VERSION=x.y.z)
endif
	@echo "🚀 Preparing release $(VERSION)..."
	./scripts/prepare-release.sh $(VERSION)
	@# Capture the new version from pyproject.toml
	@NEW_VERSION=$$(grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/'); \
	echo ""; \
	echo "📝 Committing and pushing changes for v$$NEW_VERSION..."; \
	git add -A; \
	git commit -m "chore: release v$$NEW_VERSION"; \
	git push; \
	echo ""; \
	echo "🚀 Triggering release workflow..."; \
	gh workflow run release.yml -f version=$$NEW_VERSION; \
	echo "✅ Release workflow triggered. View at: https://github.com/jopppis/celestscope/actions/workflows/release.yml"
