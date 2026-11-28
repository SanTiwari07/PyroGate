"""Generate synchronized SRT and ASS captions from NarraReel aligned word timings + clean caption_text."""

from __future__ import annotations

import json
import re
from pathlib import Path

HIGHLIGHT_WORDS = {
    "pyrogate", "pyrogate.", "yolox-nano", "onnx", "esp32", "wokwi", "fastapi", "sqlite",
    "sha-256", "95.6%", "0°", "90°", "180°", "quarantine", "e-stop", "e-stop.",
    "fail", "safe.", "fire", "compactors,", "deterministic", "advisory",
}


def fmt_srt(t: float) -> str:
    ms = max(0, int(round(t * 1000)))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_ass(t: float) -> str:
    cs = max(0, int(round(t * 100)))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6_000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def split_chunks(text: str, max_words: int = 8, max_chars: int = 44) -> list[str]:
    words = text.split()
    chunks: list[str] = []
    cur: list[str] = []
    for w in words:
        cand = " ".join([*cur, w])
        if cur and (len(cur) >= max_words or len(cand) > max_chars):
            chunks.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
            if w.endswith((".", "!", "?", ";", ":")) and len(cur) >= 3:
                chunks.append(" ".join(cur))
                cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def wrap_two_lines(chunk: str, max_line: int = 24) -> str:
    if len(chunk) <= max_line:
        return chunk
    words = chunk.split()
    mid = len(chunk) / 2
    best_i = 1
    best_diff = 1e9
    acc = 0
    for i in range(1, len(words)):
        acc += len(words[i - 1]) + (1 if i > 1 else 0)
        diff = abs(acc - mid)
        if diff < best_diff:
            best_diff = diff
            best_i = i
    return " ".join(words[:best_i]) + r"\N" + " ".join(words[best_i:])


def style_ass_text(chunk: str) -> str:
    wrapped = wrap_two_lines(chunk, max_line=23)
    out_lines = []
    for line in wrapped.split(r"\N"):
        styled_words = []
        for token in line.split(" "):
            clean = token.lower().strip(",.;:!?()[]{}")
            if clean in HIGHLIGHT_WORDS or token.lower() in HIGHLIGHT_WORDS:
                # ASS BGR color for #FF987E -> &H007E98FF&
                styled_words.append(r"{\c&H007E98FF&}" + token + r"{\c&H00EFF5F7&}")
            else:
                styled_words.append(token)
        out_lines.append(" ".join(styled_words))
    return r"\N".join(out_lines)


def build_captions(timeline: list[dict], out_srt: Path, out_ass: Path | None = None, *, is_reel: bool = False) -> None:
    srt_blocks: list[str] = []
    ass_events: list[str] = []
    idx = 1

    for entry in timeline:
        words_path = Path(entry["words_json"])
        words = json.loads(words_path.read_text(encoding="utf-8"))
        seg_offset = float(entry["start_s"])
        speech_start = float(words[0]["start"]) if words else 0.2
        speech_end = float(words[-1]["end"]) if words else max(0.5, float(entry["duration"]) - 0.3)

        caption_text = entry["caption_text"].strip()
        chunks = split_chunks(
            caption_text,
            max_words=5 if is_reel else 10,
            max_chars=28 if is_reel else 54,
        )
        total_chars = sum(max(1, len(re.sub(r"\s+", "", c))) for c in chunks)
        span = max(0.4, speech_end - speech_start)
        cursor = speech_start

        for ci, chunk in enumerate(chunks):
            weight = max(1, len(re.sub(r"\s+", "", chunk))) / total_chars
            c_start = seg_offset + cursor
            c_end = seg_offset + (speech_end if ci == len(chunks) - 1 else cursor + span * weight)
            cursor += span * weight

            # Pad last chunk slightly for readability if segment continues
            if ci == len(chunks) - 1:
                c_end = min(seg_offset + float(entry["duration"]) - 0.05, c_end + 0.15)

            srt_blocks.append(f"{idx}\n{fmt_srt(c_start)} --> {fmt_srt(c_end)}\n{chunk}\n")
            idx += 1

            if out_ass is not None:
                ass_events.append(
                    f"Dialogue: 0,{fmt_ass(c_start)},{fmt_ass(c_end)},Default,,0,0,0,,{style_ass_text(chunk)}"
                )

    out_srt.parent.mkdir(parents=True, exist_ok=True)
    out_srt.write_text("\n".join(srt_blocks), encoding="utf-8")

    if out_ass is not None:
        header = """[Script Info]
Title: PyroGate Reel Captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Inter,52,&H00EFF5F7,&H007E98FF,&H1E1B1E19,&H1E1B1E19,1,0,0,0,100,100,0,0,3,14,0,2,68,160,395,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        out_ass.write_text(header + "\n".join(ass_events) + "\n", encoding="utf-8")
