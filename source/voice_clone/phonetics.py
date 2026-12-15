"""Turkish TTS text normalization, phonetic corrections, and prosody-aware chunking.

Pure-Python, zero-dependency preprocessing tuned for agglutinative Turkish speech
synthesis with F5-TTS Flow Matching models:
- Numbers, decimals, currencies (TRY/USD/EUR), percentages, dates, times, ordinals,
  and Roman numerals with Turkish vowel-harmony suffixes.
- Turkish abbreviations protected from false sentence breaks (Dr., Prof., T.C., etc.).
- Suffix-aware phonetic transcription for foreign technical terms (API'yi, Next.js'te).
- Bounded sentence and clause chunking (default <= 220 chars) to prevent acoustic drift.
"""

from __future__ import annotations

import re

TURKISH_ALPHABET = tuple("abcçdefgğhıijklmnoöprsştuüvyz")

GOLDEN_PANGRAM = (
    "Çağdaş projelerde karmaşık sistemleri çözen; özgün, güçlü ve her zaman şeffaf "
    "bileşenleri, amaca uygun ve ciddi bir vizyonla tasarlamak gerekir."
)

PHONETIC_DICTIONARY: dict[str, str] = {
    "Next.js": "Nekst ceyes",
    "Node.js": "Nod ceyes",
    "Vue.js": "Viyu ceyes",
    "React": "Riyekt",
    "TypeScript": "Taypskript",
    "JavaScript": "Cavasikript",
    "Python": "Paytın",
    "PyTorch": "Paytorç",
    "FastAPI": "Fest eypiyay",
    "Gradio": "Gireydiyo",
    "Hugging Face": "Haging Feys",
    "HuggingFace": "Haging Feys",
    "Whisper": "Vispır",
    "Docker": "Dakır",
    "Kubernetes": "Kübernetis",
    "GitHub": "Githap",
    "OpenAI": "Opın Ey-Ay",
    "ChatGPT": "Çet Ci-Pi-Ti",
    "Claude": "Klod",
    "Gemini": "Cemini",
    "HTML": "He-Te-Me-Le",
    "CSS": "Si-Es-Es",
    "DOM": "Dom",
    "API": "Eypiyay",
    "JSON": "Ceysın",
    "YAML": "Yemıl",
    "SQL": "Es-Kü-El",
    "CUDA": "Kuda",
    "ONNX": "Oniks",
    "URL": "Yu-Ar-El",
    "CLI": "Si-El-Ay",
    "SDK": "Es-Di-Key",
    "MCP": "Em-Si-Pi",
    "RAG": "Reg",
    "LLM": "El-El-Em",
    "TTS": "Ti-Ti-Es",
    "AI": "Ey-Ay",
    "UI": "Yu-Ay",
    "UX": "Yu-Eks",
    "SEO": "Se-O",
    "N8N": "En-sekiz-en",
    "Suspense": "Saspens",
    "fallback": "folbek",
    "transition": "trenzışın",
    "effect": "efekt",
    "render": "rendır",
    "pipeline": "payplayn",
    "checkpoint": "çekpoint",
    "zero-shot": "ziro şat",
}

TURKISH_ABBREVIATIONS: dict[str, str] = {
    "Prof.": "Profesör",
    "Doç.": "Doçent",
    "Yrd.": "Yardımcı",
    "Dr.": "Doktor",
    "Av.": "Avukat",
    "Uzm.": "Uzman",
    "T.C.": "Te Ce",
    "Cad.": "Caddesi",
    "Mah.": "Mahallesi",
    "Blv.": "Bulvarı",
    "Sok.": "Sokağı",
    "No.": "Numara",
    "vb.": "ve benzeri",
    "vs.": "vesaire",
    "vd.": "ve diğerleri",
    "örn.": "örneğin",
    "bkz.": "bakınız",
    "yy.": "yüzyıl",
    "dk.": "dakika",
    "sn.": "saniye",
    "sa.": "saat",
}

TURKISH_MONTHS: dict[int, str] = {
    1: "ocak",
    2: "şubat",
    3: "mart",
    4: "nisan",
    5: "mayıs",
    6: "haziran",
    7: "temmuz",
    8: "ağustos",
    9: "eylül",
    10: "ekim",
    11: "kasım",
    12: "aralık",
}

_ONES = ("", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz")
_TENS = ("", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan")
_SCALES = ("", "bin", "milyon", "milyar", "trilyon")

_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

_CLAUSE_CONJUNCTIONS = (" ve ", " ama ", " fakat ", " ancak ", " çünkü ", " veya ", " ya da ")


def verify_pangram_coverage(text: str) -> tuple[bool, list[str]]:
    """Checks whether text covers all 29 letters of the Turkish alphabet."""
    lowered = text.replace("I", "ı").replace("İ", "i").lower()
    missing = [ch for ch in TURKISH_ALPHABET if ch not in lowered]
    return (len(missing) == 0, missing)


def number_to_turkish_words(value: int) -> str:
    """Converts an integer into spoken Turkish words."""
    if value == 0:
        return "sıfır"
    if value < 0:
        return f"eksi {number_to_turkish_words(-value)}"

    parts: list[str] = []
    scale_index = 0
    remaining = value

    while remaining > 0:
        group = remaining % 1000
        remaining //= 1000
        if group > 0:
            group_words = _three_digit_to_words(group)
            scale = _SCALES[scale_index] if scale_index < len(_SCALES) else ""
            if scale_index == 1 and group == 1:
                parts.append("bin")
            elif scale:
                parts.append(f"{group_words} {scale}")
            else:
                parts.append(group_words)
        scale_index += 1

    return " ".join(reversed(parts))


def _three_digit_to_words(group: int) -> str:
    hundreds = group // 100
    tens = (group % 100) // 10
    ones = group % 10
    words: list[str] = []
    if hundreds == 1:
        words.append("yüz")
    elif hundreds > 1:
        words.append(f"{_ONES[hundreds]} yüz")
    if tens > 0:
        words.append(_TENS[tens])
    if ones > 0:
        words.append(_ONES[ones])
    return " ".join(words)


def ordinal_to_turkish(value: int) -> str:
    """Converts a positive integer into its spoken Turkish ordinal form (1 -> birinci)."""
    if value <= 0:
        return number_to_turkish_words(value)
    words = number_to_turkish_words(value)
    tokens = words.split()
    last = tokens[-1]

    if last == "dört":
        tokens[-1] = "dördüncü"
        return " ".join(tokens)

    vowels = "aeıioöuü"
    last_vowel = ""
    for ch in reversed(last):
        if ch in vowels:
            last_vowel = ch
            break

    suffix_map = {
        "a": "ıncı",
        "ı": "ıncı",
        "e": "inci",
        "i": "inci",
        "o": "uncu",
        "u": "uncu",
        "ö": "üncü",
        "ü": "üncü",
    }
    suffix = suffix_map.get(last_vowel, "inci")
    if last[-1] in vowels:
        suffix = suffix[1:]
    tokens[-1] = f"{last}{suffix}"
    return " ".join(tokens)


def _roman_to_int(roman: str) -> int | None:
    total = 0
    prev = 0
    for ch in reversed(roman.upper()):
        val = _ROMAN_VALUES.get(ch)
        if val is None:
            return None
        if val < prev:
            total -= val
        else:
            total += val
        prev = val
    return total if 1 <= total <= 3999 else None


def strip_markdown(text: str) -> str:
    """Removes Markdown syntax while preserving readable Turkish prose and punctuation."""
    text = re.sub(r"```[\s\S]*?```", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)
    text = re.sub(r"(?m)^\s*>\s?", "", text)
    text = re.sub(r"(?m)^\s*[-*+]\s+", "", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    text = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", text)
    return text


def _expand_currencies(text: str) -> str:
    currency_units = {
        "₺": ("lira", "kuruş"),
        "TL": ("lira", "kuruş"),
        "TRY": ("lira", "kuruş"),
        "$": ("dolar", "sent"),
        "USD": ("dolar", "sent"),
        "€": ("avro", "sent"),
        "EUR": ("avro", "sent"),
    }

    def format_amount(raw_num: str, symbol: str) -> str:
        major_unit, minor_unit = currency_units[symbol.upper() if symbol.isalpha() else symbol]
        normalized = raw_num
        if "," in normalized and "." in normalized:
            normalized = normalized.replace(".", "").replace(",", ".")
        elif "," in normalized:
            normalized = normalized.replace(",", ".")
        elif normalized.count(".") > 1 or re.search(r"\.\d{3}$", normalized):
            normalized = normalized.replace(".", "")

        if "." in normalized:
            whole_s, frac_s = normalized.split(".", 1)
            whole_val = int(whole_s) if whole_s else 0
            frac_s = frac_s[:2].ljust(2, "0") if len(frac_s) == 1 else frac_s[:2]
            frac_val = int(frac_s) if frac_s else 0
            if frac_val > 0:
                return (
                    f"{number_to_turkish_words(whole_val)} {major_unit} "
                    f"{number_to_turkish_words(frac_val)} {minor_unit}"
                )
            return f"{number_to_turkish_words(whole_val)} {major_unit}"
        return f"{number_to_turkish_words(int(normalized))} {major_unit}"

    # Prefix symbols: ₺1.250,50 / $49,99 / €120
    text = re.sub(
        r"([₺$€])\s*(\d+(?:[.,]\d+)*)",
        lambda m: format_amount(m.group(2), m.group(1)),
        text,
    )
    # Suffix symbols: 1.250,50 ₺ / 49,99 TL / 100 USD
    text = re.sub(
        r"\b(\d+(?:[.,]\d+)*)\s*(₺|TL|TRY|USD|EUR|\$|€)(?=\s|$|[.,!?;:'’])",
        lambda m: format_amount(m.group(1), m.group(2)),
        text,
        flags=re.IGNORECASE,
    )
    return text


def _expand_percentages(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        raw = match.group(1)
        if "," in raw or "." in raw:
            sep = "," if "," in raw else "."
            whole, frac = raw.split(sep, 1)
            return f"yüzde {number_to_turkish_words(int(whole))} virgül {number_to_turkish_words(int(frac))}"
        return f"yüzde {number_to_turkish_words(int(raw))}"

    return re.sub(r"%\s*(\d+(?:[.,]\d+)?)", _replace, text)


def _expand_dates(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        day = int(match.group(1))
        month = int(match.group(2))
        year = int(match.group(3))
        if not (1 <= day <= 31 and 1 <= month <= 12):
            return match.group(0)
        return (
            f"{number_to_turkish_words(day)} "
            f"{TURKISH_MONTHS[month]} "
            f"{number_to_turkish_words(year)}"
        )

    return re.sub(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", _replace, text)


def _expand_times(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        hour = int(match.group(1))
        minute = int(match.group(2))
        suffix = match.group(3) or ""
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return match.group(0)
        hour_w = number_to_turkish_words(hour)
        if minute == 0:
            spoken = hour_w
        elif minute < 10:
            spoken = f"{hour_w} sıfır {number_to_turkish_words(minute)}"
        else:
            spoken = f"{hour_w} {number_to_turkish_words(minute)}"
        return f"{spoken}{suffix}" if suffix else spoken

    return re.sub(r"\b(\d{1,2}):(\d{2})(?:['’]([a-zçğıöşü]+))?\b", _replace, text)


def _expand_roman_ordinals(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        val = _roman_to_int(match.group(1))
        if val is None or val > 50:
            return match.group(0)
        return ordinal_to_turkish(val)

    return re.sub(r"\b([IVXL]+)\.(?=\s+[A-Za-zÇĞİÖŞÜçğıöşü])", _replace, text)


def _expand_abbreviations(text: str) -> str:
    for abbr, expanded in sorted(TURKISH_ABBREVIATIONS.items(), key=lambda item: -len(item[0])):
        pattern = rf"(?<!\w){re.escape(abbr)}(?=\s|$|[,;:!?])"
        text = re.sub(pattern, expanded, text)
    return text


def _expand_numbers(text: str) -> str:
    # Ordinals followed by a word (e.g. "1. adım", "20. yüzyıl")
    text = re.sub(
        r"\b(\d{1,3})\.(?=\s+[a-zçğıöşüA-ZÇĞİÖŞÜ])",
        lambda m: ordinal_to_turkish(int(m.group(1))),
        text,
    )
    # Thousand-grouped integers: 1.250 or 1.250.000
    text = re.sub(
        r"\b(\d{1,3}(?:\.\d{3})+)\b",
        lambda m: number_to_turkish_words(int(m.group(1).replace(".", ""))),
        text,
    )
    # Decimal numbers with Turkish comma: 3,14
    text = re.sub(
        r"\b(\d+),(\d+)\b",
        lambda m: f"{number_to_turkish_words(int(m.group(1)))} virgül {number_to_turkish_words(int(m.group(2)))}",
        text,
    )
    # Hyphenated numeric ranges: 5-12 -> beş ile on iki
    text = re.sub(
        r"\b(\d{1,4})\s*[-–]\s*(\d{1,4})\b",
        lambda m: f"{number_to_turkish_words(int(m.group(1)))} ile {number_to_turkish_words(int(m.group(2)))}",
        text,
    )
    # Negative integers preceded by whitespace/start: -5 -> eksi beş
    text = re.sub(
        r"(?<!\w)-(\d{1,9})\b",
        lambda m: f"eksi {number_to_turkish_words(int(m.group(1)))}",
        text,
    )
    # Remaining plain integers (preserving optional Turkish apostrophe suffix like 2026'da)
    text = re.sub(
        r"\b(\d{1,12})(?:['’]([a-zçğıöşü]+))?\b",
        lambda m: (
            f"{number_to_turkish_words(int(m.group(1)))}{m.group(2)}"
            if m.group(2)
            else number_to_turkish_words(int(m.group(1)))
        ),
        text,
    )
    return text


def apply_phonetics(text: str) -> str:
    """Replaces foreign technical terms with Turkish phonetic approximations.

    Sorted longest-first so compound terms (e.g. 'Next.js', 'Hugging Face') match
    before shorter substrings, and handles Turkish apostrophe suffixes ('API'yi').
    """
    for term, rep in sorted(PHONETIC_DICTIONARY.items(), key=lambda item: -len(item[0])):
        pattern = rf"(?<![A-Za-zÇĞİÖŞÜçğıöşü0-9_]){re.escape(term)}(?=$|[\s.,!?;:)'\"’\]])"
        text = re.sub(pattern, rep, text, flags=re.IGNORECASE)
    return text


def normalize_turkish_text(
    text: str,
    *,
    expand_numbers: bool = True,
    apply_tech_phonetics: bool = True,
    clean_markdown: bool = True,
) -> str:
    """Normalizes raw Turkish text into clean, speakable prose for F5-TTS."""
    if not text:
        return ""

    result = strip_markdown(text) if clean_markdown else text
    result = result.replace("…", "...")
    result = _expand_abbreviations(result)

    if apply_tech_phonetics:
        result = apply_phonetics(result)

    if expand_numbers:
        result = _expand_currencies(result)
        result = _expand_percentages(result)
        result = _expand_dates(result)
        result = _expand_times(result)
        result = _expand_roman_ordinals(result)
        result = _expand_numbers(result)

    result = re.sub(r"\s+", " ", result).strip()
    return result


def _split_long_sentence(sentence: str, max_chars: int) -> list[str]:
    """Splits an oversized sentence along clauses, conjunctions, or word boundaries."""
    if len(sentence) <= max_chars:
        return [sentence]

    # Try splitting on strong clause punctuation (; : ,)
    clauses = re.split(r"(?<=[;:,])\s+", sentence)
    if len(clauses) > 1:
        merged: list[str] = []
        current = ""
        for clause in clauses:
            candidate = f"{current} {clause}".strip() if current else clause
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    merged.append(current)
                if len(clause) <= max_chars:
                    current = clause
                else:
                    merged.extend(_split_by_conjunction_or_words(clause, max_chars))
                    current = ""
        if current:
            merged.append(current)
        return merged

    return _split_by_conjunction_or_words(sentence, max_chars)


def _split_by_conjunction_or_words(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]

    # Prefer splitting before a Turkish conjunction near the midpoint
    midpoint = len(text) // 2
    best_split = -1
    best_distance = len(text)
    lower = text.lower()
    for conj in _CLAUSE_CONJUNCTIONS:
        idx = lower.find(conj)
        while idx != -1:
            if 20 < idx < len(text) - 20 and abs(idx - midpoint) < best_distance:
                best_split = idx
                best_distance = abs(idx - midpoint)
            idx = lower.find(conj, idx + 1)

    if best_split != -1:
        left = text[:best_split].strip()
        right = text[best_split:].strip()
        return _split_by_conjunction_or_words(left, max_chars) + _split_by_conjunction_or_words(
            right, max_chars
        )

    # Fallback: clean word-boundary wrapping
    words = text.split()
    chunks: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            chunks.append(current)
            current = word
    if current:
        chunks.append(current)
    return chunks


def split_sentences(
    text: str,
    *,
    max_chars: int = 220,
    normalize: bool = True,
) -> list[str]:
    """Normalizes and splits Turkish text into bounded, prosody-friendly chunks."""
    prepared = normalize_turkish_text(text) if normalize else re.sub(r"\s+", " ", text).strip()
    if not prepared:
        return []

    raw_sentences = [
        segment.strip()
        for segment in re.split(r"(?<=[.!?])\s+", prepared)
        if len(segment.strip()) > 1
    ]
    if not raw_sentences:
        raw_sentences = [prepared]

    chunks: list[str] = []
    for sentence in raw_sentences:
        chunks.extend(_split_long_sentence(sentence, max_chars=max_chars))

    return [c for c in chunks if c]
