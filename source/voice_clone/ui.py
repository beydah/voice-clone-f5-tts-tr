"""Interactive Gradio Web UI for Turkish zero-shot F5-TTS voice cloning.

Install optional UI dependencies before launching:
    pip install -e ".[ui]"
    voice-clone-tr ui --port 7860
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from .clean import analyze_reference_audio, clean_reference_audio
from .infer import CHECKPOINT_PRESETS, DEFAULT_CHECKPOINT, load_model, synthesize_text
from .phonetics import GOLDEN_PANGRAM, normalize_turkish_text, split_sentences

CONSENT_NOTICE_EN = (
    "I confirm this is my own voice or I have explicit, documented consent from the speaker, "
    "and I will not use generated audio for impersonation, fraud, or deception."
)

CONSENT_NOTICE_TR = (
    "Bu kaydın kendi sesim olduğunu veya konuşmacının açık, belgeli rızasına sahip olduğumu "
    "ve üretilen sesi taklit, dolandırıcılık veya yanıltma amacıyla kullanmayacağımı onaylıyorum."
)

_MODEL_CACHE: dict[tuple[str, str], tuple[Any, str]] = {}


def validate_consent(confirmed: bool) -> None:
    """Enforces explicit speaker consent before running voice synthesis."""
    if not confirmed:
        raise ValueError(
            "Explicit speaker consent confirmation is required before synthesis. "
            "Check the consent box to proceed."
        )


def preview_normalization(text: str, max_chars: int = 220) -> tuple[str, str]:
    """CPU-only helper returning normalized Turkish text and chunked JSON preview."""
    normalized = normalize_turkish_text(text)
    chunks = split_sentences(text, max_chars=max_chars, normalize=True)
    chunk_preview = "\n".join(f"[{i}] ({len(c)} chars) {c}" for i, c in enumerate(chunks, 1))
    return normalized, chunk_preview


def inspect_audio_json(audio_path: str | None) -> str:
    """Returns formatted JSON acoustic report for a reference audio upload."""
    if not audio_path:
        return json.dumps({"status": "idle", "message": "Upload a 5-12s WAV/MP3/M4A reference clip."}, indent=2)
    report = analyze_reference_audio(audio_path)
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


def _get_cached_model(checkpoint: str, device: str) -> Any:
    key = (checkpoint, device)
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = load_model(device=device, checkpoint=checkpoint)
    return _MODEL_CACHE[key][0]


def create_demo() -> Any:
    """Builds the 3-tab Gradio Blocks studio (requires optional `gradio` package)."""
    try:
        import gradio as gr
    except ImportError as exc:
        raise RuntimeError(
            "Gradio is not installed. Install optional UI dependencies with: pip install -e '.[ui]'"
        ) from exc

    theme = gr.themes.Monochrome(
        primary_hue="neutral",
        neutral_hue="zinc",
        font=["Inter", "ui-sans-serif", "system-ui"],
        font_mono=["ui-monospace", "SFMono-Regular", "Menlo", "Consolas"],
    )

    def run_clone(
        ref_audio_path: str | None,
        ref_text: str,
        target_text: str,
        checkpoint: str,
        device: str,
        clean_ref: bool,
        normalize_text: bool,
        speed: float,
        cfg: float,
        nfe_step: int,
        seed: int,
        consent_ok: bool,
    ) -> tuple[str | None, str]:
        validate_consent(consent_ok)
        if not ref_audio_path:
            raise gr.Error("Please upload a 5-12 second reference voice recording.")
        if not target_text.strip():
            raise gr.Error("Please enter Turkish text to synthesize.")

        work_dir = Path(tempfile.mkdtemp(prefix="voice_clone_ui_"))
        ref_path = Path(ref_audio_path)
        if clean_ref:
            ref_path = clean_reference_audio(ref_path, work_dir / "cleaned_ref.wav")

        model = _get_cached_model(checkpoint, device)
        result = synthesize_text(
            model=model,
            ref_audio=ref_path,
            ref_text=ref_text.strip() or GOLDEN_PANGRAM,
            target_text=target_text,
            output_path=work_dir / "cloned_output.wav",
            speed=float(speed),
            cfg=float(cfg),
            nfe_step=int(nfe_step),
            seed=int(seed),
            normalize=bool(normalize_text),
        )
        metrics = (
            f"Duration: {result.duration_sec:.2f}s | Elapsed: {result.elapsed_sec:.2f}s | "
            f"RTF: {result.rtf:.2f} | Chunks: {result.chunk_count} | SR: {result.sample_rate} Hz"
        )
        return str(result.output_path), metrics

    def run_clean_studio(audio_path: str | None, target_sr: int) -> tuple[str | None, str]:
        if not audio_path:
            raise gr.Error("Upload a reference recording first.")
        work_dir = Path(tempfile.mkdtemp(prefix="voice_clone_clean_"))
        out_wav = clean_reference_audio(audio_path, work_dir / "studio_clean.wav", target_sr=int(target_sr))
        report = analyze_reference_audio(out_wav)
        return str(out_wav), json.dumps(report.to_dict(), indent=2, ensure_ascii=False)

    with gr.Blocks(title="voice-clone-f5-tts-tr Studio", theme=theme) as demo:
        gr.Markdown(
            "# voice-clone-f5-tts-tr\n"
            "**Zero-Shot Turkish Voice Cloning Studio** · F5-TTS Flow Matching · "
            "Turkish Text Normalization & Reference Audio QA"
        )

        with gr.Tabs():
            with gr.Tab("Zero-Shot Cloning"):
                with gr.Row():
                    with gr.Column(scale=1):
                        ref_audio = gr.Audio(
                            label="Reference Voice (5-12s clean mono)",
                            type="filepath",
                        )
                        ref_qa = gr.Code(
                            label="Reference Quality Pre-Flight Report",
                            language="json",
                            interactive=False,
                        )
                        ref_text = gr.Textbox(
                            label="Reference Transcript (verbatim)",
                            value=GOLDEN_PANGRAM,
                            lines=3,
                        )
                        clean_ref = gr.Checkbox(
                            label="Auto-clean reference audio (24 kHz mono, 75 Hz HPF, VAD, -16 dBFS)",
                            value=True,
                        )

                    with gr.Column(scale=1):
                        target_text = gr.Textbox(
                            label="Turkish Script to Synthesize",
                            placeholder="Örn: Toplantı 15.03.2026 saat 14:30'da, bütçe %18 KDV ile 1.250,50 ₺.",
                            lines=5,
                        )
                        with gr.Row():
                            checkpoint = gr.Dropdown(
                                label="Turkish Checkpoint",
                                choices=list(CHECKPOINT_PRESETS.keys()),
                                value=DEFAULT_CHECKPOINT,
                            )
                            device = gr.Dropdown(
                                label="Device",
                                choices=["auto", "cuda", "mps", "cpu"],
                                value="auto",
                            )
                        with gr.Row():
                            speed = gr.Slider(0.7, 1.4, value=1.0, step=0.05, label="Speed")
                            cfg = gr.Slider(1.0, 3.5, value=2.2, step=0.1, label="CFG Strength")
                            nfe_step = gr.Slider(16, 64, value=32, step=4, label="ODE Steps (NFE)")
                            seed = gr.Number(value=42, precision=0, label="Seed")

                        normalize_text = gr.Checkbox(
                            label="Enable Turkish Text Normalization (numbers, dates, currencies, tech phonetics)",
                            value=True,
                        )
                        consent_box = gr.Checkbox(label=CONSENT_NOTICE_EN, value=False)
                        synth_btn = gr.Button("Synthesize Turkish Speech", variant="primary")
                        out_audio = gr.Audio(label="Synthesized Output", type="filepath")
                        metrics_out = gr.Textbox(label="Telemetry", interactive=False)

                ref_audio.change(fn=inspect_audio_json, inputs=[ref_audio], outputs=[ref_qa])
                synth_btn.click(
                    fn=run_clone,
                    inputs=[
                        ref_audio,
                        ref_text,
                        target_text,
                        checkpoint,
                        device,
                        clean_ref,
                        normalize_text,
                        speed,
                        cfg,
                        nfe_step,
                        seed,
                        consent_box,
                    ],
                    outputs=[out_audio, metrics_out],
                )

            with gr.Tab("Turkish Normalizer Playground (CPU)"):
                norm_in = gr.Textbox(
                    label="Raw Turkish Input",
                    value="Sayın Prof. Dr. Ahmet Yılmaz 15.03.2026 saat 14:30'da %18 KDV ile 1.250,50 ₺ bütçeli API'yi Next.js projesinde tanıttı.",
                    lines=4,
                )
                max_chars_slider = gr.Slider(80, 320, value=220, step=10, label="Max Chunk Length (chars)")
                norm_btn = gr.Button("Preview Normalization & Chunks", variant="primary")
                norm_out = gr.Textbox(label="Normalized Spoken Turkish", lines=4, interactive=False)
                chunks_out = gr.Textbox(label="Prosody Chunks", lines=6, interactive=False)
                norm_btn.click(
                    fn=preview_normalization,
                    inputs=[norm_in, max_chars_slider],
                    outputs=[norm_out, chunks_out],
                )

            with gr.Tab("Reference Audio Studio (CPU)"):
                studio_in = gr.Audio(label="Raw Voice Recording", type="filepath")
                studio_sr = gr.Radio(choices=[24000, 48000], value=24000, label="Target Sample Rate (Hz)")
                studio_btn = gr.Button("Clean & Normalize Recording", variant="primary")
                studio_out = gr.Audio(label="Studio Cleaned WAV", type="filepath")
                studio_report = gr.Code(label="Post-Clean Acoustic Report", language="json", interactive=False)
                studio_btn.click(
                    fn=run_clean_studio,
                    inputs=[studio_in, studio_sr],
                    outputs=[studio_out, studio_report],
                )

    return demo


def launch_ui(host: str = "127.0.0.1", port: int = 7860, share: bool = False) -> None:
    """Launches the Gradio Web UI locally (binds 127.0.0.1 by default for security)."""
    demo = create_demo()
    demo.launch(server_name=host, server_port=port, share=share)
