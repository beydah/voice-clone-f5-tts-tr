#!/usr/bin/env python3
"""Site spell check: finds spelling candidates in page texts (read-only).

python .agents/tools/site_spell_check.py --audit audit.jsonl --out spell.json [--langs ...] [--max-per-site 60] [--json]
Rules: turkce-buyuk-harf, mojibake, tekrar, yer-tutucu, sozlukte-yok.
"""
import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

DICT_DIR = Path(__file__).resolve().parent / "data" / "site_check_up" / "dict"
DEFAULT_LANGS = ["tr", "en", "en-GB", "es", "pt", "pt-PT"]
FAMILY = {"tr": ["tr"], "en": ["en", "en-GB"], "es": ["es"], "pt": ["pt", "pt-PT"]}
STOPWORDS = {
    "tr": {"ve", "bir", "için", "ile", "bu", "da", "de", "çok", "daha", "olarak"},
    "en": {"the", "and", "of", "to", "in", "is", "for", "with", "your", "you"},
    "es": {"el", "los", "para", "del", "las", "una", "con", "por", "que"},
    "pt": {"o", "os", "para", "não", "você", "uma", "com", "dos", "das", "que"},
}
TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
TR_ONLY = set("İıŞşĞğ")
TR_MAP = str.maketrans("İıŞşĞğ", "IiSsGg")
MOJIBAKE_RE = re.compile(
    "Ã[¼§¶¤©±¡¢£¨ª­¿®³º¹\u0080-\u009f]"
    "|Ä[±°Ÿ\u009f\u009e\u009d]"
    "|Å[ŸžŒœ\u009f\u009e]"
    "|â€[™œ\u009d“”¦¢˜\u0093\u0094\u0099]"
    "|Â[ -¿]|�"
)
PLACEHOLDER_RE = re.compile(
    r"lorem\s+ipsum|dolor\s+sit\s+amet|\bTODO\b|\bXXX+\b|placeholder|\{\{|\[\[|"
    r"başlık\s+buraya|sample\s+text|your\s+text\s+here",
    re.IGNORECASE,
)
REPEAT_OK = {"that", "had"}
URLISH_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
RULE_ORDER = ["turkce-buyuk-harf", "mojibake", "tekrar", "yer-tutucu", "sozlukte-yok"]


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def tokenize(text):
    """Return [(token, start)] for alphabetic tokens (URLs/emails removed)."""
    clean = URLISH_RE.sub(lambda m: " " * len(m.group()), text)
    return [(m.group(), m.start()) for m in TOKEN_RE.finditer(clean)]


def detect_lang(paragraph, page_lang=""):
    words = [w.lower() for w, _ in tokenize(paragraph)]
    best, best_n = None, 0
    for lang, sw in STOPWORDS.items():
        n = sum(1 for w in words if w in sw)
        if n > best_n:
            best, best_n = lang, n
    if best and best_n >= 1:
        return best
    pl = (page_lang or "").lower()[:2]
    return pl if pl in FAMILY else "tr"


def is_acronym(tok):
    return tok.isupper() and len(tok) <= 5


def build_allowlist(page_tokens, min_pages=3, min_count=5):
    """page_tokens: {url: [(token, sentence_initial)]}. Returns (proper_nouns, frequent) as lowercase key sets."""
    cap_pages = defaultdict(set)
    counts = Counter()
    for url, toks in page_tokens.items():
        for tok, _ in toks:
            key = tr_lower(tok)
            counts[key] += 1
            if tok[0].isupper():
                cap_pages[key].add(url)
    proper = {k for k, v in cap_pages.items() if len(v) >= min_pages}
    frequent = {k for k, c in counts.items() if c >= min_count}
    return proper, frequent


def edit_distance(a, b, limit=3):
    """Damerau-Levenshtein (optimal string alignment); returns limit+1 if clearly above limit."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + c)
            if prev2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[-1]


class Dictionaries:
    """Lazy-loaded spylls dictionaries with lookup/suggest caches."""

    def __init__(self, langs=None, base=DICT_DIR):
        self.base = Path(base)
        self.langs = [l for l in (langs or DEFAULT_LANGS) if (self.base / l / "index.dic").exists()]
        self._d = {}
        self._valid = {}
        self._sugg = {}

    def available(self):
        return bool(self.langs)

    def _get(self, lang):
        if lang not in self._d:
            from spylls.hunspell import Dictionary
            self._d[lang] = Dictionary.from_files(str(self.base / lang / "index"))
        return self._d[lang]

    def _lookup(self, lang, word):
        key = (lang, word)
        if key not in self._valid:
            d = self._get(lang)
            if lang == "tr":
                low = tr_lower(word)
                forms = {word, low, (low[:1].replace("i", "İ").upper() + low[1:])}
            else:
                forms = {word, word.lower(), word.capitalize()}
            self._valid[key] = any(d.lookup(f) for f in forms)
        return self._valid[key]

    def langs_for(self, lang):
        fam = [l for l in FAMILY.get(lang, []) if l in self.langs]
        return fam + [l for l in self.langs if l not in fam]

    def valid(self, word, lang="tr"):
        return any(self._lookup(l, word) for l in self.langs_for(lang))

    def valid_in(self, word, langs):
        return any(self._lookup(l, word) for l in langs if l in self.langs)

    def suggest(self, word, lang="tr", max_dist=2):
        """Best suggestion within edit distance as (suggestion, distance) or None."""
        key = (word, lang)
        if key in self._sugg:
            return self._sugg[key]
        res = None
        fam = [l for l in FAMILY.get(lang, []) if l in self.langs][:1] or self.langs[:1]
        if fam:
            lim = 1 if len(word) < 5 else max_dist
            low = tr_lower if lang == "tr" else str.lower
            wl = low(word)
            try:
                for i, s in enumerate(self._get(fam[0]).suggest(word)):
                    if i >= 10:
                        break
                    sl = low(s)
                    d = edit_distance(wl, sl, lim)
                    if sl != wl and d <= lim and (res is None or d < res[1]):
                        res = (s, d)
            except Exception:
                res = None
        self._sugg[key] = res
        return res


def context_of(text, start, length, width=80):
    pad = max(0, (width - length) // 2)
    a, b = max(0, start - pad), min(len(text), start + length + pad)
    return re.sub(r"\s+", " ", text[a:b]).strip()[:width]


def check_turkce_buyuk_harf(tok, dicts):
    """Rule 1: Turkish-only letter inside a word that is really an EN/ES/PT word. Returns corrected word or None."""
    if not (TR_ONLY & set(tok)):
        return None
    mapped = tok.translate(TR_MAP)
    if len(mapped) < 4 or dicts.valid_in(tok, ["tr"]):
        return None
    if dicts.valid_in(mapped, [l for l in dicts.langs if l != "tr"]):
        return mapped.lower() if tok.isupper() else mapped
    return None


def check_mojibake(text):
    return [(m.start(), m.group()) for m in MOJIBAKE_RE.finditer(text)]


def check_repeats(text):
    out = []
    toks = tokenize(text)
    for (a, sa), (b, sb) in zip(toks, toks[1:]):
        if a.lower() == b.lower() and len(a) >= 2 and a.lower() not in REPEAT_OK:
            if text[sa + len(a):sb].isspace():
                out.append((sa, a + " " + b))
    return out


def check_placeholders(text):
    return [(m.start(), m.group()) for m in PLACEHOLDER_RE.finditer(text)]


def sentence_initial(text, start):
    before = text[:start].rstrip()
    return not before or before[-1] in ".!?:;|•-–—\"“("


def analyze_site(pages, dicts, max_per_site=60, time_budget=240.0):
    """pages: [{"url","lang","text"}]. Returns the per-site result dict."""
    t0 = time.time()
    per_page, page_tokens = {}, {}
    for p in pages:
        paras = [x for x in re.split(r"\n+", p["text"]) if x.strip()]
        per_page[p["url"]] = [(para, detect_lang(para, p.get("lang", ""))) for para in paras]
        page_tokens[p["url"]] = [
            (t, sentence_initial(para, s)) for para, _ in per_page[p["url"]] for t, s in tokenize(para)
        ]
    proper, frequent = build_allowlist(page_tokens)
    site_counts = Counter(tr_lower(t) for toks in page_tokens.values() for t, _ in toks)

    found, order = {}, []

    def add(rule, url, word, ctx, lang, sugg):
        key = (word.lower(), rule)
        if key in found:
            if found[key]["url"] != url:
                found[key]["also_on"] = found[key].get("also_on", 0) + 1
            return
        found[key] = {"url": url, "word": word, "context": ctx, "lang": lang, "rule": rule, "suggestion": sugg or ""}
        order.append(key)

    for url, entries in per_page.items():
        for para, lang in entries:
            for s, w in check_mojibake(para):
                add("mojibake", url, w, context_of(para, s, len(w)), lang, "")
            for s, w in check_repeats(para):
                add("tekrar", url, w, context_of(para, s, len(w)), lang, w.split()[0])
            for s, w in check_placeholders(para):
                add("yer-tutucu", url, w, context_of(para, s, len(w)), lang, "")
            for tok, s in tokenize(para):
                if TR_ONLY & set(tok):
                    fix = check_turkce_buyuk_harf(tok, dicts)
                    if fix:
                        add("turkce-buyuk-harf", url, tok, context_of(para, s, len(tok)), lang, fix)

    r5, seen = [], set()
    for url, entries in per_page.items():
        for para, lang in entries:
            for tok, s in tokenize(para):
                if "'" in tok or "’" in tok:
                    if lang == "tr":
                        continue
                    if dicts.valid(tok, lang):
                        continue
                    tok = re.split("['’]", tok)[0]
                key = tr_lower(tok)
                if key in seen or len(tok) < 3 or is_acronym(tok):
                    continue
                if key in proper or key in frequent or site_counts[key] > 2:
                    continue
                seen.add(key)
                if (tok.lower(), "turkce-buyuk-harf") in found or dicts.valid(tok, lang):
                    continue
                r5.append((url, para, lang, tok, s))
    for url, para, lang, tok, s in r5:
        if time.time() - t0 > time_budget:
            break
        sg = dicts.suggest(tok, lang)
        if not sg:
            continue
        if tok[0].isupper() and not tok.isupper() and not sentence_initial(para, s) and sg[1] > 1:
            continue  # probably a proper noun
        add("sozlukte-yok", url, tok, context_of(para, s, len(tok)), lang, sg[0])

    cands = [found[k] for k in order]
    counts = Counter(c["rule"] for c in cands)
    cands.sort(key=lambda c: RULE_ORDER.index(c["rule"]))
    return {"pages": len(pages), "candidates": cands[:max_per_site], "counts": dict(counts),
            "truncated": max(0, len(cands) - max_per_site)}


def load_audit(path):
    path = Path(path)
    sites, missing = defaultdict(list), []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("text_file"):  # zaman asimina dusen sayfa: metin yok
            missing.append(row.get("url", ""))
            continue
        tf = Path(row["text_file"])
        tf = tf if tf.is_absolute() else path.parent / tf
        if not tf.is_file():
            missing.append(str(tf))
            continue
        sites[row.get("site", "")].append(
            {"url": row.get("url", ""), "lang": row.get("lang", ""),
             "text": tf.read_text(encoding="utf-8", errors="replace")}
        )
    return sites, missing


def run(audit, out, langs=None, max_per_site=60):
    dicts = Dictionaries(langs)
    if not dicts.available():
        return {"status": "error", "error": "no dictionaries found in %s" % DICT_DIR}
    sites, missing = load_audit(audit)
    result = {"status": "ok", "sites": {n: analyze_site(p, dicts, max_per_site) for n, p in sites.items()}}
    if missing:
        result["missing_text_files"] = missing
    Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--langs", default=",".join(DEFAULT_LANGS))
    ap.add_argument("--max-per-site", type=int, default=60)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = run(a.audit, a.out, [x.strip() for x in a.langs.split(",") if x.strip()], a.max_per_site)
    except Exception as e:  # noqa: BLE001
        res = {"status": "error", "error": "%s: %s" % (type(e).__name__, e)}
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(res["status"], {n: s["counts"] for n, s in res.get("sites", {}).items()} or res.get("error", ""))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
