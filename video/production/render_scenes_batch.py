"""Render all Demo and Reel animated HTML scenes in parallel via render_frames.mjs."""

from __future__ import annotations

import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline_utils import CACHE_DIR, DEMO_SPEED, ROOT, build_demo_timeline, build_reel_timeline

SCENES_SRC = ROOT / "video" / "production" / "scenes"
SCENES_CACHE = CACHE_DIR / "scenes"
RENDER_MJS = ROOT / "video" / "production" / "render_frames.mjs"


def snap_frames(sec: float, fps: int = 30) -> int:
    return int(round(sec * fps))


def probe_frames(mp4_path: Path) -> int:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-count_packets", "-show_entries", "stream=nb_read_packets",
            "-of", "json", str(mp4_path),
        ],
        cwd=str(ROOT),
        text=True,
    )
    data = json.loads(out)
    return int(data["streams"][0]["nb_read_packets"])


def get_scene_specs() -> list[dict]:
    dt, chapters, total_dur = build_demo_timeline()
    total_frames = snap_frames(total_dur)

    ch_frames = []
    for i, ch in enumerate(chapters):
        sf = 0 if i == 0 else snap_frames(ch["vis_start"])
        ef = total_frames if i == len(chapters) - 1 else snap_frames(ch["vis_end"])
        ch_frames.append((sf, ef, ef - sf))

    # Demo segment internal boundaries
    demo_by_id = {s["id"]: s for s in dt}

    # Ch3: demo_05 + demo_06
    ch3_sf, ch3_ef, _ = ch_frames[2]
    cut_05_06 = snap_frames(demo_by_id["demo_05"]["end_s"] + 0.15)
    ch3_scene_frames = ch3_ef - cut_05_06

    # Ch7: demo_20 + demo_21a + (demo_21b + demo_22)
    ch7_sf, ch7_ef, _ = ch_frames[6]
    # demo_21 sentence 1 ends at 8.19s, sentence 2 starts at 8.70s -> split at +8.45s / DEMO_SPEED
    cut_21_mid = snap_frames(demo_by_id["demo_21"]["start_s"] + (8.45 / DEMO_SPEED))
    ch7_scene_frames = ch7_ef - cut_21_mid

    # Ch8: demo_23 + demo_24
    ch8_sf, ch8_ef, _ = ch_frames[7]
    cut_23_24 = snap_frames(demo_by_id["demo_23"]["end_s"] + 0.15)
    bench_render_frames = cut_23_24 - ch8_sf
    endcard_frames = ch8_ef - cut_23_24

    rt, reel_total = build_reel_timeline()
    reel_total_frames = snap_frames(reel_total)
    reel_frames = []
    for i, s in enumerate(rt):
        sf = 0 if i == 0 else snap_frames(s["vis_start"])
        ef = reel_total_frames if i == len(rt) - 1 else snap_frames(s["vis_end"])
        reel_frames.append(ef - sf)

    # reel_03 splits 2.70s intro HTML + 2.76s app recording
    reel_intro_frames = snap_frames(2.70)

    return [
        # Demo 1920x1080
        {"name": "demo_ch1_problem.mp4", "html": "demo_ch1_problem.html", "w": 1920, "h": 1080, "frames": ch_frames[0][2]},
        {"name": "demo_ch2_safety_gap.mp4", "html": "demo_ch2_safety_gap.html", "w": 1920, "h": 1080, "frames": ch_frames[1][2]},
        {"name": "demo_ch3_three_stages.mp4", "html": "demo_ch3_three_stages.html", "w": 1920, "h": 1080, "frames": ch3_scene_frames},
        {"name": "demo_ch6_architecture.mp4", "html": "demo_ch6_architecture.html", "w": 1920, "h": 1080, "frames": ch_frames[5][2]},
        {"name": "demo_ch7_metrics_and_limits.mp4", "html": "demo_ch7_metrics_and_limits.html", "w": 1920, "h": 1080, "frames": ch7_scene_frames},
        {"name": "demo_ch8_proposed_bench.mp4", "html": "demo_ch8_proposed_bench.html", "w": 1920, "h": 1080, "frames": bench_render_frames},
        {"name": "demo_ch8_endcard.mp4", "html": "demo_ch8_endcard.html", "w": 1920, "h": 1080, "frames": endcard_frames},
        # Reel 1080x1920
        {"name": "reel_hook.mp4", "html": "reel_hook.html", "w": 1080, "h": 1920, "frames": reel_frames[0]},
        {"name": "reel_problem.mp4", "html": "reel_motion_cards.html?beat=problem", "w": 1080, "h": 1920, "frames": reel_frames[1]},
        {"name": "reel_intro.mp4", "html": "reel_motion_cards.html?beat=intro", "w": 1080, "h": 1920, "frames": reel_intro_frames},
        {"name": "reel_diff.mp4", "html": "reel_motion_cards.html?beat=diff", "w": 1080, "h": 1920, "frames": reel_frames[5]},
        {"name": "reel_cta.mp4", "html": "reel_motion_cards.html?beat=cta", "w": 1080, "h": 1920, "frames": reel_frames[6]},
    ]


def render_one(spec: dict) -> str:
    SCENES_CACHE.mkdir(parents=True, exist_ok=True)
    out_mp4 = SCENES_CACHE / spec["name"]
    target_frames = spec["frames"]
    duration = target_frames / 30.0

    if out_mp4.exists() and out_mp4.stat().st_size > 10_000:
        try:
            existing = probe_frames(out_mp4)
            if existing == target_frames:
                return f"CACHED {spec['name']} ({target_frames} frames)"
        except Exception:
            pass

    html_arg = str(SCENES_SRC / spec["html"].split("?")[0])
    if "?" in spec["html"]:
        html_arg += "?" + spec["html"].split("?", 1)[1]

    cmd = [
        "node", str(RENDER_MJS),
        "--html", html_arg,
        "--out", str(out_mp4),
        "--duration", f"{duration:.6f}",
        "--width", str(spec["w"]),
        "--height", str(spec["h"]),
        "--fps", "30",
    ]
    subprocess.run(cmd, cwd=str(ROOT), check=True)
    return f"RENDERED {spec['name']} ({target_frames} frames, {duration:.2f}s)"


def main() -> None:
    specs = get_scene_specs()
    print(f"Rendering {len(specs)} HTML scenes with 5 parallel workers...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(render_one, s) for s in specs]
        for fut in concurrent.futures.as_completed(futures):
            print(fut.result(), flush=True)
    print("ALL_HTML_SCENES_READY")


if __name__ == "__main__":
    main()
