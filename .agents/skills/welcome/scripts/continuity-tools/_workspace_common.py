"""Local-only helpers for portable read-only workspace commands.

Exit codes: 0 pass, 1 warn/incomplete, 2 fail/invalid input.
Git never overrides ownership safety or discovers a parent repository.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

EXIT_CODES = {"pass": 0, "warn": 1, "fail": 2}
EXCLUDED_DIRS = frozenset({
    ".git", ".cache", ".next", ".nuxt", ".venv", "venv", "__pycache__",
    "node_modules", "bower_components", "vendor", "dist", "build", "coverage",
    "04_archive", "05_temp", "archive", "archives", "temp", "tmp", "backups",
    "local-history", "previous-evidence", "pytest-cache",
})
WORKSPACE_DIRS = ("01_Brain", "03_Product", "04_Archive", "05_Temp")


def agent_area(root: Path, name: str) -> Path:
    """Resolve the documented plural layout, retaining singular workspace support."""
    plural = {'role': 'roles', 'skill': 'skills', 'tool': 'tools', 'test': 'tests', 'flow': 'flows'}
    selected = root / '.agents' / plural.get(name, name)
    legacy = root / '.agents' / name
    return selected if selected.exists() or not legacy.exists() else legacy


def is_link(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def child_directories(parent: Path) -> list[Path]:
    if not parent.is_dir() or any(is_link(path) for path in (parent, *parent.parents)):
        return []
    return sorted((p for p in parent.iterdir() if p.is_dir() and not is_link(p)
                   and not p.name.startswith(".") and p.name.lower() not in EXCLUDED_DIRS),
                  key=lambda p: p.name.casefold())


def workspace_profile(root: Path) -> bool:
    return any((root / name).is_dir() and not is_link(root / name) for name in WORKSPACE_DIRS)


def product_directories(root: Path) -> list[Path]:
    products = root / "03_Product"
    if products.is_dir() and not is_link(products):
        return child_directories(products)
    markers = (".git", "package.json", "pyproject.toml", "requirements.txt", "composer.json", "Cargo.toml", "go.mod", "index.html", "wp-config-sample.php", ".agents")
    return [root] if any((root / marker).exists() for marker in markers) else []


def repositories(root: Path) -> list[Path]:
    candidates = [root, *child_directories(root / "03_Product")]
    return [p for p in candidates if (p / ".git").exists() and not is_link(p / ".git")]


def git(repo: Path, *args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run bounded local Git metadata commands with optional-lock writes disabled."""
    metadata_query = args == ("count-objects", "-v") or (
        len(args) == 3 and args[:2] == ("config", "--get")
        and args[2] in {"maintenance.auto", "gc.auto", "maintenance.strategy", "core.fsmonitor"}
    )
    if not args or (args[0] not in {"status", "log", "ls-files", "check-ignore", "rev-parse"} and not metadata_query):
        raise ValueError("Only read-only Git metadata commands are allowed")
    if not (repo / ".git").exists() or is_link(repo / ".git"):
        return subprocess.CompletedProcess([], 128, "", "No repository marker at selected root")
    env = os.environ.copy()
    for name in tuple(env):
        if name.startswith("GIT_"):
            env.pop(name)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        command = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(repo)]
        owner = subprocess.run(
            [*command, "rev-parse", "--show-toplevel"], capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=20, check=False, env=env,
        )
        if owner.returncode:
            return owner
        if Path(owner.stdout.strip()).resolve() != repo.resolve():
            return subprocess.CompletedProcess([], 128, "", "Git worktree does not match selected root")
        return subprocess.run(
            [*command, *args],
            input=input_text, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20, check=False, env=env,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess([], 128, "", f"Git metadata unavailable ({type(exc).__name__})")


class JsonArgumentParser(argparse.ArgumentParser):
    def parse_args(self, args=None, namespace=None):
        parsed = super().parse_args(args, namespace)
        if getattr(parsed, "format", None) == "json":
            parsed.json = True
        return parsed

    def error(self, message: str) -> None:
        if "--json" in sys.argv[1:] or "json" in sys.argv[1:]:
            print(json.dumps({"status": "fail", "root": str(Path.cwd()), "issues": [message]}, separators=(",", ":")))
            self.exit(2)
        super().error(message)


def cli_parser(description: str) -> JsonArgumentParser:
    parser = JsonArgumentParser(description=description)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace or standalone root (default: cwd)")
    parser.add_argument("--json", action="store_true", help="Emit one compact JSON report")
    parser.add_argument("--format", choices=("json", "text"), help="Legacy output-format alias; --format json equals --json")
    return parser


def emit(result: dict, as_json: bool) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if as_json:
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    else:
        print(f"Status: {result['status']}")
        for name in ("issues", "violations", "warnings"):
            for item in result.get(name, []):
                print(f"- {item}")
        for name in ("product_count", "role_count", "tool_count"):
            if name in result:
                print(f"{name}: {result[name]}")
    return EXIT_CODES[result["status"]]


def invalid_root(root: Path) -> str | None:
    return None if root.is_dir() else f"Root directory does not exist: {root}"
