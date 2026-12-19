#!/usr/bin/env bash
# Flags SUPERSEDED Antigravity model versions that are presented as CURRENT in the
# template's user-facing surfaces. The single source of truth is the
# `<!-- CURRENT: ... -->` marker in .agents/references/model-versions.md.
#
# Historical references (CHANGELOG.md is excluded entirely) and explicit
# "prior generation" / comparison / "or later" lines are allowed via markers.
# Rendered HTML is derived from the .qmd, so we scan the source, not the HTML.
#
# Exit codes: 0 = clean, 1 = drift detected, 2 = internal error.
set -uo pipefail

REPO="$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)"
if [ -z "$REPO" ] || [ ! -d "$REPO" ]; then
    echo "check-model-versions: cannot resolve repo root" >&2
    exit 2
fi

SSOT="$REPO/.agents/references/model-versions.md"
if [ ! -f "$SSOT" ]; then
    echo "check-model-versions: SSoT missing: $SSOT" >&2
    exit 2
fi

CURRENT_LINE="$(grep -E "<!-- CURRENT:" "$SSOT" | head -1)"
if [ -z "$CURRENT_LINE" ]; then
    echo "check-model-versions: no '<!-- CURRENT: ... -->' marker in $SSOT" >&2
    exit 2
fi

# Extract current models from the marker (separated by |)
IFS='|' read -r -a CURRENT_MODELS_RAW <<< "$(echo "$CURRENT_LINE" | sed -E 's/.*<!-- CURRENT: *//; s/ *-->.*//')"
CURRENT_MODELS=()
for model in "${CURRENT_MODELS_RAW[@]}"; do
    trimmed="$(echo "$model" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    if [ -n "$trimmed" ]; then
        CURRENT_MODELS+=("$trimmed")
    fi
done

# Current-state surfaces to scan (sources; rendered HTML is derived from the qmd).
SURFACES=(
    "README.md"
    "GEMINI.md"
    "TROUBLESHOOTING.md"
    "MEMORY.md"
    "guide/workflow-guide.qmd"
    "docs/index.html"
    ".agents/rules/model-routing.md"
    ".agents/scripts/statusline.sh"
)

# A line is allowed to name an older version if it carries one of these markers.
ALLOW='prior generation|prior gen|retire|migrat|historical|deprecat|was:|was |or later|rolling out|GA 2026-0|beta|model-allow'

drift=0
for f in "${SURFACES[@]}"; do
    [ -f "$REPO/$f" ] || continue
    while IFS=: read -r lineno text; do
        # Find all gemini/orchestrator model mentions in the line
        matches=$(python3 -c "
import sys, re
line = sys.argv[1]
patterns = [
    r'gemini-(?:[0-9]+(?:\.[0-9]+)?-[a-z0-9-]+|(?:carbon|argon|neon|helium|hydrogen)(?:-[a-z0-9-]+)?)(?: ?\([A-Za-z]+\))?',
    r'Gemini (?:(?:[0-9]+(?:\.[0-9]+)? )?(?:Carbon|Argon|Neon|Helium|Hydrogen)|[0-9]+(?:\.[0-9]+)? (?:Flash|Pro))(?: \([A-Za-z]+\))?',
    r'Orchestrator \((?:Carbon|Argon|Neon)\)',
]
for pat in patterns:
    for m in re.findall(pat, line):
        print(m)
" "$text" 2>/dev/null || true)
        
        while IFS= read -r matched; do
            [ -z "$matched" ] && continue
            # Check if it matches any of the current models
            is_current=0
            for curr in "${CURRENT_MODELS[@]}"; do
                if [ "$matched" = "$curr" ] || [ "$(echo "$matched" | tr -d ' ')" = "$(echo "$curr" | tr -d ' ')" ]; then
                    is_current=1
                    break
                fi
            done
            [ "$is_current" -eq 1 ] && continue                 # names the current version → fine
            echo "$text" | grep -qiE "$ALLOW" && continue       # allow-marked line → fine
            echo "  $f:$lineno  presents '$matched' (current models are: $(IFS=','; echo "${CURRENT_MODELS[*]}"))" >&2
            echo "      → $(echo "$text" | sed -E 's/^[[:space:]]+//' | cut -c1-110)" >&2
            drift=1
        done <<< "$matches"
    done < <(grep -nE "gemini-([0-9]+(\.[0-9]+)?-[a-z0-9-]+|(carbon|argon|neon|helium|hydrogen)(-[a-z0-9-]+)?)|Gemini (([0-9]+(\.[0-9]+)? )?(Carbon|Argon|Neon|Helium|Hydrogen)|[0-9]+(\.[0-9]+)? (Flash|Pro))|Orchestrator \((Carbon|Argon|Neon)\)" "$REPO/$f")
done

# Enforce fast-tier (Helium / legacy Hydrogen) >= medium floor: disallow Low / Minimal
FAST_LOW_ALLOW='never|disallowed|banned|do not|below medium|model-allow'
FAST_SCAN_FILES=()
for f in "${SURFACES[@]}" ".agents/references/agent-fleet.md"; do
    [ -f "$REPO/$f" ] && FAST_SCAN_FILES+=("$REPO/$f")
done
for f in "$REPO"/.agents/agents/*.md; do
    [ -f "$f" ] && FAST_SCAN_FILES+=("$f")
done
for target in "${FAST_SCAN_FILES[@]}"; do
    rel="${target#"$REPO/"}"
    while IFS=: read -r lineno text; do
        echo "$text" | grep -qiE "$FAST_LOW_ALLOW" && continue
        echo "  $rel:$lineno  uses disallowed sub-medium Helium/Hydrogen tier (must be >= medium)" >&2
        echo "      → $(echo "$text" | sed -E 's/^[[:space:]]+//' | cut -c1-110)" >&2
        drift=1
    done < <(grep -niE "gemini-(4-)?(helium|hydrogen)-(low|minimal)|Gemini (4 )?(Helium|Hydrogen) \((Low|Minimal)\)" "$target")
done

# Superlative drift: "newest model" / "most capable" claims are SEMANTIC, not
# version strings. Flag any superlative line that names a non-top tier (pro or low)
# without mentioning the top tier (high) and without an allow-marker.
TOP_TIER="${CURRENT_MODELS[0]}"  # Orchestrator (Carbon)
for f in "${SURFACES[@]}"; do
    [ -f "$REPO/$f" ] || continue
    while IFS=: read -r lineno text; do
        # Shield / ignore if it already credits the top tier
        echo "$text" | grep -qiF "$TOP_TIER" && continue
        # Ignore tier-relative superlative
        echo "$text" | grep -qiE "newest (pro|low)" && continue
        # Only flag lines naming a versioned tier
        echo "$text" | grep -qiE "gemini-([0-9]+(\.[0-9]+)?-[a-z0-9-]+|(carbon|argon|neon|helium|hydrogen)(-[a-z0-9-]+)?)|Gemini (([0-9]+(\.[0-9]+)? )?(Carbon|Argon|Neon|Helium|Hydrogen)|[0-9]+(\.[0-9]+)? (Flash|Pro))|Orchestrator \((Carbon|Argon|Neon)\)" || continue
        # Explicit escape via inline comment
        echo "$text" | grep -q "model-allow" && continue
        echo "  $f:$lineno  superlative claim may be stale (top tier is now '$TOP_TIER'):" >&2
        echo "      → $(echo "$text" | sed -E 's/^[[:space:]]+//' | cut -c1-110)" >&2
        drift=1
    done < <(grep -niE "newest|most capable" "$REPO/$f")
done

if [ "$drift" -ne 0 ]; then
    echo "" >&2
    echo "MODEL-VERSION DRIFT: a superseded version is presented as current." >&2
    echo "Fix the surface to name the current version, or add an allow-marker" >&2
    echo "(e.g. 'prior generation', 'or later', a comparison) if the mention is intentional." >&2
    echo "Source of truth: .agents/references/model-versions.md" >&2
    exit 1
fi

exit 0
