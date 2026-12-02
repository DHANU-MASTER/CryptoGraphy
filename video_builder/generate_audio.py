"""
Generate voiceover narration (Edge TTS), tense electronic ambient pulse music,
crisp UI click SFX, and mix into a 60.000s 48kHz stereo master_audio.wav.
"""

from __future__ import annotations

import asyncio
import math
import os
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

OUT_DIR = Path(__file__).parent / "audio_parts"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MASTER_WAV = Path(__file__).parent / "master_audio.wav"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SAMPLE_RATE = 48000
TOTAL_SECONDS = 60.0
TOTAL_SAMPLES = int(SAMPLE_RATE * TOTAL_SECONDS)

# Voiceover segments pinned to exact scene windows (start_sec, max_end_sec, rate, text)
VOICE_SEGMENTS = [
    (
        "scene1",
        0.25,
        7.75,
        "+5%",
        "Classical RSA protects the internet, until a quantum computer finds its period. Welcome to CryptoGraphy, built for Unisys PS-06.",
    ),
    (
        "scene2",
        8.15,
        17.75,
        "+16%",
        "Signing in as Standard User grants Role User and 500 rupees, while Admin Transfer returns 403 Forbidden. The wiretap captures public key e, N equals 55, and the JWT: Harvest Now, Forge Later.",
    ),
    (
        "scene3",
        18.15,
        31.75,
        "+14%",
        "Running Shor's Quantum Attack lights up Hadamard, controlled modular exponentiation, and Inverse QFT gates. The QFT histogram locks onto period r equals 20, while continued fractions and GCD recover factors p equals 5, q equals 11, and private key d.",
    ),
    (
        "scene4",
        32.15,
        43.75,
        "+12%",
        "With recovered key d, the attacker signs a forged Role Admin payload and injects the token. The Victim Portal verifies the signature mathematically, flips to Role Admin Hijacked, and authorizes ten lakh rupees with 200 OK, Signature Valid.",
    ),
    (
        "scene5",
        44.15,
        53.75,
        "+22%",
        "In Scalability Lab, sweeping 6-bit to RSA-2048 shows the GNFS versus Quantum gap and laptop RAM limits. Flipping to Patched PQC Lattice, FIPS 204, locks the emerald shield and flatlines Shor: No Period Found, Attack Blocked.",
    ),
    (
        "scene6",
        54.15,
        59.60,
        "+8%",
        "CryptoGraphy: Live Shor's Algorithm, dynamic Qiskit Aer, and Post-Quantum defense.",
    ),
]

# Exact UI click timestamps (in seconds) matching cursor clicks in scene_app.html
CLICK_TIMES = [
    6.65,   # Scene 1: Launch Workbench ->
    10.10,  # Scene 2: Sign In as Standard User
    12.35,  # Scene 2: Admin Transfer (403 Forbidden)
    18.85,  # Scene 3: Run Shor's Quantum Attack
    35.30,  # Scene 4: Inject Forged Admin JWT into Victim
    49.55,  # Scene 5: Toggle PQC Lattice Patch
    51.50,  # Scene 5: Re-run Shor's Attack (Blocked)
]


async def synth_tts_mp3(text: str, rate: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, voice="en-US-AndrewNeural", rate=rate)
    await communicate.save(str(out_mp3))


def convert_to_48k_mono(src: Path, dst: Path) -> np.ndarray:
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-i",
            str(src),
            "-af",
            "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "1",
            "-f",
            "wav",
            str(dst),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sr, data = wavfile.read(str(dst))
    assert sr == SAMPLE_RATE
    if data.dtype == np.int16:
        return data.astype(np.float32) / 32768.0
    return data.astype(np.float32)


def time_stretch_if_needed(wav_path: Path, max_dur: float) -> np.ndarray:
    sr, data = wavfile.read(str(wav_path))
    arr = data.astype(np.float32) / 32768.0
    dur = len(arr) / SAMPLE_RATE
    if dur <= max_dur:
        return arr
    ratio = min(1.38, (dur / max_dur) * 1.02)
    stretched_path = wav_path.with_suffix(".stretch.wav")
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-i",
            str(wav_path),
            "-filter:a",
            f"atempo={ratio:.4f}",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "1",
            str(stretched_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    _, data2 = wavfile.read(str(stretched_path))
    return data2.astype(np.float32) / 32768.0


def build_ambient_pulse() -> np.ndarray:
    """Synthesize a tense, subtle dark electronic ambient pulse track (stereo, 60s)."""
    t = np.linspace(0.0, TOTAL_SECONDS, TOTAL_SAMPLES, endpoint=False, dtype=np.float64)

    # 112 BPM -> beat every 0.535714s, 16th note every 0.133928s
    bpm = 112.0
    beat_period = 60.0 / bpm
    step_16 = beat_period / 4.0

    # Deep sub-bass pulse (A1 = 55 Hz, shifting to F1 = 43.65 Hz during hijack, E2/A1 at PQC patch)
    bass_freq = np.full_like(t, 55.0)
    bass_freq[(t >= 18.0) & (t < 32.0)] = 48.999  # G1 tension
    bass_freq[(t >= 32.0) & (t < 44.0)] = 43.654  # F1 climax
    bass_freq[(t >= 48.0)] = 55.0                 # A1 resolution

    phase_bass = 2.0 * np.pi * np.cumsum(bass_freq) / SAMPLE_RATE
    # 8th-note pulsing envelope
    pulse_phase = (t % (beat_period / 2.0)) / (beat_period / 2.0)
    bass_env = np.exp(-4.5 * pulse_phase) * 0.65 + 0.35
    sub_bass = (np.sin(phase_bass) * 0.75 + np.sin(2.0 * phase_bass) * 0.25) * bass_env

    # Subtle dark atmospheric pad (A2 + E3 + C3/B2 tension)
    pad = (
        0.35 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.25 * np.sin(2.0 * np.pi * 164.81 * t + 0.4)
        + 0.20 * np.sin(2.0 * np.pi * 220.0 * t + 0.8)
    )
    # Slow LFO filter-like swell
    lfo = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.12 * t - np.pi / 2)
    pad *= 0.25 + 0.25 * lfo

    # Crisp subtle 16th-note clock/pulse tick during active attack (t=18..48)
    rng = np.random.default_rng(42)
    step_phase = (t % step_16) / step_16
    tick_env = np.exp(-45.0 * step_phase)
    tick_gate = np.where((t >= 8.0) & (t < 54.0), 1.0, 0.25)
    # Accent every 4th 16th (quarter note)
    step_idx = np.floor(t / step_16).astype(np.int64)
    accent = np.where(step_idx % 4 == 0, 1.0, 0.35)
    tick_tone = np.sin(2.0 * np.pi * 880.0 * t) * 0.4 + rng.normal(0, 0.15, size=len(t))
    ticks = tick_tone * tick_env * accent * tick_gate * 0.12

    # Subtle stereo width via gentle phase/delay difference
    left = sub_bass * 0.22 + pad * 0.16 + ticks * 0.85
    right = sub_bass * 0.22 + np.roll(pad, 320) * 0.16 + np.roll(ticks, 120) * 0.85

    # Low-pass filter music gently at 2400 Hz so it never competes with speech formants
    b, a = butter(3, 2400.0 / (SAMPLE_RATE / 2.0), btype="low")
    left = lfilter(b, a, left)
    right = lfilter(b, a, right)

    # Fade in first 1.0s, fade out last 1.5s
    fade_in = np.clip(t / 1.0, 0.0, 1.0)
    fade_out = np.clip((TOTAL_SECONDS - t) / 1.5, 0.0, 1.0)
    env = fade_in * fade_out
    stereo = np.stack([left * env, right * env], axis=1)
    return stereo.astype(np.float32)


def build_ui_click() -> np.ndarray:
    """Synthesize a crisp 22ms UI micro-click transient."""
    n = int(SAMPLE_RATE * 0.022)
    t = np.linspace(0.0, 0.022, n, endpoint=False)
    click = (
        0.65 * np.sin(2.0 * np.pi * 1650.0 * t) * np.exp(-260.0 * t)
        + 0.35 * np.sin(2.0 * np.pi * 3100.0 * t) * np.exp(-380.0 * t)
    )
    return (click * 0.45).astype(np.float32)


async def main() -> None:
    voice_track = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    duck_mask = np.zeros(TOTAL_SAMPLES, dtype=np.float32)

    for seg_id, start_s, max_end_s, rate, text in VOICE_SEGMENTS:
        mp3_path = OUT_DIR / f"{seg_id}.mp3"
        wav_path = OUT_DIR / f"{seg_id}.wav"
        await synth_tts_mp3(text, rate, mp3_path)
        arr = convert_to_48k_mono(mp3_path, wav_path)
        max_dur = max_end_s - start_s
        if len(arr) / SAMPLE_RATE > max_dur:
            arr = time_stretch_if_needed(wav_path, max_dur)
        dur = len(arr) / SAMPLE_RATE
        print(f"[{seg_id}] start={start_s:.2f}s dur={dur:.2f}s max={max_dur:.2f}s end={start_s+dur:.2f}s")

        idx0 = int(start_s * SAMPLE_RATE)
        idx1 = min(TOTAL_SAMPLES, idx0 + len(arr))
        voice_track[idx0:idx1] += arr[: idx1 - idx0]
        # Smooth duck envelope around voice
        d0 = max(0, idx0 - int(0.15 * SAMPLE_RATE))
        d1 = min(TOTAL_SAMPLES, idx1 + int(0.20 * SAMPLE_RATE))
        duck_mask[d0:d1] = 1.0

    # Smooth ducking mask
    b_d, a_d = butter(2, 8.0 / (SAMPLE_RATE / 2.0), btype="low")
    smooth_duck = np.clip(lfilter(b_d, a_d, duck_mask), 0.0, 1.0)
    music_gain = 1.0 - 0.55 * smooth_duck  # Duck music by ~7dB while narrator speaks

    music = build_ambient_pulse()
    music[:, 0] *= music_gain
    music[:, 1] *= music_gain

    # Add UI clicks
    click_sfx = build_ui_click()
    sfx_track = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    for ct in CLICK_TIMES:
        c0 = int(ct * SAMPLE_RATE)
        c1 = min(TOTAL_SAMPLES, c0 + len(click_sfx))
        sfx_track[c0:c1, 0] += click_sfx[: c1 - c0]
        sfx_track[c0:c1, 1] += click_sfx[: c1 - c0]

    # Normalize voice nicely to -3dB peak and mix
    v_peak = np.max(np.abs(voice_track)) or 1.0
    voice_norm = voice_track * (0.78 / v_peak)

    mix = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    mix[:, 0] = voice_norm + music[:, 0] * 0.75 + sfx_track[:, 0]
    mix[:, 1] = voice_norm + music[:, 1] * 0.75 + sfx_track[:, 1]

    # Soft limiter to prevent any clipping
    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix * (0.96 / peak)

    pcm16 = (mix * 32767.0).astype(np.int16)
    wavfile.write(str(MASTER_WAV), SAMPLE_RATE, pcm16)
    print(f"Wrote {MASTER_WAV} ({len(pcm16) / SAMPLE_RATE:.3f}s)")


if __name__ == "__main__":
    asyncio.run(main())
