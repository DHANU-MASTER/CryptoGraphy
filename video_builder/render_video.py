"""
Render 60s, 1920x1080, 60fps lossless UI frames from scene_app.html via Playwright + Edge
and encode directly with master_audio.wav using FFmpeg into CryptoGraphy_Launch_1080p60.mp4.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
HTML_FILE = (ROOT / "scene_app.html").resolve()
AUDIO_FILE = (ROOT / "master_audio.wav").resolve()
OUT_MP4 = (ROOT.parent / "CryptoGraphy_Launch_1080p60.mp4").resolve()

EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

FPS = 60
TOTAL_SECONDS = 120
TOTAL_FRAMES = FPS * TOTAL_SECONDS  # 7200


def main() -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = EDGE_EXE if Path(EDGE_EXE).exists() else CHROME_EXE
    print(f"Using browser: {browser_exe}", flush=True)
    print(f"Using ffmpeg: {ffmpeg_exe}", flush=True)
    print(f"Rendering {TOTAL_FRAMES} frames at 1920x1080 @ {FPS}fps...", flush=True)

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(AUDIO_FILE),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        str(TOTAL_SECONDS),
        "-movflags",
        "+faststart",
        str(OUT_MP4),
    ]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=browser_exe,
            headless=True,
            args=["--disable-gpu-vsync", "--force-device-scale-factor=1"],
        )
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto(HTML_FILE.as_uri(), wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")

        for frame in range(TOTAL_FRAMES):
            t = frame / float(FPS)
            page.evaluate(f"window.setTimelineTime({t:.6f})")
            img_bytes = page.screenshot(type="jpeg", quality=98)
            proc.stdin.write(img_bytes)
            if frame % 300 == 0 or frame == TOTAL_FRAMES - 1:
                elapsed = time.perf_counter() - t0
                pct = ((frame + 1) / TOTAL_FRAMES) * 100.0
                print(
                    f"Frame {frame + 1}/{TOTAL_FRAMES} ({pct:.1f}%) elapsed={elapsed:.1f}s",
                    flush=True,
                )

        browser.close()

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}")
    print(f"DONE -> {OUT_MP4} in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
