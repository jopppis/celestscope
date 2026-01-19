#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

usage() {
    echo "Usage: $0 <version> [options]"
    echo ""
    echo "Prepare a release by updating version numbers and validating changelog."
    echo ""
    echo "Arguments:"
    echo "  version   Version number in semver format (e.g., 0.1.0, 1.0.0)"
    echo ""
    echo "Options:"
    echo "  --dry-run    Show what would be changed without making changes"
    echo "  --ci         Non-interactive mode (skip confirmation prompt)"
    echo "  --changelog  Output only the changelog notes for this version (for CI)"
    echo ""
    echo "Example:"
    echo "  $0 0.2.0"
    echo "  $0 0.2.0 --dry-run"
    echo "  $0 0.2.0 --ci"
    echo "  $0 0.2.0 --changelog"
    exit 1
}

if [ $# -lt 1 ]; then
    usage
fi

VERSION="$1"
shift

DRY_RUN=false
CI_MODE=false
CHANGELOG_ONLY=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --ci)
            CI_MODE=true
            shift
            ;;
        --changelog)
            CHANGELOG_ONLY=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            usage
            ;;
    esac
done

if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo -e "${RED}Error: Version must be in format X.Y.Z (e.g., 0.1.0, 1.0.0)${NC}" >&2
    exit 1
fi

extract_changelog() {
    sed -n "/^## \[$VERSION\]/,/^## \[/p" CHANGELOG.md | sed '1d;$d'
}

if [ "$CHANGELOG_ONLY" = true ]; then
    if ! grep -q "## \[$VERSION\]" CHANGELOG.md; then
        echo "Error: CHANGELOG.md does not contain an entry for version $VERSION" >&2
        exit 1
    fi
    extract_changelog
    exit 0
fi

echo -e "${GREEN}Preparing release v$VERSION${NC}"
echo ""

if git rev-parse "v$VERSION" >/dev/null 2>&1; then
    echo -e "${RED}Error: Tag v$VERSION already exists${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Tag v$VERSION does not exist"

if ! grep -q "## \[$VERSION\]" CHANGELOG.md; then
    echo -e "${RED}Error: CHANGELOG.md does not contain an entry for version $VERSION${NC}"
    echo ""
    echo "Please add a changelog entry. Template:"
    echo ""
    echo "## [$VERSION] - $(date +%Y-%m-%d)"
    echo ""
    echo "### Added"
    echo "- New features..."
    echo ""
    echo "### Changed"
    echo "- Changes..."
    echo ""
    echo "### Fixed"
    echo "- Bug fixes..."
    exit 1
fi
echo -e "${GREEN}✓${NC} Changelog entry found for v$VERSION"

echo ""
echo -e "${YELLOW}Changelog for v$VERSION:${NC}"
echo "----------------------------------------"
extract_changelog
echo "----------------------------------------"
echo ""

CURRENT_BACKEND_VERSION=$(grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/')
CURRENT_FRONTEND_VERSION=$(grep '"version"' src/skyglass_frontend/package.json | head -1 | sed 's/.*"version": "\(.*\)".*/\1/')

echo "Current versions:"
echo "  Backend (pyproject.toml):  $CURRENT_BACKEND_VERSION"
echo "  Frontend (package.json):   $CURRENT_FRONTEND_VERSION"
echo ""
echo "New version: $VERSION"
echo ""

if [ "$DRY_RUN" = true ]; then
    echo -e "${YELLOW}[DRY RUN] Would make the following changes:${NC}"
    echo "  - Update pyproject.toml version to $VERSION"
    echo "  - Update src/skyglass_frontend/package.json version to $VERSION"
    echo "  - Update CHANGELOG.md unreleased link"
    echo ""
    echo -e "${YELLOW}To apply changes, run without --dry-run${NC}"
    exit 0
fi

if [ "$CI_MODE" = false ]; then
    read -p "Proceed with version update? (y/N) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 1
    fi
fi

echo "Updating pyproject.toml..."
sed -i "s/^version = \".*\"/version = \"$VERSION\"/" pyproject.toml

echo "Updating package.json..."
cd src/skyglass_frontend
npm version "$VERSION" --no-git-tag-version
cd "$PROJECT_ROOT"

echo "Updating CHANGELOG.md links..."
sed -i "s|\[Unreleased\]: https://github.com/jopppis/skyglass/compare/v.*\.\.\.HEAD|\[Unreleased\]: https://github.com/jopppis/skyglass/compare/v$VERSION...HEAD|" CHANGELOG.md

echo ""
echo -e "${GREEN}✓ Version updated to $VERSION${NC}"

if [ "$CI_MODE" = false ]; then
    echo ""
    echo "Next steps:"
    echo "  1. Review the changes: git diff"
    echo "  2. Commit the changes: git add -A && git commit -m 'chore: release v$VERSION'"
    echo "  3. Push to main: git push"
    echo "  4. Create the release via GitHub Actions workflow or manually:"
    echo "     - Go to Actions > Release > Run workflow"
    echo "     - Or create a tag: git tag -a v$VERSION -m 'Release v$VERSION' && git push origin v$VERSION"
fi
