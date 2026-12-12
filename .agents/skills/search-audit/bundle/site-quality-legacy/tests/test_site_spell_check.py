import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "tools"))
import site_spell_check as sc  # noqa: E402

pytestmark = pytest.mark.static

if not (sc.DICT_DIR / "tr" / "index.dic").exists():
    pytest.skip("dictionary folder missing", allow_module_level=True)


@pytest.fixture(scope="module")
def dicts():
    return sc.Dictionaries()


def check(dicts, *texts, lang="tr"):
    pages = [{"url": "u%d" % i, "lang": lang, "text": t} for i, t in enumerate(texts)]
    return sc.analyze_site(pages, dicts)["candidates"]


def words(cands, rule):
    return {c["word"] for c in cands if c["rule"] == rule}


def test_turkce_buyuk_harf(dicts):
    c = check(dicts, "UNİVERSİTY\nENGLİSH SCHOOL\nUnıversity bilgileri")
    got = words(c, "turkce-buyuk-harf")
    assert {"UNİVERSİTY", "ENGLİSH", "Unıversity"} <= got


def test_correct_turkish_caps_not_flagged(dicts):
    c = check(dicts, "İNGİLTERE\nÜNİVERSİTE\nİSTANBUL\nBAŞVURU")
    assert not words(c, "turkce-buyuk-harf")


def test_turkish_typo(dicts):
    c = check(dicts, "Tüm okullarıı ve üniversitesii seçeneklerini inceleyin.")
    got = {x["word"]: x["suggestion"] for x in c if x["rule"] == "sozlukte-yok"}
    assert "okullarıı" in got and got["okullarıı"].startswith("okul")
    assert "üniversitesii" in got and got["üniversitesii"].startswith("üniversite")


def test_english_spanish_portuguese_typos(dicts):
    c = check(
        dicts,
        "Our acommodation is close to the school and the city centre.",
        "Ofrecemos alojamineto para los estudiantes en el centro de la ciudad.",
        "Oferecemos hospedagem para os alunos e você não precisa pagar nada adiantado, apenas o seguro viagen.",
    )
    got = {x["word"]: x["suggestion"] for x in c if x["rule"] == "sozlukte-yok"}
    assert got.get("acommodation") == "accommodation"
    assert got.get("alojamineto") == "alojamiento"
    assert got.get("viagen") == "viagem"


def test_mojibake_repeat_placeholder(dicts):
    c = check(dicts, "Ã¼niversite başvuru\nKayıt için ve ve devam\nLorem ipsum dolor sit amet")
    rules = {x["rule"] for x in c}
    assert {"mojibake", "tekrar", "yer-tutucu"} <= rules


def test_portuguese_sao_not_mojibake(dicts):
    assert not words(check(dicts, "SÃO PAULO é uma cidade"), "mojibake")


CLEAN = [
    "Okullarımızdan birini seçerek başvurularınızı kolayca tamamlayabilirsiniz. Konaklama seçenekleri için bizimle iletişime geçin.",
    "Our courses are designed for students who want to learn English and improve their skills with the best teachers.",
    "Ofrecemos cursos para los estudiantes del extranjero con alojamiento en el centro de la ciudad.",
    "Oferecemos cursos para os alunos que não querem perder tempo e você pode escolher a data do início.",
]


def test_clean_fixture_has_no_candidates(dicts):
    assert check(dicts, "\n".join(CLEAN)) == []


def test_proper_noun_on_three_pages_not_reported(dicts):
    pages = ["Kaplan okulları için bilgi alın.", "Bournemouth şehrinde Kaplan vardır.", "Sliema ve Bournemouth ve Kaplan bilgileri."]
    bigger = pages + ["Sliema kampüsü ve Bournemouth rehberi."]
    c = check(dicts, *bigger)
    assert not {x["word"] for x in c} & {"Kaplan", "Bournemouth", "Sliema"}


def test_helpers():
    assert sc.edit_distance("okullarıı", "okulları") == 1
    assert sc.detect_lang("the school and the city") == "en"
    assert sc.detect_lang("para los estudiantes del país") == "es"
    assert sc.detect_lang("Merhaba", "en") == "en"
    proper, freq = sc.build_allowlist({"a": [("Kaplan", True)], "b": [("Kaplan", False)], "c": [("Kaplan", False)]})
    assert "kaplan" in proper


def test_end_to_end(tmp_path):
    (tmp_path / "a.txt").write_text("UNİVERSİTY programları\nOkullarıı ve ve gör", encoding="utf-8")
    (tmp_path / "b.txt").write_text("Temiz bir Türkçe metin için bilgi alın.", encoding="utf-8")
    rows = [
        {"site": "maltadil", "url": "https://x/a", "lang": "tr", "text_file": "a.txt"},
        {"site": "maltadil", "url": "https://x/b", "lang": "", "text_file": str(tmp_path / "b.txt")},
    ]
    (tmp_path / "audit.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    out = tmp_path / "spell.json"
    t = time.time()
    p = subprocess.run(
        [sys.executable, str(ROOT / ".agents" / "tools" / "site_spell_check.py"),
         "--audit", str(tmp_path / "audit.jsonl"), "--out", str(out), "--json"],
        capture_output=True, text=True, encoding="utf-8",
    )
    print("e2e runtime %.1fs" % (time.time() - t))
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["status"] == "ok"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["status"] == "ok"
    site = data["sites"]["maltadil"]
    assert site["pages"] == 2
    assert {"turkce-buyuk-harf", "tekrar"} <= set(site["counts"])
    for c in site["candidates"]:
        assert {"url", "word", "context", "lang", "rule", "suggestion"} <= set(c)
        assert len(c["context"]) <= 80
