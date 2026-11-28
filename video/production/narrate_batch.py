"""Batch narration synthesizer for PyroGate videos using NarraReel's cloned voice."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from narrareel.engines.registry import resolve_voice
from narrareel.jobs.workspace import Workspace
from narrareel.models import VoiceSelection
from narrareel.pipeline.speak import speak

VOICE_REF = "chatterbox:sanskar-tiwari-good-voice"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--segments", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--energy", type=float, default=0.55)
    parser.add_argument("--only", nargs="*", default=None, help="Optional subset of segment IDs")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    segments = json.loads(args.segments.read_text(encoding="utf-8"))
    if isinstance(segments, dict) and "segments" in segments:
        segments = segments["segments"]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    selection = VoiceSelection.parse(VOICE_REF, speed=1.0, energy=args.energy)
    engine, info = resolve_voice(selection)
    if not info:
        print(f"ERROR: Voice {VOICE_REF} not found.", file=sys.stderr)
        return 1
    engine.prepare()

    manifest = []
    only_set = set(args.only) if args.only else None

    for seg in segments:
        seg_id = seg["id"]
        seg_dir = args.out_dir / seg_id
        wav_path = seg_dir / "voice.wav"
        words_path = seg_dir / "words.json"

        if only_set and seg_id not in only_set:
            if wav_path.is_file() and words_path.is_file():
                import wave
                with wave.open(str(wav_path), "rb") as wf:
                    dur = wf.getnframes() / wf.getframerate()
                manifest.append({
                    **seg,
                    "wav": str(wav_path),
                    "words_json": str(words_path),
                    "duration": round(dur, 3),
                })
            continue

        if args.force and seg_dir.exists():
            for child in seg_dir.iterdir():
                if child.is_file():
                    child.unlink()

        ws = Workspace(seg_dir)
        text = seg.get("tts_text") or seg["caption_text"]
        print(f"[{seg_id}] Synthesizing ({len(text.split())} words)...", flush=True)
        res = speak(
            text,
            selection,
            ws,
            timing="aligned",
            loudness=-14.0,
            energy_processing=True,
            engine=engine,
        )
        manifest.append({
            **seg,
            "wav": str(res.audio_wav),
            "words_json": str(seg_dir / "words.json"),
            "srt": str(seg_dir / "captions.srt"),
            "duration": round(res.duration, 3),
        })
        print(f"[{seg_id}] Done -> {res.duration:.2f}s", flush=True)

    manifest_path = args.out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total_speech = sum(m["duration"] for m in manifest)
    print(f"Wrote {manifest_path} ({len(manifest)} segments, total speech {total_speech:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
