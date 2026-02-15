.PHONY: help backend-install backend-pre-commit backend-lint backend-type-check backend-test backend-test-cov generate-client generate-icons clean down build watch rewatch frontend-dev frontend-build frontend-lint frontend-type-check frontend-test frontend-preview email-templates backup backup-list backup-restore sync-infra release-check release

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
	@echo "  backup             Run backup (ENV=local|remote)"
	@echo "  backup-list        List snapshots (ENV=local|remote|local-s3|remote-s3)"
	@echo "  backup-restore     Restore a snapshot (ENV=local|remote|local-s3|remote-s3, SNAPSHOT=<id>)"
	@echo "  sync-infra         Sync and restart infra (RESTART_CONTAINER=all|grafana|prometheus|traefik|backup)"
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

# Backup targets — ENV controls where to run and which restic repo to use
#   local      = local container volume
#   remote     = remote server container volume
#   local-s3   = S3 repo from local
#   remote-s3  = S3 repo from remote server

backup:
ifndef ENV
	$(error ENV is required. Usage: make backup ENV=local|remote)
endif
ifeq ($(ENV),remote)
	@echo "💾 Running backup on remote server..."
	ssh celestscope "cd /home/celestscope/backup && docker compose exec backup backup.sh"
else ifeq ($(ENV),local)
	@echo "💾 Running backup locally (skipping S3)..."
	cd backup && docker compose exec backup backup.sh --skip-s3
else
	$(error backup only supports ENV=local|remote. Backup always writes to both container volume and S3.)
endif

backup-list:
ifndef ENV
	$(error ENV is required. Usage: make backup-list ENV=local|remote|local-s3|remote-s3)
endif
ifeq ($(ENV),remote-s3)
	@echo "📋 Listing backup snapshots from S3 (remote)..."
	ssh celestscope "cd /home/celestscope/backup && docker compose exec backup restic-s3.sh snapshots"
else ifeq ($(ENV),local-s3)
	@echo "📋 Listing backup snapshots from S3 (local)..."
	cd backup && docker compose exec backup restic-s3.sh snapshots
else ifeq ($(ENV),remote)
	@echo "📋 Listing backup snapshots on remote server..."
	ssh celestscope "cd /home/celestscope/backup && docker compose exec backup restic snapshots"
else ifeq ($(ENV),local)
	@echo "📋 Listing backup snapshots locally..."
	cd backup && docker compose exec backup restic snapshots
else
	$(error backup-list only supports ENV=local|remote|local-s3|remote-s3)
endif

backup-restore:
ifndef ENV
	$(error ENV is required. Usage: make backup-restore ENV=local|remote|local-s3|remote-s3 SNAPSHOT=<id>)
endif
ifndef SNAPSHOT
	$(error SNAPSHOT is required. Usage: make backup-restore ENV=local|remote|local-s3|remote-s3 SNAPSHOT=<id>)
endif
ifeq ($(ENV),remote-s3)
	@echo "♻️  Restoring snapshot $(SNAPSHOT) from S3 (remote)..."
	ssh celestscope "cd /home/celestscope/backup && docker compose exec backup restore.sh --s3 $(SNAPSHOT)"
else ifeq ($(ENV),local-s3)
	@echo "♻️  Restoring snapshot $(SNAPSHOT) from S3 (local)..."
	cd backup && docker compose exec backup restore.sh --s3 $(SNAPSHOT)
else ifeq ($(ENV),remote)
	@echo "♻️  Restoring snapshot $(SNAPSHOT) on remote..."
	ssh celestscope "cd /home/celestscope/backup && docker compose exec backup restore.sh $(SNAPSHOT)"
else ifeq ($(ENV),local)
	@echo "♻️  Restoring snapshot $(SNAPSHOT) locally..."
	cd backup && docker compose exec backup restore.sh $(SNAPSHOT)
else
	$(error backup-restore only supports ENV=local|remote|local-s3|remote-s3)
endif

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
