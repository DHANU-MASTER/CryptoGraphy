"""
Generate 2-minute (120.000s) studio voiceover narration (Edge TTS, natural pace),
tense electronic ambient pulse music, crisp UI click SFX, and mix into master_audio.wav.
"""

from __future__ import annotations

import asyncio
import subprocess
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
TOTAL_SECONDS = 120.0
TOTAL_SAMPLES = int(SAMPLE_RATE * TOTAL_SECONDS)

# Voiceover segments pinned to 120-second timeline with generous breathing room
VOICE_SEGMENTS = [
    (
        "scene1",
        0.50,
        14.40,
        "+0%",
        "Classical RSA protects the internet, until a quantum computer finds its period. Welcome to CryptoGraphy, built for Unisys PS-06. Let's launch the live three-pane quantum cryptanalysis workbench.",
    ),
    (
        "scene2",
        15.50,
        35.40,
        "+4%",
        "First, in Pane 1, the Victim Bank Portal, a user signs in as Standard User. The session badge turns blue with Role User and a 500 rupee balance, while the Vault PIN is encrypted with Toy-RSA. Attempting an Admin Transfer flashes 403 Forbidden. Panning right to Pane 2, the attacker wiretap intercepts only public key e equals 7, N equals 55, and the signed JWT: Harvest Now, Forge Later.",
    ),
    (
        "scene3",
        36.40,
        65.40,
        "+4%",
        "Now we click Run Shor's Quantum Attack. On Qiskit AerSimulator with 14 qubits, Hadamard gates create uniform superposition, eight controlled modular exponentiation unitaries compute 2 to the x mod 55, and Inverse QFT gates interfere phases onto harmonic peaks. The Recharts QFT histogram rises dynamically and locks onto period r equals 20. In the terminal, continued fractions and GCD factor 55 into p equals 5 and q equals 11, recovering private key d equals 23 and decrypting Vault PIN 8426.",
    ),
    (
        "scene4",
        66.40,
        87.40,
        "+4%",
        "Using recovered private key d equals 23, the attacker signs a forged payload with Role Admin and Clearance Root across all eight 5-bit SHA-256 signature blocks, then injects the forged Admin JWT into the Victim Portal. The server verifies every block mathematically, flips from Role User to crimson Role Admin Hijacked, and executes the ten lakh rupee transfer with 200 OK, Signature Valid.",
    ),
    (
        "scene5",
        88.20,
        109.70,
        "+14%",
        "In Circuit Inspector, comparing 0% against 2% noise shows decoherence flattening QFT peaks. In Scalability Lab, sweeping 6-bit to RSA-2048 reveals the GNFS versus Quantum gap and 16 gigabyte RAM limits. Flipping to Patched PQC Lattice, FIPS 204, locks the emerald shield and blocks Shor: No Period Found.",
    ),
    (
        "scene6",
        110.40,
        118.60,
        "+0%",
        "CryptoGraphy: Live Shor's Algorithm, dynamic Qiskit Aer simulation, and Post-Quantum lattice defense for Unisys PS-06.",
    ),
]

# Exact UI click timestamps across the 120s timeline
CLICK_TIMES = [
    13.50,  # Scene 1: Launch Workbench ->
    18.00,  # Scene 2: Sign In as Standard User
    22.50,  # Scene 2: Admin Transfer (403 Forbidden)
    37.50,  # Scene 3: Run Shor's Quantum Attack
    74.50,  # Scene 4: Inject Forged Admin JWT into Victim
    81.80,  # Scene 4: Execute Admin Transfer (200 OK)
    103.00, # Scene 5: Toggle PQC Lattice Patch
    105.60, # Scene 5: Re-run Shor's Attack (Blocked)
]


async def synth_tts_mp3(text: str, rate: str, out_mp3: Path) -> Path:
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice="en-US-AndrewNeural", rate=rate)
            await communicate.save(str(out_mp3))
            return out_mp3
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.5 * (attempt + 1))

    # Offline fallback via built-in Windows SAPI SpeechSynthesizer
    print(f"Edge TTS unreachable ({last_err}); falling back to Windows SpeechSynthesizer.", flush=True)
    fallback_wav = out_mp3.with_suffix(".sapi.wav")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.SelectVoice('Microsoft David Desktop'); "
        "$s.Rate = 1; "
        f"$s.SetOutputToWaveFile('{str(fallback_wav)}'); "
        f"$s.Speak('{text.replace(chr(39), chr(39)+chr(39))}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    return fallback_wav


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
    ratio = min(1.45, (dur / max_dur) * 1.02)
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
    """Synthesize a tense, subtle dark electronic ambient pulse track (stereo, 120s)."""
    t = np.linspace(0.0, TOTAL_SECONDS, TOTAL_SAMPLES, endpoint=False, dtype=np.float64)

    bpm = 104.0  # Slightly calmer, steady clinical pulse
    beat_period = 60.0 / bpm
    step_16 = beat_period / 4.0

    bass_freq = np.full_like(t, 55.0)
    bass_freq[(t >= 36.0) & (t < 66.0)] = 48.999  # G1 tension during Shor
    bass_freq[(t >= 66.0) & (t < 88.0)] = 43.654  # F1 climax during hijack
    bass_freq[(t >= 103.0)] = 55.0                # A1 resolution on PQC patch

    phase_bass = 2.0 * np.pi * np.cumsum(bass_freq) / SAMPLE_RATE
    pulse_phase = (t % (beat_period / 2.0)) / (beat_period / 2.0)
    bass_env = np.exp(-4.2 * pulse_phase) * 0.65 + 0.35
    sub_bass = (np.sin(phase_bass) * 0.75 + np.sin(2.0 * phase_bass) * 0.25) * bass_env

    pad = (
        0.35 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.25 * np.sin(2.0 * np.pi * 164.81 * t + 0.4)
        + 0.20 * np.sin(2.0 * np.pi * 220.0 * t + 0.8)
    )
    lfo = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.08 * t - np.pi / 2)
    pad *= 0.25 + 0.25 * lfo

    rng = np.random.default_rng(42)
    step_phase = (t % step_16) / step_16
    tick_env = np.exp(-45.0 * step_phase)
    tick_gate = np.where((t >= 15.0) & (t < 110.0), 1.0, 0.20)
    step_idx = np.floor(t / step_16).astype(np.int64)
    accent = np.where(step_idx % 4 == 0, 1.0, 0.35)
    tick_tone = np.sin(2.0 * np.pi * 880.0 * t) * 0.4 + rng.normal(0, 0.14, size=len(t))
    ticks = tick_tone * tick_env * accent * tick_gate * 0.11

    left = sub_bass * 0.22 + pad * 0.16 + ticks * 0.85
    right = sub_bass * 0.22 + np.roll(pad, 320) * 0.16 + np.roll(ticks, 120) * 0.85

    b, a = butter(3, 2200.0 / (SAMPLE_RATE / 2.0), btype="low")
    left = lfilter(b, a, left)
    right = lfilter(b, a, right)

    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((TOTAL_SECONDS - t) / 2.0, 0.0, 1.0)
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
        mp3_path = OUT_DIR / f"{seg_id}_2m.mp3"
        wav_path = OUT_DIR / f"{seg_id}_2m.wav"
        src_audio = await synth_tts_mp3(text, rate, mp3_path)
        arr = convert_to_48k_mono(src_audio, wav_path)
        max_dur = max_end_s - start_s
        if len(arr) / SAMPLE_RATE > max_dur:
            arr = time_stretch_if_needed(wav_path, max_dur)
        dur = len(arr) / SAMPLE_RATE
        print(f"[{seg_id}] start={start_s:.2f}s dur={dur:.2f}s max={max_dur:.2f}s end={start_s+dur:.2f}s", flush=True)

        idx0 = int(start_s * SAMPLE_RATE)
        idx1 = min(TOTAL_SAMPLES, idx0 + len(arr))
        voice_track[idx0:idx1] += arr[: idx1 - idx0]
        d0 = max(0, idx0 - int(0.18 * SAMPLE_RATE))
        d1 = min(TOTAL_SAMPLES, idx1 + int(0.22 * SAMPLE_RATE))
        duck_mask[d0:d1] = 1.0

    b_d, a_d = butter(2, 8.0 / (SAMPLE_RATE / 2.0), btype="low")
    smooth_duck = np.clip(lfilter(b_d, a_d, duck_mask), 0.0, 1.0)
    music_gain = 1.0 - 0.58 * smooth_duck

    music = build_ambient_pulse()
    music[:, 0] *= music_gain
    music[:, 1] *= music_gain

    click_sfx = build_ui_click()
    sfx_track = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    for ct in CLICK_TIMES:
        c0 = int(ct * SAMPLE_RATE)
        c1 = min(TOTAL_SAMPLES, c0 + len(click_sfx))
        sfx_track[c0:c1, 0] += click_sfx[: c1 - c0]
        sfx_track[c0:c1, 1] += click_sfx[: c1 - c0]

    v_peak = np.max(np.abs(voice_track)) or 1.0
    voice_norm = voice_track * (0.80 / v_peak)

    mix = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    mix[:, 0] = voice_norm + music[:, 0] * 0.72 + sfx_track[:, 0]
    mix[:, 1] = voice_norm + music[:, 1] * 0.72 + sfx_track[:, 1]

    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix * (0.96 / peak)

    pcm16 = (mix * 32767.0).astype(np.int16)
    wavfile.write(str(MASTER_WAV), SAMPLE_RATE, pcm16)
    print(f"Wrote {MASTER_WAV} ({len(pcm16) / SAMPLE_RATE:.3f}s)", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
