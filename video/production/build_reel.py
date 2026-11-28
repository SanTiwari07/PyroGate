"""Build PyroGate 9:16 Vertical Reel MP4 (1080x1920, 30fps) + reel.srt + reel.ass (burned)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_captions import build_captions
from render_scenes_batch import snap_frames
from timeline_utils import (
    CACHE_DIR,
    ROOT,
    VIDEO_DIR,
    build_narration_wav,
    build_reel_timeline,
    master_audio,
    run_cmd,
)

REC_APP = VIDEO_DIR / "recordings" / "application"
REC_LAB = VIDEO_DIR / "recordings" / "virtual-lab"
REC_WOKWI = VIDEO_DIR / "recordings" / "wokwi"
SCENES_CACHE = CACHE_DIR / "scenes"
OVERLAYS_DIR = CACHE_DIR / "overlays"
WORK_DIR = CACHE_DIR / "reel_work"
OUT_MP4 = VIDEO_DIR / "exports" / "reel" / "pyrogate-reel.mp4"
OUT_SRT = VIDEO_DIR / "captions" / "reel.srt"
OUT_ASS = VIDEO_DIR / "captions" / "reel.ass"


def render_framed_for_reel(
    src_webm: Path,
    src_start: float,
    src_end: float,
    target_frames: int,
    crop_expr: str,
    scale_expr: str,
    bg_png: Path,
    overlay_x: int,
    overlay_y: int,
    out_mp4: Path,
) -> None:
    """Crop recording cleanly and place inside the 1080x1920 safe zone onto a branded backdrop PNG."""
    src_dur = src_end - src_start
    target_dur = target_frames / 30.0
    speed = target_dur / src_dur
    vf = (
        f"[0:v]fps=30,setpts=(PTS-STARTPTS)*{speed:.6f},"
        f"{crop_expr},{scale_expr},setsar=1,"
        f"tpad=stop_mode=clone:stop_duration=1.0[fg];"
        f"[1:v]scale=1080:1920[bg];"
        f"[bg][fg]overlay={overlay_x}:{overlay_y}:shortest=1[v]"
    )
    run_cmd([
        "ffmpeg", "-y",
        "-ss", f"{src_start:.3f}", "-t", f"{src_dur:.3f}", "-i", str(src_webm),
        "-loop", "1", "-t", f"{target_dur + 1.0:.3f}", "-i", str(bg_png),
        "-filter_complex", vf,
        "-map", "[v]",
        "-frames:v", str(target_frames),
        "-r", "30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
        "-an",
        str(out_mp4),
    ])


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    OUT_SRT.parent.mkdir(parents=True, exist_ok=True)

    timeline, total_dur = build_reel_timeline()
    total_frames = snap_frames(total_dur)

    bounds: list[tuple[int, int, int]] = []
    for i, s in enumerate(timeline):
        sf = 0 if i == 0 else snap_frames(s["vis_start"])
        ef = total_frames if i == len(timeline) - 1 else snap_frames(s["vis_end"])
        bounds.append((sf, ef, ef - sf))

    # 1. Captions (SRT + ASS)
    build_captions(timeline, OUT_SRT, OUT_ASS, is_reel=True)
    print(f"Wrote {OUT_SRT} and {OUT_ASS}")

    # 2. Audio mastering (-28 dB music under voice, -14 LUFS / -1.5 dBTP)
    narr_wav = WORK_DIR / "reel_narration.wav"
    master_wav = WORK_DIR / "reel_master.wav"
    build_narration_wav(timeline, total_dur, narr_wav)
    master_audio(
        narr_wav,
        master_wav,
        total_dur,
        music_db=-28.0,
        speech_end_s=timeline[-1]["end_s"],
        swell_end_music=False,
    )
    print(f"Mastered audio: {master_wav}")

    # 3. Visual beats
    reel_app = REC_APP / "reel_app_battery.webm"
    app_03 = REC_APP / "app_03_uncertain_and_blur.webm"
    app_04 = REC_LAB / "app_04_diagnostic_recycle_and_lab.webm"
    wokwi = REC_WOKWI / "wokwi_standalone.webm"

    # Beat 3 split: 2.70s intro card + remaining app vertical landing (framed cleanly inside safe zone)
    n3 = bounds[2][2]
    n3a = snap_frames(2.70)
    r03b = WORK_DIR / "r03b.mp4"
    render_framed_for_reel(
        reel_app, 0.0, 3.6, n3 - n3a,
        "crop=1020:1420:30:115", "scale=740:1030:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_landing.png", 100, 285, r03b,
    )

    # Beat 4 split: 5.79s 95.6% live detection + remaining blur fail safe 90°
    n4 = bounds[3][2]
    n4a = snap_frames(5.79)
    r04a = WORK_DIR / "r04a.mp4"
    r04b = WORK_DIR / "r04b.mp4"
    render_framed_for_reel(
        reel_app, 12.8, 19.2, n4a,
        "crop=1020:1440:30:95", "scale=730:1030:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_detect.png", 105, 285, r04a,
    )
    render_framed_for_reel(
        app_03, 23.0, 26.0, n4 - n4a,
        "crop=1080:760:420:160", "scale=864:608:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_blur.png", 60, 390, r04b,
    )

    # Beat 5 split: virtual lab active 0° Quarantine -> active E-stop 90°, active 180° fixture, Wokwi circuit
    n5 = bounds[4][2]
    n5a = snap_frames(5.40)
    n5a_q = snap_frames(2.80)
    n5a_e = n5a - n5a_q
    n5b = snap_frames(2.60)
    n5c = n5 - n5a - n5b
    r05a_q = WORK_DIR / "r05a_q.mp4"
    r05a_e = WORK_DIR / "r05a_e.mp4"
    r05b = WORK_DIR / "r05b.mp4"
    r05c = WORK_DIR / "r05c.mp4"
    render_framed_for_reel(
        reel_app, 23.7, 25.6, n5a_q,
        "crop=1020:1460:30:120", "scale=720:1030:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_vlab_estop.png", 110, 285, r05a_q,
    )
    render_framed_for_reel(
        reel_app, 27.2, 29.6, n5a_e,
        "crop=1020:1460:30:120", "scale=720:1030:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_vlab_estop.png", 110, 285, r05a_e,
    )
    render_framed_for_reel(
        app_04, 16.65, 17.55, n5b,
        "crop=1080:710:420:215", "scale=864:568:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_fixture.png", 60, 400, r05b,
    )
    render_framed_for_reel(
        wokwi, 70.5, 74.8, n5c,
        "crop=965:1080:955:0", "scale=864:968:flags=lanczos",
        OVERLAYS_DIR / "reel_bg_wokwi.png", 60, 295, r05c,
    )

    parts = [
        SCENES_CACHE / "reel_hook.mp4",
        SCENES_CACHE / "reel_problem.mp4",
        SCENES_CACHE / "reel_intro.mp4",
        r03b,
        r04a,
        r04b,
        r05a_q,
        r05a_e,
        r05b,
        r05c,
        SCENES_CACHE / "reel_diff.mp4",
        SCENES_CACHE / "reel_cta.mp4",
    ]

    concat_list = WORK_DIR / "reel_concat.txt"
    concat_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")

    raw_video = WORK_DIR / "reel_raw.mp4"
    run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-frames:v", str(total_frames),
        "-r", "30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", "-preset", "fast",
        "-an",
        str(raw_video),
    ])

    # 4. Burn ASS captions + mux mastered audio -> final 1080x1920 9:16 MP4
    ass_rel = "video/captions/reel.ass"
    fonts_rel = "video/assets/branding/fonts"
    run_cmd([
        "ffmpeg", "-y",
        "-i", str(raw_video),
        "-i", str(master_wav),
        "-vf", f"ass={ass_rel}:fontsdir={fonts_rel}",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-r", "30", "-aspect", "9:16",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ])
    print(f"BUILT_REEL: {OUT_MP4}")


if __name__ == "__main__":
    main()
