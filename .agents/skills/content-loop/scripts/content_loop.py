"""Offline, source-aware preflight and editorial evidence gates. No transport."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

DIMENSIONS = ("SEO", "GEO", "AEO", "FISHING", "TRUST")
THRESHOLD = 80


def fields(draft):
    return (str(draft.get("title", draft.get("title_tr", ""))),
            str(draft.get("description", draft.get("summary_tr", ""))),
            str(draft.get("body", draft.get("body_markdown", draft.get("body_tr", "")))))


def normalized(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def nodes(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child)


def safe_url(value):
    if not isinstance(value, str):
        return False
    if value.startswith(("/", "#")) and not value.startswith("//"):
        return True
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password


def audit(draft):
    title, description, body = fields(draft)
    errors, warnings = [], []
    if not title.strip():
        errors.append("Missing title")
    if not body.strip():
        errors.append("Missing body")
    if re.search(r"^#\s", body, re.M):
        errors.append("Body includes a second H1; the page owns its H1")
    if re.search(r"\b(?:TODO|TBD|FIXME)\b|\[\.\.\.\]|\(\(.*?\)\)", body):
        errors.append("Editor instructions or placeholders leaked into body")
    if len(title) > 70:
        warnings.append("Long title: inspect actual search/mobile rendering")
    if not description.strip():
        warnings.append("Missing search description")
    elif not 50 <= len(description) <= 160:
        warnings.append("Inspect description length and information scent")
    for url in re.findall(r"\]\(([^\s)]+)", body):
        if not safe_url(url):
            errors.append("Unsafe or unsupported Markdown URL")
    sources = draft.get("sources", [])
    if not isinstance(sources, list):
        errors.append("sources must be an array")
        sources = []
    source_map = {s.get("id"): s for s in sources if isinstance(s, dict) and s.get("id")}
    for source in source_map.values():
        if not safe_url(source.get("url")) or not str(source.get("url", "")).startswith("https://"):
            errors.append("Source needs an HTTPS primary-source URL")
        if not source.get("verified_at") or not source.get("excerpt"):
            warnings.append("Source observation date or relevant excerpt missing")
    claims = draft.get("claims", [])
    if not isinstance(claims, list):
        errors.append("claims must be an array")
        claims = []
    for claim in claims:
        if not isinstance(claim, dict):
            errors.append("Malformed claim")
            continue
        if not claim.get("text") or normalized(str(claim["text"])) not in normalized(body):
            errors.append("Claim text is absent from the draft")
        ids = claim.get("source_ids", [])
        if not isinstance(ids, list) or not ids or any(s not in source_map for s in ids):
            errors.append("Claim has an unknown or missing source reference")
    schema = draft.get("structured_data")
    if isinstance(schema, str):
        try:
            schema = json.loads(schema)
        except json.JSONDecodeError:
            errors.append("Structured data is invalid JSON")
            schema = None
    for node in nodes(schema):
        if node.get("@type") == "AggregateRating":
            warnings.append("Ratings require genuine eligible public evidence; never invent them")
        if node.get("@type") == "FAQPage":
            for question in node.get("mainEntity", []):
                answer = question.get("acceptedAnswer", {}).get("text", "")
                if not question.get("name") or normalized(question["name"]) not in normalized(body):
                    errors.append("FAQ schema question is not visible in the body")
                if not answer or normalized(answer) not in normalized(body):
                    errors.append("FAQ schema answer is not visible in the body")
    words = len(re.findall(r"\b[\w’'-]+\b", body))
    checks = {"title": bool(title.strip()), "body": bool(body.strip()),
              "one_page_h1": not bool(re.search(r"^#\s", body, re.M)),
              "description": bool(description.strip()), "errors_clear": not errors}
    return {"status": "fail" if errors else "needs_review", "errors": sorted(set(errors)),
            "warnings": sorted(set(warnings)), "preflight_percent": round(100 * sum(checks.values()) / len(checks), 1),
            "metrics": {"words": words, "h2": len(re.findall(r"^##\s", body, re.M)),
                        "reading_minutes": max(1, round(words / 220)), "declared_claims": len(claims)},
            "editorial_review": "required", "claim_truth_verified": False}


def judge(draft, review, round_number=1, previous=None):
    preflight = audit(draft)
    errors = list(preflight["errors"])
    title, description, body = fields(draft)
    text = normalized(" ".join((title, description, body)))
    reviewer = review.get("reviewer")
    if not reviewer or reviewer == draft.get("author"):
        errors.append("Independent reviewer identity required")
    scores = review.get("scores", {})
    evidence = review.get("evidence", {})
    for dimension in DIMENSIONS:
        score = scores.get(dimension)
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 100:
            errors.append(f"Invalid score: {dimension}")
        quotes = evidence.get(dimension, [])
        if not isinstance(quotes, list) or not quotes or any(not isinstance(q, str) or not q.strip() or normalized(q) not in text for q in quotes):
            errors.append(f"Missing or fabricated draft evidence: {dimension}")
    valid_scores = all(isinstance(scores.get(k), (int, float)) and not isinstance(scores.get(k), bool) for k in DIMENSIONS)
    passes = not errors and preflight["preflight_percent"] >= THRESHOLD and all(scores[k] >= THRESHOLD for k in DIMENSIONS)
    stagnant = False
    if previous and valid_scores and all(isinstance(previous.get("scores", {}).get(k), (int, float)) for k in DIMENSIONS):
        stagnant = sum(scores[k] - previous["scores"][k] for k in DIMENSIONS) < 2
    return {"status": "fail" if errors else "pass" if passes else "needs_review",
            "decision": "handoff" if passes else "stop" if round_number >= 3 or stagnant else "revise",
            "scores": scores, "threshold_each_dimension": THRESHOLD, "round": round_number,
            "errors": errors, "publication_authorized": False, "independence_verified_by_tool": False}


def deliver(draft, review, output):
    result = judge(draft, review)
    if result["status"] != "pass":
        return result
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("x", encoding="utf-8") as stream:
            json.dump({**draft, "status": "review_pending", "editorial_review": review}, stream, ensure_ascii=False, indent=2)
    except FileExistsError:
        return {"status": "fail", "errors": ["Output already exists; existing draft preserved"]}
    return {"status": "pass", "output": str(output), "draft_status": "review_pending", "published": False}


def bounded_path(root, value):
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Path must remain under --root")
    return path


def load(path):
    if path.stat().st_size > 2_000_000:
        raise ValueError("Input exceeds two-megabyte bound")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("Input must be a JSON object")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", help="Emit one JSON result (also the default)")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("audit", "judge", "deliver"):
        sub = commands.add_parser(command)
        sub.add_argument("--draft", required=True)
        if command != "audit":
            sub.add_argument("--review", required=True)
        if command == "judge":
            sub.add_argument("--round", type=int, choices=(1, 2, 3), default=1)
            sub.add_argument("--previous")
        if command == "deliver":
            sub.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        draft = load(bounded_path(root, args.draft))
        if args.command == "audit":
            result = audit(draft)
        else:
            review = load(bounded_path(root, args.review))
            if args.command == "judge":
                previous = load(bounded_path(root, args.previous)) if args.previous else None
                result = judge(draft, review, args.round, previous)
            else:
                result = deliver(draft, review, bounded_path(root, args.output))
    except (ValueError, OSError, TypeError, KeyError) as exc:
        result = {"status": "fail", "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
