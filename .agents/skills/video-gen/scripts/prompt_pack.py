"""video-gen prompt_pack: validate a generative prompt package against references/model-limits.toon.

Input: a run folder (reads 04_video-prompts.md, else prompts.json), or one of those files.
Markdown format: fenced blocks with info string `videoprompt`, `key: value` lines; `prompt:` and
`negative:` may continue on following lines until the next key. See SKILL.md.

Usage: python prompt_pack.py <folder|file> [--limits path] [--json]
       python prompt_pack.py --selftest [--json]
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
LIMITS = SKILL / "references" / "model-limits.toon"

def _toon_codec():
    """TOON codec shared with the sibling welcome skill (welcome/scripts/_toon.py)."""
    here = Path(__file__).resolve().parent
    for folder in (here, here.parents[1] / "welcome" / "scripts", *(p / "tools" for p in here.parents)):
        if (folder / "_toon.py").is_file():
            sys.path.insert(0, str(folder))
            try:
                import _toon
                return _toon
            finally:
                sys.path.pop(0)
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json data file into Python objects."""
    p = Path(path)
    txt = p.read_text(encoding="utf-8-sig")
    return json.loads(txt) if p.suffix.lower() == ".json" else _toon_codec().loads(txt)


def project_file(proj, stem):
    """<proj>/<stem>.toon when present, else the legacy <stem>.json."""
    toon, legacy = Path(proj) / f"{stem}.toon", Path(proj) / f"{stem}.json"
    return legacy if legacy.exists() and not toon.exists() else toon

KEYS = ("scene", "model", "duration", "aspect", "refs", "prompt", "negative", "first_frame", "last_frame",
        "shots", "dialogue", "dialogue_lang")
MULTILINE = ("prompt", "negative", "shots", "dialogue")
CHARS_PER_TOKEN = 4  # rough estimate used only for token limits (warn level)
TR_CHARS = re.compile("[ğüşıöçĞÜŞİÖÇ]")
REQUIRED = ("scene", "model", "duration", "prompt")
BLOCK = re.compile(r"^```videoprompt[ \t]*\r?\n(.*?)^```", re.S | re.M)
KEYLINE = re.compile(r"^(%s):[ \t]*(.*)$" % "|".join(KEYS))


def parse_markdown(text):
    scenes = []
    for body in BLOCK.findall(text):
        item, cur = {}, None
        for line in body.splitlines():
            m = KEYLINE.match(line)
            if m:
                cur = m[1]
                val = m[2]
                if cur not in MULTILINE:
                    val = val.split("#", 1)[0]
                item[cur] = val.strip()
            elif cur in MULTILINE:
                item[cur] = (item[cur] + "\n" + line).strip()
        scenes.append(item)
    return scenes


def load(path):
    p = Path(path)
    if p.is_dir():
        md, legacy, js = p / "04_video-prompts.md", p / "04_video-promptlari.md", p / "prompts.json"
        p = md if md.exists() else legacy if legacy.exists() else js
    if not p.exists():
        raise FileNotFoundError(f"no 04_video-prompts.md or prompts.json at {path}")
    if p.suffix == ".json":
        return json.loads(p.read_text(encoding="utf-8")).get("scenes", []), p
    return parse_markdown(p.read_text(encoding="utf-8")), p


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def validate(scenes, limits):
    models, out = limits["models"], []
    wl = []
    if not scenes:
        out.append({"scene": None, "rule": "no_scenes", "msg": "no videoprompt blocks found"})
    for i, s in enumerate(scenes):
        sid = str(s.get("scene") or f"#{i + 1}")
        warn = lambda rule, msg, unit=None: wl.append({"scene": sid, "model": s.get("model"), "rule": rule,
                                                      "msg": msg, **({"limit_unit": unit} if unit else {})})
        bad = lambda rule, msg: out.append({"scene": sid, "model": s.get("model"), "rule": rule, "msg": msg})
        for k in REQUIRED:
            if not str(s.get(k, "")).strip():
                bad("missing_field", f"missing {k}")
        lim = models.get(str(s.get("model", "")).strip())
        if lim is None:
            if s.get("model"):
                bad("unknown_model", f"unknown model {s.get('model')}; known: {', '.join(models)}")
            continue
        refs = int(_num(s.get("refs", 0)) or 0)
        dur = _num(s.get("duration"))
        if s.get("duration") not in (None, "") and dur is None:
            bad("duration", f"duration not a number: {s.get('duration')}")
        if dur is not None:
            if dur > lim["max_duration_s"]:
                bad("duration_max", f"{dur:g}s > max {lim['max_duration_s']}s")
            if dur < lim["min_duration_s"]:
                bad("duration_min", f"{dur:g}s < min {lim['min_duration_s']}s")
            allowed = lim.get("allowed_durations_s")
            if allowed and dur not in allowed and dur <= lim["max_duration_s"]:
                bad("duration_set", f"{dur:g}s not in allowed {allowed}")
            if refs and lim.get("duration_with_refs_s") and dur != lim["duration_with_refs_s"]:
                bad("duration_refs", f"with reference images duration must be {lim['duration_with_refs_s']}s")
        if refs > lim["max_refs"]:
            bad("refs_max", f"{refs} reference images > max {lim['max_refs']}")
        aspect = str(s.get("aspect", "")).strip()
        if aspect and aspect not in lim["aspects"]:
            bad("aspect", f"aspect {aspect} not in {lim['aspects']}")
        n = len(str(s.get("prompt", "")))
        if lim.get("max_prompt_chars") and n > lim["max_prompt_chars"]:
            bad("prompt_chars", f"prompt {n} chars > max {lim['max_prompt_chars']}")
        if lim.get("max_prompt_tokens") and n / CHARS_PER_TOKEN > lim["max_prompt_tokens"]:
            warn("prompt_tokens_est", f"prompt ~{int(n / CHARS_PER_TOKEN)} tokens (est. {CHARS_PER_TOKEN} chars/token) "
                 f"> max {lim['max_prompt_tokens']}", "tokens_est")
        if lim.get("max_shot_chars") and s.get("shots"):
            for j, line in enumerate(x for x in str(s["shots"]).splitlines() if x.strip()):
                if len(line.strip()) > lim["max_shot_chars"]:
                    bad("shot_chars", f"shot {j + 1} {len(line.strip())} chars > max {lim['max_shot_chars']}")
        dlg = str(s.get("dialogue", "") or "")
        if (str(s.get("dialogue_lang", "")).strip().lower() in ("tr", "turkish", "turkce") or TR_CHARS.search(dlg))                 and not lim.get("turkish_speech", False):
            warn("turkish_speech", "Turkish speech is not supported by this model; add TTS/recorded voice-over in edit or use lip-sync")
        neg = str(s.get("negative", "") or "")
        if neg:
            if not lim.get("negative_prompt"):
                warn("negative_unsupported", "negative prompt support not confirmed for this model; put avoid-terms into the prompt")
            elif lim.get("max_negative_chars") and len(neg) > lim["max_negative_chars"]:
                bad("negative_chars", f"negative {len(neg)} chars > max {lim['max_negative_chars']}")
    return out, wl


def run(path, limits_path=LIMITS):
    limits = read_data(limits_path)
    scenes, src = load(path)
    v, w = validate(scenes, limits)
    return {"status": "ok" if not v else "fail", "source": str(src), "limits_updated": limits.get("updated"),
            "scenes": [{"scene": s.get("scene"), "model": s.get("model"), "duration": s.get("duration"),
                        "refs": s.get("refs", 0), "prompt_chars": len(str(s.get("prompt", "")))} for s in scenes],
            "violations": v, "warnings": w}


def _block(**kw):
    body = "\n".join(f"{k}: {v}" for k, v in kw.items() if k not in MULTILINE)
    body += "\nprompt:\n" + kw.get("prompt", "A student walks across a schoolyard at dawn.")
    for k in ("negative", "shots", "dialogue"):
        if k in kw:
            body += f"\n{k}:\n" + kw[k]
    return "```videoprompt\n" + body + "\n```\n"


def selftest():
    cases = {
        "valid": (_block(scene="s01", model="veo-3.1", duration=8, aspect="9:16", refs=2, negative="subtitles")
                  + _block(scene="s02", model="kling-3.0", duration=12, refs=4), True, None),
        "long_prompt": (_block(scene="s01", model="kling-3.0", duration=5, prompt="x" * 2600), False, "prompt_chars"),
        "too_long_duration": (_block(scene="s01", model="veo-3.1", duration=10), False, "duration_max"),
        "too_many_refs": (_block(scene="s01", model="veo-3.1", duration=8, refs=5), False, "refs_max"),
        "kling4_30s": (_block(scene="s01", model="kling-4.0", duration=30, refs=10), True, None),
        "kling4_31s": (_block(scene="s01", model="kling-4.0", duration=31), False, "duration_max"),
        "kling4_11_refs": (_block(scene="s01", model="kling-4.0", duration=10, refs=11), False, "refs_max"),
        "seedance25_31_refs": (_block(scene="s01", model="seedance-2.5", duration=10, refs=31), False, "refs_max"),
        "shot_512": (_block(scene="s01", model="kling-4.0", duration=10, shots="a" * 513), False, "shot_chars"),
        "missing_prompt_field": ("```videoprompt\nscene: s1\nmodel: veo-3.1\nduration: 8\n```\n", False, "missing_field"),
    }
    fails = []
    with tempfile.TemporaryDirectory() as t:
        for name, (md, want_ok, rule) in cases.items():
            d = Path(t) / name
            d.mkdir()
            (d / "04_video-prompts.md").write_text(md, encoding="utf-8")
            r = run(d)
            if (r["status"] == "ok") != want_ok or (rule and rule not in {x["rule"] for x in r["violations"]}):
                fails.append({"case": name, "got": r["status"], "violations": r["violations"]})
        d = Path(t) / "json"
        d.mkdir()
        (d / "prompts.json").write_text(json.dumps({"scenes": [{"scene": "a", "model": "kling-3.0",
                                                               "duration": 15, "prompt": "ok"}]}), encoding="utf-8")
        if run(d)["status"] != "ok":
            fails.append({"case": "json_input"})
        tr = "Günaydın, hoş geldiniz"
        r = run(_write_tmp(t, "tr", _block(scene="s01", model="kling-4.0", duration=10, dialogue=tr)))
        if r["status"] != "ok" or "turkish_speech" not in {x["rule"] for x in r["warnings"]}:
            fails.append({"case": "turkish_warn", "got": r})
        r = run(_write_tmp(t, "tok", _block(scene="s01", model="kling-4.0", duration=10, prompt="x" * 33000)))
        if r["status"] != "ok" or r["warnings"][0].get("limit_unit") != "tokens_est":
            fails.append({"case": "token_warn", "got": r})
    return {"status": "ok" if not fails else "fail", "cases": len(cases) + 3, "fails": fails}


def _write_tmp(root, name, md):
    d = Path(root) / name
    d.mkdir()
    (d / "04_video-prompts.md").write_text(md, encoding="utf-8")
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", nargs="?")
    ap.add_argument("--limits", default=str(LIMITS))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    try:
        if a.selftest:
            res = selftest()
        elif a.path:
            res = run(a.path, a.limits)
        else:
            res = {"status": "error", "error": "path or --selftest required"}
    except Exception as e:  # noqa: BLE001
        res = {"status": "error", "error": str(e)}
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(res["status"])
        for v in res.get("violations", []) + res.get("fails", []):
            print(" -", v)
        for w in res.get("warnings", []):
            print(" ! warn", w)
        if res.get("error"):
            print(" -", res["error"])
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
