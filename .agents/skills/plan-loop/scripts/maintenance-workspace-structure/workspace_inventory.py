"""Read-only workspace/standalone inventory; inspect manifests and Git metadata."""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Installed skills must remain unchanged under an ordinary Python invocation.
sys.dont_write_bytecode = True

from _workspace_common import cli_parser, emit, git, invalid_root, is_link, product_directories


def _git(args: list[str], cwd: Path) -> str | None:
    result = git(cwd, *args)
    return result.stdout.strip() if result.returncode == 0 else None


def _manifest(product: Path) -> tuple[dict, list[str]]:
    path = product / "package.json"
    if not path.is_file() or is_link(path):
        return {}, []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Manifest must be an object")
        return data, []
    except (OSError, ValueError):
        return {}, [f"Invalid or unreadable package manifest: {path}"]


def _product_entry(product_dir: Path) -> dict[str, object]:
    data, warnings = _manifest(product_dir)
    dependencies = {}
    for key in ("dependencies", "devDependencies"):
        if isinstance(data.get(key), dict):
            dependencies.update(data[key])
    framework_names = {"next": "Next.js", "react": "React", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte", "@sveltejs/kit": "SvelteKit", "astro": "Astro", "vite": "Vite"}
    frameworks = [label for name, label in framework_names.items() if name in dependencies]
    manifests = [name for name in ("package.json", "composer.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod") if (product_dir / name).is_file() and not is_link(product_dir / name)]
    if "package.json" in manifests:
        tech = "Node/Web"
    elif "composer.json" in manifests:
        tech = "PHP"
    elif "pyproject.toml" in manifests or "requirements.txt" in manifests:
        tech = "Python"
    elif "Cargo.toml" in manifests:
        tech = "Rust"
    elif "go.mod" in manifests:
        tech = "Go"
    else:
        tech = "Static/WordPress" if (product_dir / "src/page").is_dir() else "Unknown"
    is_git_repo = (product_dir / ".git").exists() and not is_link(product_dir / ".git")
    last_commit = None
    clean = None
    if is_git_repo:
        last_commit = _git(["log", "-1", "--pretty=format:%h %ad %s", "--date=short"], product_dir) or None
        output = _git(["status", "--porcelain"], product_dir)
        clean = output == "" if output is not None else None
        if output is None:
            warnings.append(f"Git metadata unavailable: {product_dir}")
    return {"name": product_dir.name, "path": str(product_dir), "is_git_repo": is_git_repo,
            "last_commit": last_commit, "clean": clean, "tech": tech, "frameworks": frameworks,
            "manifests": manifests, "open_tasks": None, "warnings": warnings}


def inventory(root: Path) -> dict[str, object]:
    root = Path(root).resolve()
    error = invalid_root(root)
    products = [] if error else [_product_entry(path) for path in product_directories(root)]
    warnings = [warning for product in products for warning in product["warnings"]]
    if not error and not products:
        warnings.append("No standalone project or workspace products found")
    packages = []
    for product in products:
        if "package.json" in product["manifests"]:
            data, _ = _manifest(Path(product["path"]))
            scripts = data.get("scripts", {})
            # Commands can contain inline credentials. Only script names are metadata.
            packages.append({"path": product["path"], "name": data.get("name"),
                             "scripts": sorted(scripts) if isinstance(scripts, dict) else []})
    return {"status": "fail" if error else "warn" if warnings else "pass", "root": str(root),
            "package_projects": packages, "products": products, "product_count": len(products),
            "issues": [error] if error else [], "warnings": warnings}


def main() -> int:
    args = cli_parser(__doc__).parse_args()
    return emit(inventory(args.root), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
