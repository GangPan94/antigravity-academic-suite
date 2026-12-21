#!/usr/bin/env python3
"""
Secret & Credential File Guard (PreToolUse)

Blocks built-in file tools (`read_file`, `write_file`, `edit_file`, plus Antigravity
IDE file step names) from reading, writing, or editing local secret and credential
files so plaintext secrets never enter model context or session transcripts during
unattended runs.

Blocked targets:
  - `.env` and `.env.*` (except safe templates: `.env.example`, `.env.sample`,
    `.env.template`, `.env.dist`, `.env.defaults`, and `*.example` / `*.sample` /
    `*.template`)
  - Credential dotfiles: `.pgpass`, `.netrc`, `.npmrc`, `.pypirc`
  - SSH / cloud credential paths: `.ssh/*` (except `known_hosts*` and `*.pub`),
    `.aws/credentials`, `.config/gh/hosts.yml`
  - Private key files: `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`, and
    `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.keystore`

Escape hatch: ALLOW_SECRET_FILE_ACCESS=1 in the session environment.

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import PurePosixPath

FILE_TOOLS = {
    "read_file",
    "write_file",
    "edit_file",
    "view_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
}

SAFE_ENV_NAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
    ".env.defaults",
}
SAFE_TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")

SECRET_DOTFILES = {".pgpass", ".netrc", ".npmrc", ".pypirc"}
PRIVATE_KEY_NAMES = {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa"}
PRIVATE_KEY_EXTS = (".pem", ".key", ".p12", ".pfx", ".keystore")


def deny(reason: str) -> None:
    json.dump({"decision": "deny", "reason": reason}, sys.stdout)


def classify_secret_path(raw_path: str) -> str | None:
    norm = raw_path.strip().replace("\\", "/")
    if not norm:
        return None
    p = PurePosixPath(norm)
    name = p.name.lower()
    parts = [seg.lower() for seg in p.parts if seg not in ("", ".")]
    if not name:
        return None

    if name == ".env" or name.startswith(".env."):
        if name in SAFE_ENV_NAMES or name.endswith(SAFE_TEMPLATE_SUFFIXES):
            return None
        return f"environment file '{p.name}'"

    if name in SECRET_DOTFILES:
        return f"credential file '{p.name}'"

    if ".ssh" in parts:
        idx = len(parts) - 1 - parts[::-1].index(".ssh")
        tail = parts[idx + 1 :]
        if not tail:
            return "SSH directory '.ssh'"
        if name.startswith("known_hosts") or name.endswith(".pub"):
            return None
        return f"SSH file '{'/'.join(p.parts[idx:])}'"

    for i in range(len(parts) - 1):
        if parts[i] == ".aws" and parts[i + 1] == "credentials":
            return "AWS credentials file '.aws/credentials'"
    for i in range(len(parts) - 2):
        if parts[i] == ".config" and parts[i + 1] == "gh" and parts[i + 2] == "hosts.yml":
            return "GitHub CLI token file '.config/gh/hosts.yml'"

    if name in PRIVATE_KEY_NAMES:
        return f"SSH private key '{p.name}'"

    if name.endswith(PRIVATE_KEY_EXTS) and not name.endswith(SAFE_TEMPLATE_SUFFIXES):
        return f"private key/certificate file '{p.name}'"

    return None


def main() -> int:
    if os.environ.get("ALLOW_SECRET_FILE_ACCESS", "").strip() == "1":
        return 0
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall")
    if not isinstance(tool_call, dict):
        return 0
    tool = tool_call.get("name") or ""
    if tool not in FILE_TOOLS:
        return 0

    args = tool_call.get("args")
    if not isinstance(args, dict):
        return 0
    fp = args.get("Path") or args.get("path") or args.get("TargetFile") or ""
    if not isinstance(fp, str) or not fp.strip():
        return 0

    matched = classify_secret_path(fp)
    if matched:
        deny(
            f"Blocked by secret-file-guard: direct agent file access to {matched} is denied "
            "so plaintext secrets do not enter model context or session transcripts. "
            "Use `.env.example` for variable names, or manage credentials in your terminal / "
            "Antigravity plugin accounts. (Override: ALLOW_SECRET_FILE_ACCESS=1.)"
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
