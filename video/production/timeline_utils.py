"""Shared timeline and audio mastering utilities for PyroGate Demo and Reel builds."""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIDEO_DIR = ROOT / "video"
AUDIO_DIR = VIDEO_DIR / "audio"
MUSIC_FILE = AUDIO_DIR / "music" / "placid_ambient_musiclfiles.ogg"
FONTS_DIR = VIDEO_DIR / "assets" / "branding" / "fonts"
CACHE_DIR = VIDEO_DIR / "production" / "cache"

# Pacing speed factor for Demo (< 5:00 runtime while keeping pitch via FFmpeg atempo).
DEMO_SPEED = 1.14


def run_cmd(cmd: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(ROOT),
        check=check,
        text=True,
        capture_output=capture,
    )


def _wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _prepare_sped_asset(item: dict, speed: float) -> tuple[Path, Path, float]:
    """Generate cached pitch-preserved sped WAV and proportionally scaled words JSON."""
    src_wav = Path(item["wav"])
    src_words = Path(item["words_json"])
    if abs(speed - 1.0) < 1e-6:
        return src_wav, src_words, float(item["duration"])

    tag = f"{speed:.3f}".replace(".", "_")
    speed_dir = CACHE_DIR / f"audio_{tag}x"
    speed_dir.mkdir(parents=True, exist_ok=True)
    seg_id = str(item["id"])
    out_wav = speed_dir / f"{seg_id}.wav"
    out_words = speed_dir / f"{seg_id}.words.json"

    src_dur = float(item["duration"])
    if not out_wav.exists() or out_wav.stat().st_size == 0:
        run_cmd([
            "ffmpeg", "-y",
            "-i", str(src_wav),
            "-af", f"atempo={speed:.5f}",
            "-ar", "48000", "-ac", "1",
            "-c:a", "pcm_s16le",
            str(out_wav),
        ], capture=True)

    actual_dur = _wav_duration(out_wav)
    scale = actual_dur / src_dur if src_dur > 0 else 1.0 / speed
    words = json.loads(src_words.read_text(encoding="utf-8"))
    scaled_words = [
        {
            **w,
            "start": round(float(w["start"]) * scale, 4),
            "end": round(float(w["end"]) * scale, 4),
        }
        for w in words
    ]
    out_words.write_text(json.dumps(scaled_words, indent=2), encoding="utf-8")
    return out_wav, out_words, round(actual_dur, 4)


def build_demo_timeline() -> tuple[list[dict], list[dict], float]:
    """Return (segments_timeline, chapters, total_duration_s) for Demo (< 5:00 @ DEMO_SPEED)."""
    manifest = json.loads((AUDIO_DIR / "narration" / "demo" / "manifest.json").read_text(encoding="utf-8"))
    t = 0.0
    timeline: list[dict] = []
    inter_gap = round(0.64 / DEMO_SPEED, 4)
    intra_gap = round(0.30 / DEMO_SPEED, 4)
    end_hold = round(1.50 / DEMO_SPEED, 4)
    dissolve_half = 0.15

    for i, item in enumerate(manifest):
        wav_path, words_path, dur = _prepare_sped_asset(item, DEMO_SPEED)
        gap = 0.0
        if i < len(manifest) - 1:
            gap = inter_gap if manifest[i + 1]["chapter"] != item["chapter"] else intra_gap
        else:
            gap = end_hold
        timeline.append({
            **item,
            "wav": str(wav_path),
            "words_json": str(words_path),
            "duration": dur,
            "speed": DEMO_SPEED,
            "start_s": round(t, 4),
            "end_s": round(t + dur, 4),
            "gap_after": gap,
        })
        t += dur + gap

    total_dur = round(t, 4)

    # Group into chapters with exact 0.30s dissolve centered inside inter-chapter silence
    chapters: list[dict] = []
    cur_name = None
    cur_segs: list[dict] = []
    for seg in timeline:
        if seg["chapter"] != cur_name:
            if cur_segs:
                chapters.append({"chapter": cur_name, "segments": cur_segs})
            cur_name = seg["chapter"]
            cur_segs = [seg]
        else:
            cur_segs.append(seg)
    if cur_segs:
        chapters.append({"chapter": cur_name, "segments": cur_segs})

    for idx, ch in enumerate(chapters):
        if idx == 0:
            ch["vis_start"] = 0.0
        else:
            prev_last = chapters[idx - 1]["segments"][-1]
            ch["vis_start"] = round(prev_last["end_s"] + (inter_gap / 2.0) - dissolve_half, 4)

        if idx < len(chapters) - 1:
            last = ch["segments"][-1]
            ch["vis_end"] = round(last["end_s"] + (inter_gap / 2.0) + dissolve_half, 4)
        else:
            ch["vis_end"] = total_dur

        ch["vis_dur"] = round(ch["vis_end"] - ch["vis_start"], 4)

    return timeline, chapters, total_dur


def build_reel_timeline() -> tuple[list[dict], float]:
    """Return (segments_timeline, total_duration_s) for Reel (target 50-55s)."""
    manifest = json.loads((AUDIO_DIR / "narration" / "reel" / "manifest.json").read_text(encoding="utf-8"))
    t = 0.0
    timeline: list[dict] = []
    for i, item in enumerate(manifest):
        dur = float(item["duration"])
        gap = 0.20 if i < len(manifest) - 1 else 0.30
        vis_start = 0.0 if i == 0 else round(t - 0.10, 4)
        vis_end = round(t + dur + (0.10 if i < len(manifest) - 1 else gap), 4)
        timeline.append({
            **item,
            "start_s": round(t, 4),
            "end_s": round(t + dur, 4),
            "gap_after": gap,
            "vis_start": vis_start,
            "vis_end": vis_end,
            "vis_dur": round(vis_end - vis_start, 4),
        })
        t += dur + gap

    return timeline, round(t, 4)


def build_narration_wav(timeline: list[dict], total_dur: float, out_wav: Path) -> None:
    """Assemble exact-timed 48kHz stereo PCM narration track from manifest WAVs."""
    sr = 48000
    channels = 2
    sampwidth = 2
    total_frames = int(round(total_dur * sr))
    buf = bytearray(total_frames * channels * sampwidth)

    for seg in timeline:
        wav_path = Path(seg["wav"])
        with wave.open(str(wav_path), "rb") as wf:
            assert wf.getframerate() == sr, f"{wav_path} sample rate {wf.getframerate()} != {sr}"
            raw = wf.readframes(wf.getnframes())
            src_ch = wf.getnchannels()

        start_frame = int(round(float(seg["start_s"]) * sr))
        if src_ch == 1:
            stereo_bytes = bytearray(len(raw) * 2)
            mv_src = memoryview(raw).cast("h")
            mv_dst = memoryview(stereo_bytes).cast("h")
            mv_dst[0::2] = mv_src
            mv_dst[1::2] = mv_src
            payload = bytes(stereo_bytes)
        else:
            payload = raw

        byte_offset = start_frame * channels * sampwidth
        end_byte = min(len(buf), byte_offset + len(payload))
        buf[byte_offset:end_byte] = payload[: end_byte - byte_offset]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sr)
        wf.writeframes(buf)


def master_audio(
    narration_wav: Path,
    out_master_wav: Path,
    total_dur: float,
    *,
    music_db: float,
    speech_end_s: float,
    swell_end_music: bool = False,
) -> None:
    """Loop music smoothly, duck under voice, mix, and 2-pass loudnorm to -14 LUFS / -1.5 dBTP."""
    out_master_wav.parent.mkdir(parents=True, exist_ok=True)
    premix_wav = out_master_wav.with_name(out_master_wav.stem + "_premix.wav")

    base_gain = 10 ** (music_db / 20.0)
    if swell_end_music:
        swell_gain = 10 ** (-20.5 / 20.0)
        s0 = max(0.0, speech_end_s - 0.1)
        vol_expr = (
            f"if(lt(t,{s0:.3f}),{base_gain:.6f},"
            f"if(lt(t,{s0 + 0.55:.3f}),{base_gain:.6f}+({swell_gain - base_gain:.6f})*(t-{s0:.3f})/0.55,"
            f"{swell_gain:.6f}))"
        )
        fade_out_st = max(0.0, total_dur - 1.05)
        fade_out_d = 1.05
    else:
        vol_expr = f"{base_gain:.6f}"
        fade_out_st = max(0.0, total_dur - 1.5)
        fade_out_d = 1.5

    music_filter = (
        "[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit=3[m1][m2][m3];"
        "[m1][m2]acrossfade=d=2.5:c1=tri:c2=tri[m12];"
        "[m12][m3]acrossfade=d=2.5:c1=tri:c2=tri,"
        f"atrim=0:{total_dur:.4f},asetpts=PTS-STARTPTS,"
        f"volume='{vol_expr}':eval=frame,"
        f"afade=t=in:st=0:d=1.0,"
        f"afade=t=out:st={fade_out_st:.3f}:d={fade_out_d:.3f}[mus];"
        "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[vox];"
        "[vox][mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix]"
    )

    run_cmd([
        "ffmpeg", "-y",
        "-i", narration_wav,
        "-i", MUSIC_FILE,
        "-filter_complex", music_filter,
        "-map", "[mix]",
        "-c:a", "pcm_f32le",
        premix_wav,
    ])

    probe = run_cmd([
        "ffmpeg", "-hide_banner",
        "-i", premix_wav,
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json",
        "-f", "null", "-",
    ], capture=True)
    stderr = probe.stderr
    j_start = stderr.rfind("{")
    j_end = stderr.rfind("}")
    stats = json.loads(stderr[j_start : j_end + 1])

    ln_filter = (
        f"loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']},"
        "alimiter=limit=-1.5dB:level=disabled"
    )
    run_cmd([
        "ffmpeg", "-y",
        "-i", premix_wav,
        "-af", ln_filter,
        "-ar", "48000", "-ac", "2",
        "-c:a", "pcm_s16le",
        out_master_wav,
    ])
    premix_wav.unlink(missing_ok=True)
