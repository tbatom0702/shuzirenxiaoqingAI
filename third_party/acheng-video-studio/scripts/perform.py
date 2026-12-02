"""Generate a continuous, audio-driven studio performance with an existing WanGP / InfiniteTalk setup."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def duration(path, video=False):
    entries = ["-select_streams", "v:0", "-show_entries", "stream=duration"] if video else ["-show_entries", "format=duration"]
    value = subprocess.check_output(["ffprobe", "-v", "error", *entries, "-of", "csv=p=0", str(path)])
    return float(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Local Wan2GP directory and its installed models")
    parser.add_argument("portrait", type=Path, help="Authorised still of the presenter in the intended scene")
    parser.add_argument("audio", type=Path, help="Final, paced narration for this shot")
    parser.add_argument("output", type=Path, help="New MP4 file")
    parser.add_argument("--preset", type=Path, help="An existing InfiniteTalk task JSON object or single-item list")
    parser.add_argument("--resolution", default="832x480")
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    still = args.portrait.resolve(strict=True)
    audio = args.audio.resolve(strict=True)
    output = args.output.resolve()
    if output.exists() or output.suffix.lower() != ".mp4":
        parser.error("Choose a new .mp4 filename")
    settings = {}
    if args.preset:
        settings = json.loads(args.preset.read_text(encoding="utf-8-sig"))
        if isinstance(settings, list) and len(settings) == 1:
            settings = settings[0]
        if not isinstance(settings, dict):
            parser.error("Use one InfiniteTalk task object")
        settings.pop("name", None)
    else:
        accelerator = "Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors"
        if not (repo / "loras" / "wan_i2v" / accelerator).is_file():
            parser.error("Supply an existing InfiniteTalk --preset or prepare the lightx2v rank64 LoRA in WanGP")
        settings.update(activated_loras=[accelerator], loras_multipliers="1", num_inference_steps=4,
                        guidance_phases=1, guidance_scale=1, alt_guidance_scale=1, audio_guidance_scale=1, seed=2026)
    length = duration(audio)
    settings.setdefault("prompt", "The presenter speaks naturally to the viewer. Subtle head movements, relaxed shoulders, natural blinking, stable lighting and a locked camera.")
    settings.update(model_type="infinitetalk", image_start=str(still), image_refs=[str(still)],
                    image_prompt_type="S", video_prompt_type="KI", audio_guide=str(audio),
                    audio_prompt_type="A", resolution=args.resolution, video_length=f"{length + 0.16:.2f}s")
    settings.setdefault("sliding_window_size", 81)
    output.parent.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(repo))
    os.chdir(repo)
    from shared.api import init

    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        session = init(root=repo, output_dir=work, cli_args=["--attention", "sage2", "--profile", "5"],
                       console_output=True, console_isatty=False)
        result = session.submit_task(settings).result()
        if not result.success:
            raise RuntimeError(str(result.errors))
        videos = [Path(f) for f in result.generated_files if Path(f).suffix.lower() == ".mp4"]
        if not videos:
            raise RuntimeError("WanGP returned no video")
        take = max(videos, key=lambda f: duration(f, video=True))
        if duration(take, video=True) + 0.04 < length:
            raise RuntimeError("Only a partial performance was generated")
        movie = work / "performance.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(take), "-i", str(audio),
                        "-map", "0:v:0", "-map", "1:a:0", "-t", str(length), "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(movie)], check=True)
        movie.rename(output)
    print(output)


if __name__ == "__main__":
    main()
