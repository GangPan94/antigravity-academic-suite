#!/bin/bash
# Cross-platform desktop notification when Antigravity needs attention
# Triggers on: permission prompts, idle prompts, auth events
set -uo pipefail

INPUT="$(cat)"

MESSAGE="Antigravity needs attention"
TITLE="Antigravity"

if [ -n "$INPUT" ] && command -v jq >/dev/null 2>&1; then
    if parsed_message="$(printf '%s' "$INPUT" | jq -r '.message // "Antigravity needs attention"' 2>/dev/null)"; then
        [ -n "$parsed_message" ] && MESSAGE="$parsed_message"
    fi
    if parsed_title="$(printf '%s' "$INPUT" | jq -r '.title // "Antigravity"' 2>/dev/null)"; then
        [ -n "$parsed_title" ] && TITLE="$parsed_title"
    fi
fi

case "$(uname -s)" in
  Darwin)
    MESSAGE="${MESSAGE//\"/\\\"}"
    TITLE="${TITLE//\"/\\\"}"
    osascript -e "display notification \"$MESSAGE\" with title \"$TITLE\"" 2>/dev/null
    ;;
  Linux)
    if command -v notify-send &>/dev/null; then
      notify-send "$TITLE" "$MESSAGE" 2>/dev/null
    else
      echo "[$TITLE] $MESSAGE" >&2
    fi
    ;;
  MINGW*|MSYS*|CYGWIN*)
    body="$(printf '%s: %s' "$TITLE" "$MESSAGE" | tr -d '\000-\037\177')"
    body="${body//\\/\\\\}"
    body="${body//\"/\\\"}"
    printf '{"terminalSequence":"\\u001b]9;%s\\u0007"}\n' "$body"
    ;;
  *)
    echo "[$TITLE] $MESSAGE" >&2
    ;;
esac
exit 0
