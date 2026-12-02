"""Assemble approved shots, a narration mix and optional SRT into a new MP4."""
import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def probe(path, stream):
    info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", stream,
                           "-show_entries", "stream=duration:format=duration",
                           "-of", "json", path], capture_output=True).stdout)
    if not info.get("streams"):
        raise ValueError(f"Missing {stream} stream in {path}")
    duration = info["streams"][0].get("duration")
    if duration in (None, "N/A"):
        duration = info.get("format", {}).get("duration")
    return float(duration) if duration not in (None, "N/A") else None


def assemble(manifest, destination):
    plan = json.loads(manifest.read_text(encoding="utf-8-sig"))
    base = manifest.parent
    width, height = plan.get("size", [1920, 1080])
    fps = plan.get("fps", 30)
    if any(type(n) is not int or n <= 0 for n in (width, height, fps)) or width % 2 or height % 2:
        raise ValueError("Use positive integer dimensions (even) and a positive integer fps.")
    if destination.exists() or destination.suffix.lower() != ".mp4":
        raise ValueError("Choose an unused .mp4 output filename.")
    voice = (base / plan["voice"]).resolve(strict=True)
    audio_seconds = probe(voice, "a:0")
    shots = plan["shots"]
    if not shots or not audio_seconds or not math.isfinite(audio_seconds):
        raise ValueError("A measurable narration and at least one approved shot are required.")
    durations = [float(s["seconds"]) for s in shots]
    if any(not math.isfinite(v) or v <= 0 for v in durations):
        raise ValueError("Shot durations must be finite and positive.")
    if abs(sum(durations) - audio_seconds) > max(2 / fps, 0.10):
        raise ValueError(f"Shots total {sum(durations):.3f}s; narration lasts {audio_seconds:.3f}s.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n"]
    total = 0.0
    frames = 0
    with tempfile.TemporaryDirectory(dir=destination.parent) as td:
        work = Path(td).resolve()
        entries = []
        for i, (shot, secs) in enumerate(zip(shots, durations)):
            path = (base / shot["file"]).resolve(strict=True)
            start = float(shot.get("start", 0))
            if not math.isfinite(start) or start < 0:
                raise ValueError(f"Invalid source offset for {path.name}")
            total += secs
            end = round(total * fps)
            count = end - frames
            frames = end
            if count <= 0:
                raise ValueError(f"Shot {i + 1} is shorter than one output frame.")
            still = path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp"}
            inputs = ["-loop", "1", "-framerate", str(fps)] if still else ["-ss", str(start)]
            if still and start:
                raise ValueError(f"A still image cannot have a source offset: {path.name}")
            if not still:
                length = probe(path, "v:0")
                if length is None or start + secs > length + 1 / fps:
                    raise ValueError(f"Shot {i + 1} exceeds available video in {path.name}")
            name = f"clip-{i:04d}.mp4"
            filters = (f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease:"
                       f"force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
                       "setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.15")
            run(ffmpeg + inputs + ["-i", path, "-map", "0:v:0", "-an", "-vf", filters,
                "-frames:v", count, "-c:v", "libx264", "-crf", "18", "-preset", "fast", work / name])
            entries.append(f"file '{name}'")
        (work / "list.txt").write_text("\n".join(entries) + "\n", encoding="ascii")
        video = ["-c:v", "copy"]
        if plan.get("subtitles"):
            srt = (base / plan["subtitles"]).read_text(encoding="utf-8-sig")
            (work / "captions.srt").write_text(srt, encoding="utf-8")
            video = ["-vf", "subtitles=captions.srt:force_style='FontName=Microsoft YaHei,MarginV=22'",
                     "-c:v", "libx264", "-crf", "18", "-preset", "fast"]
        temp_output = work / "assembled.mp4"
        run(ffmpeg + ["-f", "concat", "-safe", "1", "-i", "list.txt", "-i", voice,
            "-map", "0:v:0", "-map", "1:a:0"] + video + ["-af", "apad", "-t", str(frames / fps),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", temp_output], cwd=work)
        for stream in ("v:0", "a:0"):
            length = probe(temp_output, stream)
            if length is None or abs(length - frames / fps) > max(2 / fps, 0.10):
                raise ValueError(f"Export verification failed for stream {stream}")
        # Both paths share a volume. Publish the completed file without overwriting another run.
        os.link(temp_output, destination)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("timeline", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            ap.error(f"{binary} must be available on PATH.")
    try:
        assemble(args.timeline.resolve(strict=True), args.output.resolve())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        ap.exit(1, f"Assembly failed: {err}\n")
    print(args.output.resolve())
