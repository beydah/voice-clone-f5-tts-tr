"""Collect read-only Git metadata and audit explicitly scoped Markdown links."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

EXCLUDED = {".git", "node_modules", ".venv", "vendor", "outputs", "state", "secrets", "private"}
LINK = re.compile(r"!?\[[^\]\n]*\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+[^)]*)?\)")
REFERENCE = re.compile(r"!?\[([^\]\n]+)\]\[([^\]\n]*)\]")
DEFINITION = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))")


def scoped_path(root, path):
    root = Path(root).resolve()
    path = Path(path).resolve()
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise ValueError("Document is outside the selected root") from error
    if any(part.casefold() in EXCLUDED for part in relative.parts):
        raise ValueError("Private, dependency, or runtime-output documents are excluded")
    if path.suffix.casefold() not in {".md", ".mdx"}:
        raise ValueError("Only explicitly selected Markdown documents are supported")
    return path


def content_lines(content):
    """Retain line numbers while excluding fenced and inline code examples."""
    fence = None
    result = []
    for number, line in enumerate(content.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            value = marker.group(1)
            if fence is None:
                fence = value
            elif value[0] == fence[0] and len(value) >= len(fence):
                fence = None
            continue
        if fence is None:
            result.append((number, re.sub(r"(`+).*?\1", "", line)))
    return result


def inspect_link(root, document, destination, number):
    parsed = urlsplit(destination)
    if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith("/"):
        return None
    candidate = (document.parent / unquote(parsed.path)).resolve()
    try:
        relative = candidate.relative_to(root)
        if any(part.casefold() in EXCLUDED for part in relative.parts):
            verdict = "outside_scope"
        else:
            verdict = "exists" if candidate.exists() else "missing"
    except ValueError:
        verdict = "outside_scope"
    return {"line": number, "destination": destination, "status": verdict}


def audit_document(root, document):
    root = Path(root).resolve()
    document = scoped_path(root, document)
    lines = content_lines(document.read_text(encoding="utf-8-sig"))
    definitions = {}
    for _, line in lines:
        match = DEFINITION.match(line)
        if match:
            definitions[match.group(1).strip().casefold()] = match.group(2) or match.group(3)
    links = []
    for number, line in lines:
        if DEFINITION.match(line):
            continue
        destinations = [match.group(1) or match.group(2) for match in LINK.finditer(line)]
        for match in REFERENCE.finditer(line):
            label = (match.group(2) or match.group(1)).strip().casefold()
            if label in definitions:
                destinations.append(definitions[label])
            else:
                links.append({"line": number, "destination": label, "status": "undefined_reference"})
        for destination in destinations:
            finding = inspect_link(root, document, destination, number)
            if finding:
                links.append(finding)
    return {"document": str(document.relative_to(root)), "links": links}


def _git_read(root, arguments):
    environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    environment['GIT_OPTIONAL_LOCKS'] = '0'
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *arguments],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
            env=environment,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return result.stdout.rstrip("\r\n") if result.returncode == 0 else None


def git_read(root, arguments):
    root = Path(root).resolve()
    actual_root = _git_read(root, ["rev-parse", "--show-toplevel"])
    if actual_root is None:
        if any((directory / ".git").exists() for directory in (root, *root.parents)):
            raise ValueError("Git metadata exists but the selected worktree cannot be read")
        return None
    try:
        root.relative_to(Path(actual_root).resolve())
    except ValueError as error:
        raise ValueError("Git worktree is outside the selected root scope") from error
    if arguments == ["rev-parse", "--show-toplevel"]:
        return actual_root
    return _git_read(root, arguments)


def collect_context(root, documents):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Selected root must be an existing directory")
    git_root = git_read(root, ["rev-parse", "--show-toplevel"])
    git = {"available": git_root is not None}
    if git_root is not None:
        # Git paths may be wider than a requested subdirectory; keep status/log scoped.
        git.update({
            "root": git_root,
            "head": git_read(root, ["rev-parse", "--verify", "HEAD"]),
            "branch": git_read(root, ["symbolic-ref", "--quiet", "--short", "HEAD"]),
            "status": git_read(root, ["status", "--porcelain=v1", "--", "."]),
            "recent_commits": git_read(root, ["log", "-3", "--format=%h %aI %s", "--", "."]),
        })
    audits = [audit_document(root, root / document) for document in documents]
    needs_review = any(link["status"] != "exists" for doc in audits for link in doc["links"])
    return {"status": "needs_review" if needs_review else "pass", "root": str(root), "git": git, "documents": audits}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Explicit target directory; never inferred from the skill installation")
    parser.add_argument("--doc", action="append", default=[], help="Scoped Markdown document, relative to root; repeat as needed")
    parser.add_argument("--json", action="store_true", help="Print structured JSON with a status field")
    args = parser.parse_args()
    try:
        result = collect_context(args.root, args.doc)
    except (OSError, ValueError) as error:
        result = {"status": "fail", "error": str(error)}
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    return {"pass": 0, "needs_review": 1, "fail": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
