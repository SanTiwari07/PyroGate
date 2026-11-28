"""Build PyroGate Product Demo MP4 (1920x1080, 30fps) + demo.srt + demo_chapters.txt."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_captions import build_captions
from render_scenes_batch import snap_frames
from timeline_utils import (
    CACHE_DIR,
    DEMO_SPEED,
    ROOT,
    VIDEO_DIR,
    build_demo_timeline,
    build_narration_wav,
    master_audio,
    run_cmd,
)

REC_APP = VIDEO_DIR / "recordings" / "application"
REC_LAB = VIDEO_DIR / "recordings" / "virtual-lab"
REC_WOKWI = VIDEO_DIR / "recordings" / "wokwi"
SCENES_CACHE = CACHE_DIR / "scenes"
OVERLAYS_DIR = CACHE_DIR / "overlays"
WORK_DIR = CACHE_DIR / "demo_work"
OUT_MP4 = VIDEO_DIR / "exports" / "demo" / "pyrogate-product-demo.mp4"
OUT_SRT = VIDEO_DIR / "captions" / "demo.srt"
OUT_CHAPTERS = VIDEO_DIR / "captions" / "demo_chapters.txt"


def fmt_mmss(sec: float) -> str:
    s = int(round(sec))
    m, s = divmod(s, 60)
    return f"{m:02d}:{s:02d}"


def render_webm_slice(
    src_webm: Path,
    src_start: float,
    src_end: float,
    target_frames: int,
    out_mp4: Path,
    *,
    badge_png: Path | None = None,
) -> None:
    """Trim a 1920x1080 webm slice, stretch smoothly to exact target_frames @ 30fps, optional badge."""
    src_dur = src_end - src_start
    target_dur = target_frames / 30.0
    speed = target_dur / src_dur

    inputs = ["-ss", f"{src_start:.3f}", "-t", f"{src_dur:.3f}", "-i", str(src_webm)]
    if badge_png is not None:
        inputs += ["-loop", "1", "-i", str(badge_png)]
        vf = (
            f"[0:v]fps=30,setpts=(PTS-STARTPTS)*{speed:.6f},"
            f"scale=1920:1080:flags=lanczos,setsar=1,"
            f"tpad=stop_mode=clone:stop_duration=1.0[base];"
            f"[base][1:v]overlay=0:0[v]"
        )
    else:
        vf = (
            f"[0:v]fps=30,setpts=(PTS-STARTPTS)*{speed:.6f},"
            f"scale=1920:1080:flags=lanczos,setsar=1,"
            f"tpad=stop_mode=clone:stop_duration=1.0[v]"
        )

    run_cmd([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", vf,
        "-map", "[v]",
        "-frames:v", str(target_frames),
        "-r", "30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
        "-an",
        str(out_mp4),
    ])


def render_wokwi_framed(
    src_webm: Path,
    src_start: float,
    src_end: float,
    target_frames: int,
    legend_png: Path,
    out_mp4: Path,
) -> None:
    """Frame right Simulation+Serial pane (crop=965:1080:955:0) alongside dark left legend panel."""
    src_dur = src_end - src_start
    target_dur = target_frames / 30.0
    speed = target_dur / src_dur

    vf = (
        f"[0:v]fps=30,setpts=(PTS-STARTPTS)*{speed:.6f},"
        f"crop=965:1080:955:0,setsar=1,"
        f"tpad=stop_mode=clone:stop_duration=1.0[pane];"
        f"[1:v]scale=955:1080[leg];"
        f"color=c=0x191e1b:s=1920x1080:r=30[bg];"
        f"[bg][leg]overlay=0:0:shortest=1[left];"
        f"[left][pane]overlay=955:0:shortest=1[v]"
    )
    run_cmd([
        "ffmpeg", "-y",
        "-ss", f"{src_start:.3f}", "-t", f"{src_dur:.3f}", "-i", str(src_webm),
        "-loop", "1", "-i", str(legend_png),
        "-filter_complex", vf,
        "-map", "[v]",
        "-frames:v", str(target_frames),
        "-r", "30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
        "-an",
        str(out_mp4),
    ])


def concat_clips(clips: list[Path], out_mp4: Path, expected_frames: int) -> None:
    if len(clips) == 1:
        run_cmd([
            "ffmpeg", "-y", "-i", str(clips[0]),
            "-vf", "setsar=1,fps=30",
            "-frames:v", str(expected_frames),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
            "-an", str(out_mp4),
        ])
        return

    lst = out_mp4.with_suffix(".txt")
    lst.write_text("\n".join(f"file '{c.as_posix()}'" for c in clips), encoding="utf-8")
    run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
        "-vf", "setsar=1,fps=30",
        "-frames:v", str(expected_frames),
        "-r", "30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
        "-an", str(out_mp4),
    ])


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    OUT_SRT.parent.mkdir(parents=True, exist_ok=True)

    timeline, chapters, total_dur = build_demo_timeline()
    total_frames = snap_frames(total_dur)
    seg_by_id = {s["id"]: s for s in timeline}

    # Exact frame boundaries for each chapter
    ch_bounds: list[tuple[int, int, int]] = []
    for i, ch in enumerate(chapters):
        sf = 0 if i == 0 else snap_frames(ch["vis_start"])
        ef = total_frames if i == len(chapters) - 1 else snap_frames(ch["vis_end"])
        ch_bounds.append((sf, ef, ef - sf))

    # 1. Captions & Chapter list
    build_captions(timeline, OUT_SRT, out_ass=None, is_reel=False)

    chapter_lines = ["# PyroGate Product Demo — Chapters", ""]
    ffmeta_lines = [";FFMETADATA1"]
    for i, ch in enumerate(chapters):
        c_start = ch["segments"][0]["start_s"]
        c_end = total_dur if i == len(chapters) - 1 else chapters[i + 1]["segments"][0]["start_s"]
        chapter_lines.append(f"{fmt_mmss(c_start)} {ch['chapter']} ({c_start:.2f}s - {c_end:.2f}s)")
        ffmeta_lines += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={int(round(c_start * 1000))}",
            f"END={int(round(c_end * 1000))}",
            f"title={ch['chapter']}",
        ]
    OUT_CHAPTERS.write_text("\n".join(chapter_lines) + "\n", encoding="utf-8")
    ffmeta_path = WORK_DIR / "ffmetadata.txt"
    ffmeta_path.write_text("\n".join(ffmeta_lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_SRT} and {OUT_CHAPTERS}")

    # 2. Audio mastering
    narr_wav = WORK_DIR / "demo_narration.wav"
    master_wav = WORK_DIR / "demo_master.wav"
    build_narration_wav(timeline, total_dur, narr_wav)
    speech_end_s = timeline[-1]["end_s"]
    master_audio(
        narr_wav,
        master_wav,
        total_dur,
        music_db=-29.0,
        speech_end_s=speech_end_s,
        swell_end_music=True,
    )
    print(f"Mastered audio: {master_wav}")

    # 3. Build each chapter video
    app_01 = REC_APP / "app_01_landing.webm"
    app_02 = REC_APP / "app_02_live_battery_upload.webm"
    app_03 = REC_APP / "app_03_uncertain_and_blur.webm"
    app_04 = REC_LAB / "app_04_diagnostic_recycle_and_lab.webm"
    app_05 = REC_APP / "app_05_history_and_technology.webm"
    wokwi = REC_WOKWI / "wokwi_standalone.webm"

    ch_mp4s: list[Path] = []

    # --- Chapter 1 ---
    ch1_out = WORK_DIR / "ch1.mp4"
    concat_clips([SCENES_CACHE / "demo_ch1_problem.mp4"], ch1_out, ch_bounds[0][2])
    ch_mp4s.append(ch1_out)

    # --- Chapter 2 ---
    ch2_out = WORK_DIR / "ch2.mp4"
    concat_clips([SCENES_CACHE / "demo_ch2_safety_gap.mp4"], ch2_out, ch_bounds[1][2])
    ch_mp4s.append(ch2_out)

    # --- Chapter 3: demo_05 + demo_06 ---
    ch3_sf, ch3_ef, ch3_n = ch_bounds[2]
    cut_05_06 = snap_frames(seg_by_id["demo_05"]["end_s"] + 0.15)
    c05 = WORK_DIR / "seg_05.mp4"
    render_webm_slice(app_01, 0.0, 10.5, cut_05_06 - ch3_sf, c05)
    ch3_out = WORK_DIR / "ch3.mp4"
    concat_clips([c05, SCENES_CACHE / "demo_ch3_three_stages.mp4"], ch3_out, ch3_n)
    ch_mp4s.append(ch3_out)

    # --- Chapter 4: demo_07 .. demo_12 ---
    ch4_sf, ch4_ef, ch4_n = ch_bounds[3]
    cuts_ch4 = [
        ch4_sf,
        snap_frames(seg_by_id["demo_07"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_08"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_09"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_10"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_11"]["end_s"] + 0.15),
        ch4_ef,
    ]
    c07 = WORK_DIR / "seg_07.mp4"
    c08 = WORK_DIR / "seg_08.mp4"
    c09 = WORK_DIR / "seg_09.mp4"
    c10 = WORK_DIR / "seg_10.mp4"
    c11a = WORK_DIR / "seg_11a.mp4"
    c11b = WORK_DIR / "seg_11b.mp4"
    c12 = WORK_DIR / "seg_12.mp4"
    render_webm_slice(app_01, 7.5, 19.36, cuts_ch4[1] - cuts_ch4[0], c07)
    render_webm_slice(app_02, 0.0, 15.8, cuts_ch4[2] - cuts_ch4[1], c08)
    render_webm_slice(app_03, 0.0, 13.8, cuts_ch4[3] - cuts_ch4[2], c09)
    render_webm_slice(app_03, 14.8, 26.24, cuts_ch4[4] - cuts_ch4[3], c10)
    n11 = cuts_ch4[5] - cuts_ch4[4]
    n11a = int(round(n11 * (3.4 / 10.8)))
    render_webm_slice(app_02, 12.8, 16.2, n11a, c11a)
    render_webm_slice(app_02, 28.5, 35.9, n11 - n11a, c11b)
    render_webm_slice(app_04, 2.2, 12.8, cuts_ch4[6] - cuts_ch4[5], c12)
    ch4_out = WORK_DIR / "ch4.mp4"
    concat_clips([c07, c08, c09, c10, c11a, c11b, c12], ch4_out, ch4_n)
    ch_mp4s.append(ch4_out)

    # --- Chapter 5: demo_13 .. demo_16 ---
    ch5_sf, ch5_ef, ch5_n = ch_bounds[4]
    cuts_ch5 = [
        ch5_sf,
        snap_frames(seg_by_id["demo_13"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_14"]["end_s"] + 0.15),
        snap_frames(seg_by_id["demo_15"]["end_s"] + 0.15),
        ch5_ef,
    ]
    n13 = cuts_ch5[1] - cuts_ch5[0]
    n13a = int(round(n13 * (11.0 / 14.8)))
    c13a = WORK_DIR / "seg_13a.mp4"
    c13b = WORK_DIR / "seg_13b.mp4"
    render_webm_slice(app_02, 16.5, 27.5, n13a, c13a)
    render_webm_slice(app_05, 23.0, 26.8, n13 - n13a, c13b)

    # demo_14 splits at +10.08s/DEMO_SPEED ("holds at ninety." -> "With an object present...")
    cut_14_mid = snap_frames(seg_by_id["demo_14"]["start_s"] + (10.08 / DEMO_SPEED))
    c14a = WORK_DIR / "seg_14a.mp4"
    c14b = WORK_DIR / "seg_14b.mp4"
    render_webm_slice(app_04, 13.0, 25.5, cut_14_mid - cuts_ch5[1], c14a)
    render_wokwi_framed(wokwi, 57.5, 70.5, cuts_ch5[2] - cut_14_mid, OVERLAYS_DIR / "wokwi_legend_14.png", c14b)

    # demo_15 splits at +7.44s/DEMO_SPEED ("rejects commands." -> "Releasing the switch...")
    cut_15_mid = snap_frames(seg_by_id["demo_15"]["start_s"] + (7.44 / DEMO_SPEED))
    c15a = WORK_DIR / "seg_15a.mp4"
    c15b = WORK_DIR / "seg_15b.mp4"
    render_webm_slice(app_04, 26.2, 33.8, cut_15_mid - cuts_ch5[2], c15a)
    render_wokwi_framed(wokwi, 71.2, 78.88, cuts_ch5[3] - cut_15_mid, OVERLAYS_DIR / "wokwi_legend_15.png", c15b)

    c16 = WORK_DIR / "seg_16.mp4"
    render_webm_slice(app_04, 33.8, 42.16, cuts_ch5[4] - cuts_ch5[3], c16)

    ch5_out = WORK_DIR / "ch5.mp4"
    concat_clips([c13a, c13b, c14a, c14b, c15a, c15b, c16], ch5_out, ch5_n)
    ch_mp4s.append(ch5_out)

    # --- Chapter 6 ---
    ch6_out = WORK_DIR / "ch6.mp4"
    concat_clips([SCENES_CACHE / "demo_ch6_architecture.mp4"], ch6_out, ch_bounds[5][2])
    ch_mp4s.append(ch6_out)

    # --- Chapter 7: demo_20 + demo_21a + (demo_21b + demo_22) ---
    ch7_sf, ch7_ef, ch7_n = ch_bounds[6]
    cut_20_21 = snap_frames(seg_by_id["demo_20"]["end_s"] + 0.15)
    cut_21_mid = snap_frames(seg_by_id["demo_21"]["start_s"] + (8.45 / DEMO_SPEED))

    n20 = cut_20_21 - ch7_sf
    n20a = int(round(n20 * (6.7 / 10.64)))
    c20a = WORK_DIR / "seg_20a.mp4"
    c20b = WORK_DIR / "seg_20b.mp4"
    render_webm_slice(app_05, 14.8, 21.5, n20a, c20a)
    render_webm_slice(app_05, 27.5, 31.44, n20 - n20a, c20b)

    c21a = WORK_DIR / "seg_21a.mp4"
    render_webm_slice(app_05, 0.0, 14.0, cut_21_mid - cut_20_21, c21a)

    ch7_out = WORK_DIR / "ch7.mp4"
    concat_clips([c20a, c20b, c21a, SCENES_CACHE / "demo_ch7_metrics_and_limits.mp4"], ch7_out, ch7_n)
    ch_mp4s.append(ch7_out)

    # --- Chapter 8: demo_23 + demo_24 ---
    ch8_sf, ch8_ef, ch8_n = ch_bounds[7]
    cut_23_24 = snap_frames(seg_by_id["demo_23"]["end_s"] + 0.15)
    c23 = WORK_DIR / "seg_23.mp4"
    concat_clips([SCENES_CACHE / "demo_ch8_proposed_bench.mp4"], c23, cut_23_24 - ch8_sf)
    ch8_out = WORK_DIR / "ch8.mp4"
    concat_clips([c23, SCENES_CACHE / "demo_ch8_endcard.mp4"], ch8_out, ch8_n)
    ch_mp4s.append(ch8_out)

    # 4. Chain all 8 chapters with 0.30s cross-dissolves + master audio + soft SRT + chapter metadata
    xfade_parts = []
    prev = "[0:v]"
    for idx in range(1, len(ch_mp4s)):
        offset_s = ch_bounds[idx][0] / 30.0
        out_label = "[vout]" if idx == len(ch_mp4s) - 1 else f"[vx{idx}]"
        xfade_parts.append(f"{prev}[{idx}:v]xfade=transition=fade:duration=0.30:offset={offset_s:.6f}{out_label}")
        prev = out_label

    cmd = ["ffmpeg", "-y"]
    for chp in ch_mp4s:
        cmd += ["-i", str(chp)]
    audio_idx = len(ch_mp4s)
    srt_idx = audio_idx + 1
    meta_idx = audio_idx + 2
    cmd += [
        "-i", str(master_wav),
        "-i", str(OUT_SRT),
        "-i", str(ffmeta_path),
        "-filter_complex", ";".join(xfade_parts),
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-map", f"{srt_idx}:s",
        "-map_metadata", str(meta_idx),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-r", "30", "-aspect", "16:9",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-c:s", "mov_text",
        "-metadata:s:s:0", "language=eng",
        "-metadata:s:s:0", "title=English",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    run_cmd(cmd)
    print(f"BUILT_DEMO: {OUT_MP4}")


if __name__ == "__main__":
    main()
