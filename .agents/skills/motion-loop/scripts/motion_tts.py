"""motion-loop TTS (EXPERIMENTAL): Windows built-in speech (System.Speech) -> WAV.

Use ONLY when the user explicitly asks for a voiceover. Quality is robotic; prefer a user-supplied
voice file. Windows only.

Usage: python motion_tts.py "metin" --out voice.wav [--rate 0] [--voice "Microsoft Tolga"] [--list] [--json]
"""
import argparse, json, platform, subprocess, sys
from pathlib import Path


def ps(script):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, text=True, encoding="utf-8", errors="ignore")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?")
    ap.add_argument("--out", default="voice.wav")
    ap.add_argument("--rate", type=int, default=0, help="-10..10")
    ap.add_argument("--voice")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if platform.system() != "Windows":
        print(json.dumps({"status": "error", "error": "Windows only", "experimental": True})); sys.exit(1)
    pre = "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    if a.list or not a.text:
        r = ps(pre + " $s.GetInstalledVoices() | % { $_.VoiceInfo.Name + '|' + $_.VoiceInfo.Culture }")
        voices = [l.split("|") for l in r.stdout.splitlines() if "|" in l]
        print(json.dumps({"status": "ok", "experimental": True, "voices": [{"name": n, "culture": c} for n, c in voices]}, ensure_ascii=False))
        return
    out = Path(a.out).resolve()
    txt = a.text.replace("'", "''")
    sel = f" $s.SelectVoice('{a.voice}');" if a.voice else \
        " $tr = $s.GetInstalledVoices() | ? { $_.VoiceInfo.Culture.Name -eq 'tr-TR' } | select -First 1; if ($tr) { $s.SelectVoice($tr.VoiceInfo.Name) };"
    r = ps(pre + sel + f" $s.Rate = {a.rate}; $s.SetOutputToWaveFile('{out}'); $s.Speak('{txt}'); $s.Dispose()")
    ok = out.exists() and out.stat().st_size > 1000
    res = {"status": "ok" if ok else "error", "experimental": True, "out": str(out)}
    if not ok: res["error"] = r.stderr.strip()[:300]
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
