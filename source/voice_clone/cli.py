"""Unified command-line interface for Turkish F5-TTS voice cloning.

Supports modern subcommands:
  voice-clone-tr synthesize --ref sample.wav --text "Merhaba dünya" --out speech.wav
  voice-clone-tr clean raw.m4a -o clean.wav --sr 24000
  voice-clone-tr analyze sample.wav --json
  voice-clone-tr normalize --text "Saat 14:30'da %18 KDV ile 1.250,50 ₺." --chunks
  voice-clone-tr batch --manifest examples/sample_batch.json --ref sample.wav --out-dir out/
  voice-clone-tr checkpoints
  voice-clone-tr ui --port 7860

Also preserves legacy direct invocation for backward compatibility:
  python -m voice_clone.cli --text "Merhaba" --ref sample.wav --out output.wav
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .clean import analyze_reference_audio, clean_reference_audio
from .infer import (
    CHECKPOINT_PRESETS,
    DEFAULT_CHECKPOINT,
    list_checkpoints,
    load_model,
    synthesize_batch,
    synthesize_text,
)
from .phonetics import GOLDEN_PANGRAM, normalize_turkish_text, split_sentences

SUBCOMMANDS = {"synthesize", "clean", "analyze", "normalize", "batch", "checkpoints", "ui"}


def _add_synthesis_args(parser: argparse.ArgumentParser) -> None:
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--text", type=str, help="Direct Turkish text string to synthesize.")
    input_group.add_argument("--file", type=Path, help="Path to UTF-8 text or Markdown file.")

    parser.add_argument(
        "--ref",
        "--ref-audio",
        dest="ref",
        type=Path,
        required=True,
        help="Path to speaker reference audio (WAV/MP3/M4A/OGG/FLAC).",
    )
    parser.add_argument(
        "--ref-text",
        type=str,
        default=GOLDEN_PANGRAM,
        help="Verbatim transcript of reference audio (defaults to 29-letter Golden Pangram).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output.wav"),
        help="Output audio path (.wav, .mp3, .webm, .opus, .ogg).",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default=DEFAULT_CHECKPOINT,
        choices=list(CHECKPOINT_PRESETS.keys()),
        help=f"Turkish F5-TTS checkpoint preset (default: {DEFAULT_CHECKPOINT}).",
    )
    parser.add_argument("--ckpt-file", type=Path, default=None, help="Optional local checkpoint path.")
    parser.add_argument("--vocab-file", type=Path, default=None, help="Optional local vocab.txt path.")
    parser.add_argument("--model-arch", type=str, default=None, help="Optional F5-TTS architecture override.")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed multiplier (0.5 - 2.0).")
    parser.add_argument("--cfg", type=float, default=2.2, help="Classifier-Free Guidance strength (0.5 - 5.0).")
    parser.add_argument("--nfe-step", type=int, default=32, help="Euler ODE flow steps (8 - 128, default: 32).")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible generation.")
    parser.add_argument("--max-chars", type=int, default=220, help="Maximum characters per prosody chunk.")
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        choices=["auto", "cuda", "cpu", "mps"],
        help="Inference compute device (default: auto).",
    )
    parser.add_argument(
        "--clean-ref",
        action="store_true",
        help="Clean and normalize reference audio (24 kHz mono, 75 Hz HPF, VAD) before inference.",
    )
    parser.add_argument(
        "--no-normalize",
        action="store_true",
        help="Disable Turkish number/date/abbreviation/phonetic text normalization.",
    )


def build_parser() -> argparse.ArgumentParser:
    """Builds the legacy flat parser (kept for backward compatibility)."""
    parser = argparse.ArgumentParser(
        prog="voice_clone",
        description="Zero-shot Turkish voice cloning CLI powered by F5-TTS.",
    )
    _add_synthesis_args(parser)
    return parser


def build_subcommand_parser() -> argparse.ArgumentParser:
    """Builds the full subcommand CLI parser."""
    parser = argparse.ArgumentParser(
        prog="voice-clone-tr",
        description="Zero-shot Turkish voice cloning toolkit powered by F5-TTS Flow Matching.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. synthesize
    p_synth = sub.add_parser("synthesize", help="Synthesize Turkish speech from a 5-12s reference clip.")
    _add_synthesis_args(p_synth)

    # 2. clean
    p_clean = sub.add_parser("clean", help="Clean and normalize a reference audio recording.")
    p_clean.add_argument("input", type=Path, help="Input reference audio file.")
    p_clean.add_argument("-o", "--output", type=Path, default=Path("clean_reference.wav"), help="Output WAV path.")
    p_clean.add_argument("--sr", type=int, default=24000, help="Target sample rate in Hz (default: 24000).")
    p_clean.add_argument("--hp-cutoff", type=float, default=75.0, help="High-pass cutoff Hz (default: 75.0).")
    p_clean.add_argument("--no-trim", action="store_true", help="Disable adaptive silence trimming.")

    # 3. analyze
    p_analyze = sub.add_parser("analyze", help="Inspect reference audio quality (duration, RMS, SNR, clipping).")
    p_analyze.add_argument("input", type=Path, help="Audio file to analyze.")
    p_analyze.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON report.")

    # 4. normalize
    p_norm = sub.add_parser("normalize", help="Preview Turkish TTS text normalization and prosody chunking.")
    norm_in = p_norm.add_mutually_exclusive_group(required=True)
    norm_in.add_argument("--text", type=str, help="Raw Turkish text string.")
    norm_in.add_argument("--file", type=Path, help="UTF-8 text/Markdown file.")
    p_norm.add_argument("--max-chars", type=int, default=220, help="Maximum chunk length (default: 220).")
    p_norm.add_argument("--chunks", action="store_true", help="Show prosody chunks.")
    p_norm.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON payload.")

    # 5. batch
    p_batch = sub.add_parser("batch", help="Synthesize multiple items from a JSON batch manifest.")
    p_batch.add_argument("--manifest", type=Path, required=True, help="JSON manifest array of {slug, text}.")
    p_batch.add_argument("--ref", "--ref-audio", dest="ref", type=Path, required=True, help="Reference voice clip.")
    p_batch.add_argument("--ref-text", type=str, default=GOLDEN_PANGRAM, help="Verbatim reference transcript.")
    p_batch.add_argument("--out-dir", type=Path, default=Path("outputs"), help="Directory for synthesized files.")
    p_batch.add_argument("--format", dest="audio_format", choices=["wav", "mp3", "webm", "opus"], default="wav")
    p_batch.add_argument("--checkpoint", type=str, default=DEFAULT_CHECKPOINT, choices=list(CHECKPOINT_PRESETS.keys()))
    p_batch.add_argument("--speed", type=float, default=1.0)
    p_batch.add_argument("--cfg", type=float, default=2.2)
    p_batch.add_argument("--nfe-step", type=int, default=32)
    p_batch.add_argument("--seed", type=int, default=42)
    p_batch.add_argument("--device", choices=["auto", "cuda", "cpu", "mps"], default="auto")
    p_batch.add_argument("--clean-ref", action="store_true")

    # 6. checkpoints
    p_ckpt = sub.add_parser("checkpoints", help="List supported Turkish F5-TTS Hugging Face checkpoints.")
    p_ckpt.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON array.")

    # 7. ui
    p_ui = sub.add_parser("ui", help="Launch the interactive Gradio Web UI (requires `pip install -e .[ui]`).")
    p_ui.add_argument("--host", type=str, default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    p_ui.add_argument("--port", type=int, default=7860, help="Port number (default: 7860).")
    p_ui.add_argument("--share", action="store_true", help="Create a temporary public Gradio share link.")

    return parser


def _run_synthesize(args: argparse.Namespace) -> int:
    if args.file:
        if not args.file.is_file():
            print(f"Error: Text file not found: {args.file}", file=sys.stderr)
            return 1
        text = args.file.read_text(encoding="utf-8")
    else:
        text = args.text

    ref_audio: Path = args.ref
    if not ref_audio.is_file():
        print(f"Error: Reference audio file not found: {ref_audio}", file=sys.stderr)
        return 1

    if args.clean_ref:
        cleaned_path = ref_audio.with_name(f"cleaned_{ref_audio.stem}.wav")
        print(f"Cleaning reference audio -> {cleaned_path}...")
        ref_audio = clean_reference_audio(ref_audio, cleaned_path)

    try:
        model, _ = load_model(
            device=args.device,
            checkpoint=args.checkpoint,
            ckpt_file=args.ckpt_file,
            vocab_file=args.vocab_file,
            model_arch=args.model_arch,
        )
        synthesize_text(
            model=model,
            ref_audio=ref_audio,
            ref_text=args.ref_text,
            target_text=text,
            output_path=args.out,
            speed=args.speed,
            cfg=args.cfg,
            nfe_step=args.nfe_step,
            seed=args.seed,
            max_chars=args.max_chars,
            normalize=not args.no_normalize,
        )
        return 0
    except Exception as exc:
        print(f"Synthesis failed: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Support legacy flat invocation: voice-clone-tr --text "..." --ref sample.wav
    if raw_args and raw_args[0] not in SUBCOMMANDS and raw_args[0] not in ("-h", "--help"):
        legacy_parser = build_parser()
        args = legacy_parser.parse_args(raw_args)
        return _run_synthesize(args)

    parser = build_subcommand_parser()
    args = parser.parse_args(raw_args)

    if args.command == "synthesize":
        return _run_synthesize(args)

    if args.command == "clean":
        try:
            out = clean_reference_audio(
                args.input,
                args.output,
                target_sr=args.sr,
                hp_cutoff=args.hp_cutoff,
                trim_silence=not args.no_trim,
            )
            report = analyze_reference_audio(out)
            print(
                f"Cleaned audio saved: {out} "
                f"({report.duration_sec:.2f}s, {report.sample_rate} Hz, "
                f"RMS {report.rms_dbfs:.1f} dBFS, status={report.status})"
            )
            return 0
        except Exception as exc:
            print(f"Clean failed: {exc}", file=sys.stderr)
            return 1

    if args.command == "analyze":
        try:
            report = analyze_reference_audio(args.input)
        except Exception as exc:
            print(f"Analysis failed: {exc}", file=sys.stderr)
            return 1
        if args.as_json:
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(f"File: {report.path} [{report.status.upper()}]")
            print(
                f"  Duration: {report.duration_sec:.2f}s | SR: {report.sample_rate} Hz | "
                f"Channels: {report.channels}"
            )
            print(
                f"  RMS: {report.rms_dbfs:.1f} dBFS | Peak: {report.peak_dbfs:.1f} dBFS | "
                f"SNR: ~{report.estimated_snr_db:.1f} dB | Clipping: {report.clipping_ratio * 100:.2f}%"
            )
            for issue in report.issues:
                print(f"  [!] {issue}")
            for rec in report.recommendations:
                print(f"  [>] {rec}")
        return 0 if report.status != "error" else 1

    if args.command == "normalize":
        if args.file:
            if not args.file.is_file():
                print(f"Error: Text file not found: {args.file}", file=sys.stderr)
                return 1
            raw_text = args.file.read_text(encoding="utf-8")
        else:
            raw_text = args.text
        normalized = normalize_turkish_text(raw_text)
        chunks = split_sentences(raw_text, max_chars=args.max_chars, normalize=True)
        if args.as_json:
            print(
                json.dumps(
                    {"normalized": normalized, "chunk_count": len(chunks), "chunks": chunks},
                    indent=2,
                    ensure_ascii=False,
                )
            )
        elif args.chunks:
            for idx, chunk in enumerate(chunks, 1):
                print(f"[{idx}] ({len(chunk)} chars) {chunk}")
        else:
            print(normalized)
        return 0

    if args.command == "batch":
        ref_audio = args.ref
        if not ref_audio.is_file():
            print(f"Error: Reference audio file not found: {ref_audio}", file=sys.stderr)
            return 1
        if args.clean_ref:
            ref_audio = clean_reference_audio(ref_audio, ref_audio.with_name(f"cleaned_{ref_audio.stem}.wav"))
        try:
            model, _ = load_model(device=args.device, checkpoint=args.checkpoint)
            results = synthesize_batch(
                model=model,
                ref_audio=ref_audio,
                ref_text=args.ref_text,
                manifest_path=args.manifest,
                output_dir=args.out_dir,
                audio_format=args.audio_format,
                speed=args.speed,
                cfg=args.cfg,
                nfe_step=args.nfe_step,
                seed=args.seed,
            )
            print(json.dumps(results, indent=2, ensure_ascii=False))
            return 0 if all(r.get("status") != "error" for r in results) else 2
        except Exception as exc:
            print(f"Batch synthesis failed: {exc}", file=sys.stderr)
            return 2

    if args.command == "checkpoints":
        presets = [p.to_dict() for p in list_checkpoints()]
        if args.as_json:
            print(json.dumps(presets, indent=2, ensure_ascii=False))
        else:
            for p in presets:
                default_tag = " (default)" if p["key"] == DEFAULT_CHECKPOINT else ""
                print(f"- {p['key']}{default_tag}: {p['repo_id']} [{p['format']}, {p['model_arch']}]")
                print(f"    {p['description']}")
        return 0

    if args.command == "ui":
        from .ui import launch_ui

        try:
            launch_ui(host=args.host, port=args.port, share=args.share)
            return 0
        except Exception as exc:
            print(f"UI failed to start: {exc}", file=sys.stderr)
            return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
