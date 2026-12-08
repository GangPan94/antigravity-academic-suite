#!/usr/bin/env bash
# =============================================================================
# validate-setup.sh — Verify dependencies for the Antigravity academic workflow
#
# Run this after forking/cloning the repo to confirm your environment is ready.
# Exits 0 if all required tools (git, Python 3) are found; non-zero otherwise.
# =============================================================================

set -uo pipefail

# ANSI colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
RESET='\033[0m'

pass=0
warn=0
fail=0

echo ""
echo -e "${BOLD}Validating Antigravity Academic Workflow setup...${RESET}"
echo ""

check_required() {
    local name="$1"
    local cmd="$2"
    local install_url="$3"
    if command -v "$cmd" >/dev/null 2>&1; then
        echo -e "  ${GREEN}✓${RESET} $name found: $("$cmd" --version 2>&1 | head -n1)"
        pass=$((pass + 1))
    else
        echo -e "  ${RED}✗${RESET} $name NOT FOUND — install: ${install_url}"
        fail=$((fail + 1))
    fi
}

check_optional() {
    local name="$1"
    local cmd="$2"
    local install_url="$3"
    if command -v "$cmd" >/dev/null 2>&1; then
        echo -e "  ${GREEN}✓${RESET} $name found: $("$cmd" --version 2>&1 | head -n1)"
        pass=$((pass + 1))
    else
        echo -e "  ${YELLOW}⚠${RESET} $name not found (optional) — install: ${install_url}"
        warn=$((warn + 1))
    fi
}

echo -e "${BOLD}Required tools:${RESET}"
check_required "git"       "git"     "https://git-scm.com/downloads"
check_required "Python 3"  "python3" "https://python.org (needed for hooks & checkers)"
echo ""

echo -e "${BOLD}Antigravity harness:${RESET}"
if command -v antigravity >/dev/null 2>&1; then
    echo -e "  ${GREEN}✓${RESET} Antigravity CLI found: $(antigravity --version 2>&1 | head -n1)"
    pass=$((pass + 1))
elif command -v agy >/dev/null 2>&1; then
    echo -e "  ${GREEN}✓${RESET} Antigravity CLI (agy) found: $(agy --version 2>&1 | head -n1)"
    pass=$((pass + 1))
else
    echo -e "  ${BLUE}ℹ${RESET} Antigravity CLI not on PATH — fine if you use the Antigravity desktop/IDE app; docs: https://antigravity.google/docs/"
fi
echo ""

echo -e "${BOLD}Recommended / optional tools:${RESET}"
check_optional "XeLaTeX"     "xelatex" "https://tug.org/texlive/ (for Beamer /compile-latex)"
check_optional "Quarto"      "quarto"  "https://quarto.org/docs/get-started/ (for RevealJS /deploy)"
check_optional "R"           "R"       "https://www.r-project.org/ (for R scripts & /data-analysis)"
check_optional "pdf2svg"     "pdf2svg" "brew install pdf2svg / apt install pdf2svg (for /extract-tikz)"
check_optional "GitHub CLI"  "gh"      "https://cli.github.com/ (for PRs & /issues)"
# Browser slide QA (scripts/slide-qa.py) runs under SLIDE_QA_PYTHON, usually a venv.
sqa_py="${SLIDE_QA_PYTHON:-python3}"
if "$sqa_py" -c "import playwright" >/dev/null 2>&1; then
    echo -e "  ${GREEN}✓${RESET} Playwright (browser slide QA) found via $sqa_py"
    pass=$((pass + 1))
else
    echo -e "  ${YELLOW}⚠${RESET} Playwright not found (optional; browser slide QA) — python3 -m venv ~/.venvs/slide-qa && ~/.venvs/slide-qa/bin/pip install playwright, then export SLIDE_QA_PYTHON=~/.venvs/slide-qa/bin/python"
    warn=$((warn + 1))
fi
echo ""

echo -e "${BOLD}Git configuration:${RESET}"
if command -v git >/dev/null 2>&1; then
    git_name=$(git -C "$(dirname "$0")/.." config user.name 2>/dev/null || true)
    git_email=$(git -C "$(dirname "$0")/.." config user.email 2>/dev/null || true)
    if [ -n "$git_name" ] && [ -n "$git_email" ]; then
        echo -e "  ${GREEN}✓${RESET} git user: $git_name <$git_email>"
        pass=$((pass + 1))
    else
        echo -e "  ${YELLOW}⚠${RESET} git user.name / user.email not set"
        echo -e "    Run: git config --global user.name \"Your Name\""
        echo -e "    Run: git config --global user.email \"you@example.com\""
        warn=$((warn + 1))
    fi
else
    echo -e "  ${YELLOW}⚠${RESET} skipped — install git first (see required tools above)"
    warn=$((warn + 1))
fi
echo ""

echo -e "${BOLD}Antigravity hooks:${RESET}"
hook_dir="$(dirname "$0")/../.agents/hooks"
if [ -d "$hook_dir" ]; then
    non_exec=$(find "$hook_dir" -maxdepth 1 -name "*.sh" ! -perm -u+x 2>/dev/null | wc -l | tr -d ' ')
    if [ "$non_exec" -eq 0 ]; then
        echo -e "  ${GREEN}✓${RESET} All hook scripts are executable"
        pass=$((pass + 1))
    else
        echo -e "  ${YELLOW}⚠${RESET} $non_exec hook script(s) not executable"
        echo -e "    Fix: chmod +x .agents/hooks/*.sh"
        warn=$((warn + 1))
    fi
else
    echo -e "  ${YELLOW}⚠${RESET} .agents/hooks/ directory not found (are you in the project root?)"
    warn=$((warn + 1))
fi

echo ""
echo -e "${BOLD}Git pre-commit gate:${RESET}"
pchook="$(dirname "$0")/../.githooks/pre-commit"
if [ -f "$pchook" ]; then
    if [ -x "$pchook" ]; then
        echo -e "  ${GREEN}✓${RESET} .githooks/pre-commit is executable"
        pass=$((pass + 1))
    else
        echo -e "  ${YELLOW}⚠${RESET} .githooks/pre-commit is NOT executable — git silently skips it, disabling the gate"
        echo -e "    Fix: chmod +x .githooks/pre-commit  (or re-run ./scripts/install-hooks.sh)"
        warn=$((warn + 1))
    fi
    if command -v git >/dev/null 2>&1; then
        vs_top="$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel 2>/dev/null || true)"
        vs_hp="$(git -C "${vs_top:-.}" config --path --get core.hooksPath 2>/dev/null || true)"
        case "$vs_hp" in
            "")            vs_hp_abs="" ;;
            /*|[A-Za-z]:*) vs_hp_abs="$(cd "$vs_hp" 2>/dev/null && pwd -P)" ;;
            *)             vs_hp_abs="$(cd "$vs_top/$vs_hp" 2>/dev/null && pwd -P)" ;;
        esac
        vs_want="$(cd "$vs_top/.githooks" 2>/dev/null && pwd -P)"
        if [ -n "$vs_top" ] && [ -n "$vs_hp_abs" ] && [ "$vs_hp_abs" = "$vs_want" ]; then
            echo -e "  ${GREEN}✓${RESET} core.hooksPath → $vs_hp (gate active on every commit)"
        else
            echo -e "  ${YELLOW}⚠${RESET} pre-commit gate not activated — run ./scripts/install-hooks.sh"
            warn=$((warn + 1))
        fi
    fi
else
    echo -e "  ${YELLOW}⚠${RESET} .githooks/pre-commit not found"
    warn=$((warn + 1))
fi
echo ""

echo -e "${BOLD}Palette sync (LaTeX ↔ SCSS):${RESET}"
palette_script="$(dirname "$0")/check-palette-sync.sh"
if [ -x "$palette_script" ]; then
    if "$palette_script" >/dev/null 2>&1; then
        echo -e "  ${GREEN}✓${RESET} Preambles/header.tex ↔ Quarto/theme-template.scss agree on the core palette"
        pass=$((pass + 1))
    else
        echo -e "  ${YELLOW}⚠${RESET} Palette drift — run ./scripts/check-palette-sync.sh for details"
        warn=$((warn + 1))
    fi
else
    echo -e "  ${YELLOW}⚠${RESET} scripts/check-palette-sync.sh missing or not executable — skipping"
    warn=$((warn + 1))
fi
echo ""

echo -e "${BOLD}Summary:${RESET} ${GREEN}${pass} passed${RESET}, ${YELLOW}${warn} warnings${RESET}, ${RED}${fail} failed${RESET}"
echo ""

if [ "$fail" -gt 0 ]; then
    echo -e "${RED}Some required tools are missing.${RESET}"
    echo -e "${BOLD}Next:${RESET} install the missing required tool(s) listed above, then re-run this script."
    exit 1
fi

echo -e "${GREEN}Setup looks good!${RESET} Next steps:"
echo "  1. Open this folder in Google Antigravity (or run: antigravity)"
echo "  2. Run the onboarding wizard:  /onboard"
echo "  3. (Optional, for slides) Test demos:  /compile-latex HelloWorld  and  /deploy HelloWorld"
echo ""
exit 0
