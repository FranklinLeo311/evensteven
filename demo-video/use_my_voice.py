"""Replace the system-voice narration with the user's own recording, then rebuild the video.
The recording reads the 8 paragraphs of narration_script.txt in order with ~2 s pauses; it is split on the pauses.
Usage: python use_my_voice.py <recording (m4a/mp3/wav)> [--split-only]"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
scenes = json.load(open(HERE / "scenes.json", encoding="utf-8"))
source = Path(sys.argv[1])
clean = HERE / "audio_mine" / "full.wav"
clean.parent.mkdir(exist_ok=True)
# mono 48 kHz, low rumble removed, loudness evened out
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(source), "-ac", "1", "-ar", "48000",
                "-af", "highpass=f=80,loudnorm=I=-16:TP=-1.5", str(clean)], check=True)
duration = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clean)],
                                capture_output=True, text=True).stdout)


def speech_segments(noise_db: int, min_pause: float) -> list[tuple[float, float]]:
    """Spoken stretches between pauses longer than min_pause."""
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", str(clean), "-af", f"silencedetect=noise={noise_db}dB:d={min_pause}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    segments, cursor = [], 0.0
    for silence_start, silence_end in zip(starts, ends + [duration]):
        if silence_start - cursor > 0.8:
            segments.append((cursor, silence_start))
        cursor = silence_end
    if duration - cursor > 0.8:
        segments.append((cursor, duration))
    return segments


segments = []
for noise_db in (-35, -30, -40, -28, -45):
    for min_pause in (1.2, 1.0, 1.5, 0.8, 1.8):
        segments = speech_segments(noise_db, min_pause)
        if len(segments) == len(scenes):
            break
    if len(segments) == len(scenes):
        break
if len(segments) != len(scenes):
    sys.exit(f"Found {len(segments)} spoken parts, expected {len(scenes)}: {[(round(a, 1), round(b, 1)) for a, b in segments]}")

backup = HERE / "audio_system"
if not backup.exists():
    shutil.copytree(HERE / "audio", backup)
for scene, (start, end) in zip(scenes, segments):
    start, end = max(0.0, start - 0.15), min(duration, end + 0.25)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clean), "-ss", f"{start:.2f}", "-to", f"{end:.2f}",
                    "-af", "afade=t=in:d=0.05", str(HERE / "audio" / f"{scene['id']}.wav")], check=True)
    print(f"{scene['id']:7} {end - start:5.1f}s")
