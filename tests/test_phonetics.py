"""Unit tests for Turkish TTS text normalization, phonetics, and prosody chunking."""

from __future__ import annotations

import pytest

from voice_clone.phonetics import (
    GOLDEN_PANGRAM,
    apply_phonetics,
    normalize_turkish_text,
    number_to_turkish_words,
    ordinal_to_turkish,
    split_sentences,
    strip_markdown,
    verify_pangram_coverage,
)


def test_golden_pangram_covers_all_29_turkish_letters() -> None:
    ok, missing = verify_pangram_coverage(GOLDEN_PANGRAM)
    assert ok is True
    assert missing == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "sıfır"),
        (1, "bir"),
        (100, "yüz"),
        (1000, "bin"),
        (1250, "bin iki yüz elli"),
        (2026, "iki bin yirmi altı"),
        (1_000_000, "bir milyon"),
        (-5, "eksi beş"),
    ],
)
def test_number_to_turkish_words(value: int, expected: str) -> None:
    assert number_to_turkish_words(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, "birinci"),
        (2, "ikinci"),
        (3, "üçüncü"),
        (4, "dördüncü"),
        (6, "altıncı"),
        (9, "dokuzuncu"),
        (20, "yirminci"),
        (100, "yüzüncü"),
    ],
)
def test_ordinal_to_turkish_vowel_harmony_and_mutation(value: int, expected: str) -> None:
    assert ordinal_to_turkish(value) == expected


def test_normalize_currencies_percentages_dates_times_and_roman() -> None:
    raw = (
        "Prof. Dr. Ahmet Yılmaz 15.03.2026 saat 14:30'da %18 KDV ile "
        "1.250,50 ₺ ve $49,99 bütçeli II. aşamayı sundu."
    )
    out = normalize_turkish_text(raw)
    assert "Profesör Doktor Ahmet Yılmaz" in out
    assert "on beş mart iki bin yirmi altı" in out
    assert "on dört otuzda" in out
    assert "yüzde on sekiz" in out
    assert "bin iki yüz elli lira elli kuruş" in out
    assert "kırk dokuz dolar doksan dokuz sent" in out
    assert "ikinci aşamayı" in out


def test_suffix_aware_tech_phonetics() -> None:
    sample = "React ve Next.js'te API'yi JSON'dan alıp GitHub'ta PyTorch ile çalıştırdık."
    out = apply_phonetics(sample)
    assert "Riyekt" in out
    assert "Nekst ceyes'te" in out
    assert "Eypiyay'yi" in out
    assert "Ceysın'dan" in out
    assert "Githap'ta" in out
    assert "Paytorç" in out


def test_strip_markdown_removes_markup_keeps_prose() -> None:
    md = "# Başlık\n\n**Kalın** metin ve [bağlantı](https://example.com) ile `kod`.\n```py\nx=1\n```"
    cleaned = strip_markdown(md)
    assert "#" not in cleaned
    assert "**" not in cleaned
    assert "https://example.com" not in cleaned
    assert "bağlantı" in cleaned
    assert "x=1" not in cleaned


def test_split_sentences_protects_abbreviations_and_bounds_chunk_length() -> None:
    text = (
        "Sayın Prof. Dr. Ahmet Yılmaz T.C. kurumunda konuştu. "
        "İkinci cümle ise çok uzun bir teknik açıklama içerir; "
        "çünkü akış eşleme modelleri belirli bir karakter sınırının üzerinde "
        "tonlama kayması yaşayabilir ve doğal nefes duraksamaları gerektirir, "
        "bu nedenle uzun cümleler anlamlı parçalara bölünmelidir."
    )
    chunks = split_sentences(text, max_chars=140)
    assert len(chunks) >= 3
    assert chunks[0].startswith("Sayın Profesör Doktor")
    assert all(len(c) <= 140 for c in chunks)
