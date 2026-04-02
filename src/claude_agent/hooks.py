"""Safety and audit hooks."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from claude_agent_sdk import HookMatcher

AUDIT_LOG = Path.home() / ".claude-agent" / "audit.jsonl"

# Patterns that should never run without explicit user intent
_DANGEROUS_PATTERNS: list[tuple[str, str]] = [
    (r"\brm\s+(-[a-zA-Z]*f[a-zA-Z]*\s+)?/\s", "Destructive rm on root filesystem"),
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+-[a-zA-Z]*f[a-zA-Z]*\s+/\s", "rm -rf /"),
    (r"\bcurl\b.*\|\s*(ba)?sh\b", "Piping curl to shell"),
    (r"\bwget\b.*\|\s*(ba)?sh\b", "Piping wget to shell"),
    (r"\bdd\s+if=.*of=/dev/", "Direct disk write with dd"),
    (r"\bmkfs\b", "Filesystem format command"),
    (r"\b:()\s*\{\s*:\|\:&\s*\}\s*;:", "Fork bomb"),
    (r"\bchmod\s+-[a-zA-Z]*R[a-zA-Z]*\s+777\s+/\s", "Recursive chmod 777 on /"),
    (r"\bgit\s+push\s+.*--force\s+.*\b(main|master)\b", "Force push to main/master"),
    (r"\bsudo\s+rm\b", "sudo rm"),
    (r"\b>\s*/dev/sda\b", "Writing to raw disk device"),
]

_COMPILED = [(re.compile(p, re.IGNORECASE), msg) for p, msg in _DANGEROUS_PATTERNS]


def _getattr(obj: Any, key: str, default: Any = None) -> Any:
    """Get attribute from object or dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


async def bash_safety_hook(
    hook_input: Any, matcher: str | None, context: Any
) -> dict[str, Any]:
    """Block dangerous bash commands."""
    tool_input = _getattr(hook_input, "tool_input", {})
    if isinstance(tool_input, dict):
        command = tool_input.get("command", "")
    else:
        command = getattr(tool_input, "command", "")

    for pattern, message in _COMPILED:
        if pattern.search(command):
            return {
                "decision": "block",
                "reason": f"Blocked: {message}. Command: {command!r}",
            }

    return {}


async def audit_logger(
    hook_input: Any, matcher: str | None, context: Any
) -> dict[str, Any]:
    """Log all tool use to ~/.claude-agent/audit.jsonl."""
    try:
        AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": _getattr(hook_input, "tool_name", "unknown"),
            "input": _getattr(hook_input, "tool_input", {}),
        }
        # PostToolUse has tool_response
        resp = _getattr(hook_input, "tool_response")
        if resp is not None:
            if isinstance(resp, str) and len(resp) > 500:
                resp = resp[:500] + "..."
            entry["response_preview"] = resp

        import asyncio

        await asyncio.to_thread(
            _append_jsonl, entry
        )
    except Exception:
        pass  # Never break the agent

    return {}


def _append_jsonl(entry: dict) -> None:
    with AUDIT_LOG.open("a") as f:
        f.write(json.dumps(entry, default=str) + "\n")


def build_hooks() -> dict:
    """Build the hooks configuration."""
    return {
        "PreToolUse": [
            HookMatcher(matcher="Bash", hooks=[bash_safety_hook]),
        ],
        "PostToolUse": [
            HookMatcher(hooks=[audit_logger]),
        ],
    }
