#!/usr/bin/env python3
"""image-gen prompt_pack: validate a generative image prompt pack (.toon or .json) against references/model-limits.toon.

Checks: required fields, unique ids, known model, aspect ratio allowed, reference count and ids,
prompt length, negative-prompt support, edit links, in-image text length, prompt block coverage
(subject / composition / lighting / style / aspect hints), deprecated models (Imagen).

Usage: python prompt_pack.py <pack.toon|pack.json> [--limits path] [--json]
       python prompt_pack.py --selftest [--json]
status: ok (no issues), warn (warnings only), fail (errors), error (cannot read input).
"""
import argparse
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
LIMITS = SKILL / "references" / "model-limits.toon"
REQUIRED_IMAGE = ("id", "model", "aspect", "prompt")
DEPRECATED = ("imagen",)
BLOCK_HINTS = {
    "composition": ("shot", "angle", "framing", "close-up", "wide", "lens", "third", "negative space", "composition"),
    "lighting": ("light", "lit", "sun", "lamp", "shadow", "glow"),
    "style": ("photograph", "illustration", "render", "vector", "painting", "style", "editorial", "palette", "3d"),
}
MAX_TEXT_WORDS = 6


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json file into Python data."""
    text = Path(path).read_text(encoding="utf-8")
    return _toon().loads(text) if str(path).endswith(".toon") else json.loads(text)


def load_limits(path):
    """Load model limits (.toon models table or legacy .json dict) as {id: limits}."""
    data = read_data(path)
    models = data["models"]
    if isinstance(models, list):
        out = {}
        for m in models:
            m = dict(m)
            a = m.get("aspects", "any")
            m["aspects"] = "any" if a == "any" else (a.split() if isinstance(a, str) else a)
            out[m.pop("id")] = m
        models = out
    return {**data, "models": models}


def validate(pack, limits):
    models = limits["models"]
    errors, warnings = [], []
    err = lambda img, rule, msg: errors.append({"image": img, "rule": rule, "msg": msg})
    warn = lambda img, rule, msg: warnings.append({"image": img, "rule": rule, "msg": msg})
    images = pack.get("images") or []
    if not images:
        err(None, "no_images", "pack has no images")
    ref_ids = {r.get("id") for r in pack.get("refs", []) if isinstance(r, dict)}
    seen = set()
    for i, im in enumerate(images):
        iid = str(im.get("id") or f"#{i + 1}")
        for k in REQUIRED_IMAGE:
            if not str(im.get(k, "")).strip():
                err(iid, "missing_field", f"missing {k}")
        if iid in seen:
            err(iid, "duplicate_id", "image id used twice")
        seen.add(iid)
        model = str(im.get("model", "")).strip().lower()
        if any(model.startswith(d) for d in DEPRECATED):
            err(iid, "deprecated_model", f"{model} is deprecated; use nano-banana-3 / nano-banana-pro")
            continue
        lim = models.get(model)
        if lim is None:
            if model:
                err(iid, "unknown_model", f"unknown model {model}; known: {', '.join(models)}")
            continue
        aspect = str(im.get("aspect", "")).strip()
        if aspect and lim["aspects"] != "any" and aspect not in lim["aspects"]:
            err(iid, "aspect", f"aspect {aspect} not in {lim['aspects']}; generate nearest and crop in code mode")
        refs = im.get("refs") or []
        if len(refs) > lim["max_refs"]:
            err(iid, "refs_max", f"{len(refs)} refs > max {lim['max_refs']}")
        for r in refs:
            if r not in ref_ids:
                err(iid, "ref_unknown", f"ref {r!r} not declared in pack.refs")
        prompt = str(im.get("prompt", ""))
        if lim.get("max_prompt_chars") and len(prompt) > lim["max_prompt_chars"]:
            err(iid, "prompt_chars", f"prompt {len(prompt)} chars > max {lim['max_prompt_chars']}")
        if im.get("negative") and not lim.get("negative_prompt"):
            warn(iid, "negative_unsupported", "model has no negative prompt; rephrase avoidances positively in the prompt")
        if im.get("transparent"):
            if not lim.get("alpha"):
                err(iid, "alpha", f"{model} returns no real transparency; use {' or '.join(k for k, v in models.items() if v.get('alpha'))}")
            if any(w in prompt.lower() for w in ("checkerboard", "checkered", "green screen")):
                warn(iid, "checkerboard", "describe only the subject; transparency comes from the model's own background option, a drawn pattern stays in the picture")
        if im.get("edit"):
            if not lim.get("edit"):
                err(iid, "edit_unsupported", "model does not support edits")
            if im.get("edit_of") not in seen:
                err(iid, "edit_of", "edit_of must name an earlier image id")
        else:
            low = prompt.lower()
            missing = [b for b, words in BLOCK_HINTS.items() if not any(w in low for w in words)]
            if missing:
                warn(iid, "blocks_missing", f"prompt lacks {', '.join(missing)} block(s)")
        for t in im.get("text") or []:
            if len(str(t).split()) > MAX_TEXT_WORDS:
                warn(iid, "text_long", f"in-image text over {MAX_TEXT_WORDS} words; add it in code mode instead")
            if lim.get("text_rendering") == "fair":
                warn(iid, "text_weak", "this model renders text unreliably; overlay text in code mode")
            if str(t) not in prompt:
                warn(iid, "text_not_quoted", f"text {t!r} not found verbatim in prompt")
        if len(im.get("revisions") or []) > 3:
            warn(iid, "revisions_many", "more than 3 revision rounds; rewrite the base prompt or switch model")
    status = "fail" if errors else "warn" if warnings else "ok"
    return {"status": status, "images": len(images), "errors": errors, "warnings": warnings}


def run(path, limits_path=LIMITS):
    try:
        pack = read_data(path)
        limits = load_limits(limits_path)
    except (OSError, ValueError, KeyError, RuntimeError) as e:
        return {"status": "error", "error": str(e)}
    res = validate(pack, limits)
    res["file"] = str(path)
    return res


def selftest():
    limits = load_limits(LIMITS)
    good = {"refs": [{"id": "c"}], "images": [
        {"id": "a", "model": "nano-banana-pro", "aspect": "4:5", "refs": ["c"],
         "prompt": "Medium shot of a woman, soft window light, editorial photograph, vertical 4:5."},
        {"id": "b", "model": "nano-banana-pro", "aspect": "4:5", "edit": True, "edit_of": "a",
         "prompt": "Replace the cup with a glass; keep everything else unchanged."}]}
    bad = {"images": [
        {"id": "x", "model": "imagen-4", "aspect": "1:1", "prompt": "cat"},
        {"id": "y", "model": "gpt-image", "aspect": "4:1", "prompt": "cat", "refs": ["nope"]},
        {"id": "y", "model": "flux", "aspect": "1:1", "prompt": "", "negative": "blur"}]}
    g, b = validate(good, limits), validate(bad, limits)
    rules = {e["rule"] for e in b["errors"]} | {w["rule"] for w in b["warnings"]}
    checks = {
        "good_ok": g["status"] == "ok",
        "bad_fail": b["status"] == "fail",
        "rules": {"deprecated_model", "aspect", "ref_unknown", "duplicate_id", "missing_field", "negative_unsupported"} <= rules,
        "template_valid": run(SKILL / "templates" / "prompt-pack.toon")["status"] in ("ok", "warn"),
    }
    return {"status": "ok" if all(checks.values()) else "fail", "selftest": True, "checks": checks}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", nargs="?", help="prompt pack .toon or .json")
    ap.add_argument("--limits", default=str(LIMITS))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.pack:
        res = {"status": "error", "error": "pack path required"}
    else:
        res = run(a.pack, a.limits)
    if a.json or a.selftest:
        print(json.dumps(res, indent=2))
    else:
        print(res["status"])
        for e in res.get("errors", []) + res.get("warnings", []):
            print(f"  {e['image']}: {e['rule']} - {e['msg']}")
        if "error" in res:
            print(res["error"], file=sys.stderr)
    return 1 if res["status"] in ("fail", "error") else 0


if __name__ == "__main__":
    sys.exit(main())
