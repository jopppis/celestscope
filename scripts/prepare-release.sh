#!/bin/bash
set -eo pipefail

# ==============================================================================
# Release Automation Script
# ==============================================================================
#
# Usage: ./scripts/prepare-release.sh <version> [options]
#
# This script automates the local preparation steps for a new release.
# It performs the following actions:
#   1. Validates the version number format (X.Y.Z).
#   2. Checks that the git tag does not already exist.
#   3. Ensures there are unreleased changes in CHANGELOG.md.
#   4. Moves content from [Unreleased] to a new version section in CHANGELOG.md.
#   5. Updates version numbers in pyproject.toml and package.json.
#   6. Updates comparison links in CHANGELOG.md.
#   7. Syncs lock files.
#
# Options:
#   --dry-run    Simulate the changes without modifying files.
#   --ci         Run in non-interactive mode.
#   --changelog  Extract and output only the changelog notes (used by CI).
# ==============================================================================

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
    echo "Automate the local preparation steps for a new release."
    echo ""
    echo "Arguments:"
    echo "  version   Version number in semver format (e.g., 0.1.0, 1.0.0)"
    echo ""
    echo "Options:"
    echo "  --dry-run    Simulate the changes without modifying files."
    echo "  --ci         Run in non-interactive mode."
    echo "  --changelog  Extract and output only the changelog notes (used by CI)."
    echo ""
    echo "Example:"
    echo "  $0 0.2.0"
    echo "  $0 0.2.0 --dry-run"
    echo "  $0 0.2.0 --ci"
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

# Get current version from pyproject.toml
CURRENT_VERSION=$(grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/')

increment_version() {
  local version=$1
  local mode=$2

  IFS='.' read -r -a parts <<< "$version"
  local major="${parts[0]}"
  local minor="${parts[1]}"
  local patch="${parts[2]}"

  case "$mode" in
    major)
      major=$((major + 1))
      minor=0
      patch=0
      ;;
    minor)
      minor=$((minor + 1))
      patch=0
      ;;
    patch)
      patch=$((patch + 1))
      ;;
  esac
  echo "$major.$minor.$patch"
}

if [[ "$VERSION" == "patch" || "$VERSION" == "minor" || "$VERSION" == "major" ]]; then
    echo "Current version: $CURRENT_VERSION"
    VERSION=$(increment_version "$CURRENT_VERSION" "$VERSION")
    echo "Calculated next version: $VERSION"
fi

if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo -e "${RED}Error: Version must be in format X.Y.Z (e.g., 0.1.0, 1.0.0) or patch/minor/major${NC}" >&2
    exit 1
fi

# Extracts the changelog entry for a specific version.
# Used by the CI workflow to get the release notes for the GitHub Release body.
extract_changelog() {
    local ver="$1"
    sed -n "/^## \[$ver\]/,/^## \[/p" CHANGELOG.md | sed '1d;$d'
}

extract_unreleased_raw() {
    sed -n '/^## \[Unreleased\]/,/^## \[/p' CHANGELOG.md | sed '1d;$d'
}

# Extracts the raw content from the [Unreleased] section of CHANGELOG.md
extract_unreleased() {
    # Extract unreleased content and remove empty sections
    local content
    content=$(extract_unreleased_raw)

    # Use awk to intelligently filter out headers (like "### Added") that have no content under them.
    # It buffers the header and only prints it if there is actual content following it.
    echo "$content" | awk '
    /^### / {
        header = $0
        next
    }
    /^$/ { next }
    {
        if (header != "") {
            if (found_content) print ""
            print header
            print ""
            header = ""
            found_content = 1
        }
        print
    }
    '
}

has_unreleased_content() {
    local content
    content=$(extract_unreleased)
    # Check if there's any content after removing empty lines and headers
    echo "$content" | grep -v '^###' | grep -v '^$' | grep -q '.' 2>/dev/null
}

# For --changelog flag, extract from existing version
if [ "$CHANGELOG_ONLY" = true ]; then
    if grep -q "## \[$VERSION\]" CHANGELOG.md; then
        extract_changelog "$VERSION"
    else
        # Version doesn't exist yet, extract unreleased
        extract_unreleased
    fi
    exit 0
fi

echo -e "${GREEN}Preparing release v$VERSION${NC}"
echo ""

# Check if tag exists
if git rev-parse "v$VERSION" >/dev/null 2>&1; then
    echo -e "${RED}Error: Tag v$VERSION already exists${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Tag v$VERSION does not exist"

# Check if local branch is up-to-date with remote
BRANCH=$(git branch --show-current)
if [ -z "$BRANCH" ]; then
    BRANCH="${GITHUB_REF_NAME:-}"
fi
if [ -z "$BRANCH" ]; then
    echo -e "${RED}Error: Could not determine branch name. Set GITHUB_REF_NAME in CI or check out a branch locally.${NC}"
    exit 1
fi
echo "Fetching from origin..."
git fetch origin "$BRANCH" --quiet
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse "origin/$BRANCH")
if [ "$LOCAL" != "$REMOTE" ]; then
    BEHIND=$(git rev-list --count HEAD.."origin/$BRANCH")
    if [ "$BEHIND" -gt 0 ]; then
        echo -e "${RED}Error: Local branch '$BRANCH' is $BEHIND commit(s) behind origin/$BRANCH${NC}"
        echo -e "Run ${YELLOW}git pull --rebase${NC} before releasing."
        exit 1
    fi
fi
echo -e "${GREEN}✓${NC} Branch $BRANCH is up-to-date with origin"

# Check if version already exists in changelog
if grep -q "## \[$VERSION\]" CHANGELOG.md; then
    echo -e "${RED}Error: Version $VERSION already exists in CHANGELOG.md${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Version $VERSION not in changelog"

# Check for unreleased content
if ! has_unreleased_content; then
    echo -e "${RED}Error: No content in [Unreleased] section${NC}"
    echo ""
    echo "Add changes to CHANGELOG.md under [Unreleased] before releasing."
    echo "Example:"
    echo ""
    echo "## [Unreleased]"
    echo ""
    echo "### Added"
    echo "- New feature description"
    exit 1
fi
echo -e "${GREEN}✓${NC} Found unreleased content"

UNRELEASED_CONTENT=$(extract_unreleased)
TODAY=$(date +%Y-%m-%d)

echo ""
echo -e "${YELLOW}Changes to be released as v$VERSION:${NC}"
echo "----------------------------------------"
echo "$UNRELEASED_CONTENT"
echo "----------------------------------------"
echo ""

CURRENT_BACKEND_VERSION=$(grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/')
CURRENT_FRONTEND_VERSION=$(grep '"version"' src/celestscope_frontend/package.json | head -1 | sed 's/.*"version": "\(.*\)".*/\1/')

echo "Current versions:"
echo "  Backend (pyproject.toml):  $CURRENT_BACKEND_VERSION"
echo "  Frontend (package.json):   $CURRENT_FRONTEND_VERSION"
echo ""
echo "New version: $VERSION"
echo ""

if [ "$DRY_RUN" = true ]; then
    echo -e "${YELLOW}[DRY RUN] Would make the following changes:${NC}"
    echo "  - Move [Unreleased] content to [$VERSION] - $TODAY"
    echo "  - Update pyproject.toml version to $VERSION"
    echo "  - Update src/celestscope_frontend/package.json version to $VERSION"
    echo "  - Update CHANGELOG.md links"
    echo ""
    echo -e "${YELLOW}To apply changes, run without --dry-run${NC}"
    exit 0
fi

if [ "$CI_MODE" = false ]; then
    read -p "Proceed with release? (y/N) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 1
    fi
fi

echo "Updating CHANGELOG.md..."

# Create the new version section
EMPTY_UNRELEASED="## [Unreleased]

### Added

### Changed

### Deprecated

### Removed

### Fixed

### Security"

NEW_VERSION_SECTION="## [$VERSION] - $TODAY
$UNRELEASED_CONTENT"

# Use awk to replace unreleased section and insert new version
awk -v empty="$EMPTY_UNRELEASED" -v new_ver="$NEW_VERSION_SECTION" '
/^## \[Unreleased\]/ {
    print empty
    print ""
    print new_ver
    # Skip until next version section
    while ((getline line) > 0) {
        if (line ~ /^## \[[0-9]/) {
            print ""
            print line
            break
        }
    }
    next
}
{ print }
' CHANGELOG.md > CHANGELOG.md.tmp && mv CHANGELOG.md.tmp CHANGELOG.md

# Update links at bottom
# First, get the previous version from the file (match only digits and literal dots, not the ... separator)
PREV_VERSION=$(grep '\[Unreleased\]:' CHANGELOG.md | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1 | sed 's/^v//')

# Update unreleased link to compare against new version
sed -i "s|\[Unreleased\]: https://github.com/jopppis/celestscope/compare/v.*\.\.\.HEAD|\[Unreleased\]: https://github.com/jopppis/celestscope/compare/v$VERSION...HEAD|" CHANGELOG.md

# Add new version link if not exists
if ! grep -q "^\[$VERSION\]:" CHANGELOG.md; then
    if [ -n "$PREV_VERSION" ]; then
        # Add link comparing to previous version
        sed -i "/^\[Unreleased\]:/a [$VERSION]: https://github.com/jopppis/celestscope/compare/v$PREV_VERSION...v$VERSION" CHANGELOG.md
    else
        # First release, link to tag
        sed -i "/^\[Unreleased\]:/a [$VERSION]: https://github.com/jopppis/celestscope/releases/tag/v$VERSION" CHANGELOG.md
    fi
fi

echo "Updating pyproject.toml..."
sed -i "s/^version = \".*\"/version = \"$VERSION\"/" pyproject.toml

echo "Syncing uv.lock..."
uv lock

echo "Updating package.json..."
cd src/celestscope_frontend
npm version "$VERSION" --no-git-tag-version
cd "$PROJECT_ROOT"

echo ""
echo -e "${GREEN}✓ Release v$VERSION prepared${NC}"

if [ "$CI_MODE" = false ]; then
    echo ""
    echo "Review changes with: git diff"
fi
