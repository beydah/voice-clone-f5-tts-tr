#!/usr/bin/env python3
"""Compute readability metrics for a text file.

Reports word and sentence counts, average sentence length, average paragraph
length and a Flesch Reading Ease estimate (English syllable heuristic). Status
is warn when the average sentence is too long or the score is below --min-flesch.
Read-only.

Usage:
  python readability_score.py --file draft.md --max-sentence 24 --min-flesch 50 --json
  python readability_score.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

WORD = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*", re.UNICODE)
SENT = re.compile(r"(?<=[.!?])\s+")


def syllables(word):
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith("le") and n > 1:
        n -= 1
    return max(n, 1)


def strip_markup(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.M)
    text = re.sub(r"[*_`>|]", " ", text)
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)


def analyze(text, max_sentence, min_flesch):
    clean = strip_markup(text)
    paragraphs = [p for p in re.split(r"\n\s*\n", clean) if WORD.search(p)]
    sentences = [s for s in SENT.split(clean.replace("\n", " ")) if WORD.search(s)]
    words = WORD.findall(clean)
    if not words or not sentences:
        return {"status": "fail", "error": "no readable text"}
    syl = sum(syllables(w) for w in words)
    asl = len(words) / len(sentences)
    flesch = 206.835 - 1.015 * asl - 84.6 * (syl / len(words))
    flags = []
    if asl > max_sentence:
        flags.append("sentences_too_long")
    if flesch < min_flesch:
        flags.append("flesch_below_min")
    return {
        "status": "warn" if flags else "ok",
        "words": len(words),
        "sentences": len(sentences),
        "paragraphs": len(paragraphs),
        "avg_sentence_words": round(asl, 1),
        "avg_paragraph_words": round(len(words) / max(len(paragraphs), 1), 1),
        "flesch_reading_ease": round(flesch, 1),
        "flags": flags,
    }


def selftest():
    easy = "The cat sat. The dog ran. We like it.\n\nBirds fly high. Fish swim well."
    res = analyze(easy, 24, 50)
    assert res["status"] == "ok" and res["sentences"] == 5, res
    hard = ("Notwithstanding considerable organizational complexity, institutional "
            "stakeholders systematically operationalized interdepartmental "
            "communication methodologies throughout implementation. ") * 2
    assert "flesch_below_min" in analyze(hard, 24, 50)["flags"]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "t.md"
        f.write_text("# Title\n\nShort text here. Another one.", encoding="utf-8")
        assert analyze(f.read_text(encoding="utf-8"), 24, 10)["words"] >= 5
    return {"status": "ok", "selftest": "readability_score"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file")
    p.add_argument("--max-sentence", type=float, default=24.0, help="max average words per sentence")
    p.add_argument("--min-flesch", type=float, default=50.0)
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.file or not Path(a.file).is_file():
        result = {"status": "fail", "error": "--file missing or not found"}
    else:
        result = analyze(Path(a.file).read_text(encoding="utf-8", errors="replace"),
                         a.max_sentence, a.min_flesch)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
