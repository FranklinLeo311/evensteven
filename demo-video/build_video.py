"""Merge the recorded screen video (raw/*.webm) with the narration clips at the scene times in timeline.json."""
import glob
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
timeline = json.load(open(HERE / "timeline.json"))
raw = glob.glob(str(HERE / "raw" / "*.webm"))[0]
inputs, filters, labels = ["-i", raw], [], []
for index, scene in enumerate(timeline["scenes"], start=1):
    inputs += ["-i", str(HERE / "audio" / f"{scene['id']}.wav")]
    delay = int(scene["at"] * 1000) + 300
    filters.append(f"[{index}:a]aresample=48000,adelay={delay}|{delay}[a{index}]")
    labels.append(f"[a{index}]")
filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,volume=1.6[aout]")
subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k",
                "-shortest", "-movflags", "+faststart", str(HERE / "EvenSteven_demo.mp4")], check=True)
print("written", HERE / "EvenSteven_demo.mp4")
