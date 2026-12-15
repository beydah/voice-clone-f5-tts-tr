"""Turkish Zero-Shot Voice Cloning toolkit powered by F5-TTS Flow Matching."""

from .clean import AudioQualityReport, analyze_reference_audio, clean_reference_audio
from .infer import (
    CHECKPOINT_PRESETS,
    DEFAULT_CHECKPOINT,
    CheckpointPreset,
    SynthesisResult,
    export_audio,
    get_hf_token,
    list_checkpoints,
    load_model,
    resolve_checkpoint,
    stitch_audio_chunks,
    synthesize_batch,
    synthesize_text,
)
from .phonetics import (
    GOLDEN_PANGRAM,
    PHONETIC_DICTIONARY,
    TURKISH_ABBREVIATIONS,
    apply_phonetics,
    normalize_turkish_text,
    number_to_turkish_words,
    ordinal_to_turkish,
    split_sentences,
    strip_markdown,
    verify_pangram_coverage,
)

__version__ = "1.0.0"
__all__ = [
    "AudioQualityReport",
    "CHECKPOINT_PRESETS",
    "CheckpointPreset",
    "DEFAULT_CHECKPOINT",
    "GOLDEN_PANGRAM",
    "PHONETIC_DICTIONARY",
    "SynthesisResult",
    "TURKISH_ABBREVIATIONS",
    "analyze_reference_audio",
    "apply_phonetics",
    "clean_reference_audio",
    "export_audio",
    "get_hf_token",
    "list_checkpoints",
    "load_model",
    "normalize_turkish_text",
    "number_to_turkish_words",
    "ordinal_to_turkish",
    "resolve_checkpoint",
    "split_sentences",
    "stitch_audio_chunks",
    "strip_markdown",
    "synthesize_batch",
    "synthesize_text",
    "verify_pangram_coverage",
]
