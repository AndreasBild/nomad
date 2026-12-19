#!/usr/bin/env python3
"""
Antigravity PreToolUse Lifecycle Guard for Nomad.
Enforces:
1. Secret protection (blocks read/edit/write and git add on .env*, *.pem, *.p12).
2. Bounded reads on minified vendor bundles and archives.
3. Branch protection (blocks edit_file, write_file inside repo, git commit, and git push on `master`).
4. Working tree hygiene (blocks `git add .`, `git add -A`, `git add --all`).
"""
import json
import os
import re
import subprocess
import sys

SECRET_PATTERNS = (
    re.compile(r"(?:^|/)\.env(?:\.(?!example$).+)?$", re.IGNORECASE),
    re.compile(r"\.(?:pem|p12)$", re.IGNORECASE),
)

VENDOR_OR_ARCHIVE_SUFFIXES = (
    "css/bootstrap.min.css",
    "js/bootstrap.bundle.min.js",
    "css/aos.css",
    "js/aos.js",
)

ARCHIVE_REGEX = re.compile(r"\.(?:zip|tar\.gz)$", re.IGNORECASE)

GIT_ADD_SECRET_REGEX = re.compile(
    r"(?:^|[;&|]\s*)git\s+add\b[^;&|]*(?:"
    r"(?:^|\s|[\"'/])\.env(?:\.(?!example\b)|\s|[\"']|$)|"
    r"\.(?:pem|p12)\b"
    r")",
    re.IGNORECASE,
)


def allow() -> None:
    print(json.dumps({"decision": "allow"}))
    sys.exit(0)


def deny(reason: str) -> None:
    print(json.dumps({"decision": "deny", "reason": reason}))
    sys.exit(0)


def get_branch(cwd: str) -> str:
    for cmd in (
        ["git", "symbolic-ref", "--short", "HEAD"],
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
    ):
        try:
            out = subprocess.check_output(
                cmd,
                cwd=cwd,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2,
            ).strip()
            if out:
                return out
        except Exception:
            continue
    return ""


def normalize_path(path: str) -> str:
    return path.replace("\\", "/")


def is_secret_path(path: str) -> bool:
    norm = normalize_path(path)
    return any(p.search(norm) for p in SECRET_PATTERNS)


def is_vendor_or_archive(path: str) -> bool:
    norm = normalize_path(path)
    if any(norm.endswith(suffix) for suffix in VENDOR_OR_ARCHIVE_SUFFIXES):
        return True
    return bool(ARCHIVE_REGEX.search(norm))


def is_in_repo(path: str, cwd: str) -> bool:
    if not path:
        return False
    try:
        repo_root = os.path.realpath(cwd)
        target = path if os.path.isabs(path) else os.path.join(repo_root, path)
        real_target = os.path.realpath(target)
        return real_target == repo_root or real_target.startswith(repo_root + os.sep)
    except Exception:
        return False


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        allow()

    tool_call = payload.get("toolCall") or {}
    tool_name = tool_call.get("name", "")
    args = tool_call.get("args") or {}
    cwd = payload.get("cwd") or os.getcwd()

    if tool_name == "read_file":
        path = str(args.get("Path", ""))
        if is_secret_path(path):
            deny(
                "Secret Protection Invariant: Never read credential/secret files into agent context."
            )
        if is_vendor_or_archive(path):
            start = args.get("StartLine")
            end = args.get("EndLine")
            if start is None or end is None:
                deny(
                    "Context Boundary Invariant: Do not read minified vendor bundles or archives "
                    "in full. Specify StartLine and EndLine (<= 150 lines) or inspect custom files."
                )
            try:
                if int(end) - int(start) > 150:
                    deny(
                        "Context Boundary Invariant: Line slice exceeds 150 lines. "
                        "Request a narrower StartLine/EndLine range."
                    )
            except (TypeError, ValueError):
                pass

    elif tool_name in ("edit_file", "write_file"):
        path = str(args.get("Path", ""))
        if is_secret_path(path):
            deny(
                "Secret Protection Invariant: Never modify credential/secret files via agent tools."
            )
        if is_in_repo(path, cwd) and get_branch(cwd) == "master":
            deny(
                "Branch Protection Invariant: Direct file edits on `master` are forbidden. "
                "Checkout an isolated feat/*, fix/*, or chore/* branch first."
            )

    elif tool_name == "run_command":
        cmd = str(args.get("CommandLine", ""))
        if re.search(r"(?:^|[;&|]\s*)git\s+add\s+(?:\.|-A|--all)(?:\s|$|[;&|])", cmd):
            deny(
                "Working Tree Hygiene Invariant: Never run `git add .` or `git add -A`. "
                "Stage only task-specific files."
            )
        if GIT_ADD_SECRET_REGEX.search(cmd):
            deny(
                "Secret Protection Invariant: Never stage credential/secret files "
                "(`.env*`, `*.pem`, `*.p12`) into git."
            )
        if re.search(r"(?:^|[;&|]\s*)git\s+push\s+\S+\s+(?:\S+:)?master(?:\s|$|[;&|])", cmd):
            deny(
                "Branch Protection Invariant: Direct pushes to `master` are forbidden. "
                "Push a feat/*, fix/*, or chore/* branch instead."
            )
        if re.search(r"(?:^|[;&|]\s*)git\s+commit\b", cmd):
            if get_branch(cwd) == "master":
                deny(
                    "Branch Protection Invariant: Direct commits on `master` are forbidden. "
                    "Checkout an isolated feat/*, fix/*, or chore/* branch first."
                )

    allow()


if __name__ == "__main__":
    main()
