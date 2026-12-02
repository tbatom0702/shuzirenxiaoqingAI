"""Render approved Chinese narration with a locally installed Qwen3 CustomVoice model."""
import argparse
import json
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="UTF-8 JSON array of {name, text} segments")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--model", required=True, type=Path, help="local CustomVoice model snapshot")
    parser.add_argument("--speaker", default="Dylan")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--instruct", default="像在朋友旁边教他做视频。轻快自然，有轻重，关键词说清，按语意换气。")
    parser.add_argument("--max-new-tokens", type=int, help="generation ceiling for a continuous long take")
    args = parser.parse_args()
    if args.max_new_tokens is not None and args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    generation = {"max_new_tokens": args.max_new_tokens} if args.max_new_tokens is not None else {}
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    segments = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    if not isinstance(segments, list) or not segments:
        parser.error("Provide at least one approved narration segment")
    names = []
    for item in segments:
        name = item["name"]
        if not name or name in (".", "..") or Path(name).name != name or not item["text"].strip():
            parser.error("Each segment needs a local name and nonempty text")
        names.append(name)
    if len(set(names)) != len(names):
        parser.error("Segment names must be unique")
    args.destination.mkdir(parents=True, exist_ok=True)
    for name in names:
        if (args.destination / (name + ".wav")).exists():
            parser.error("Use a new output directory for a new take")
    gpu = torch.cuda.is_available()
    model = Qwen3TTSModel.from_pretrained(str(args.model.resolve(strict=True)),
        device_map="cuda:0" if gpu else "cpu", torch_dtype=torch.bfloat16 if gpu else torch.float32,
        attn_implementation="sdpa")
    with tempfile.TemporaryDirectory(dir=args.destination) as work:
        for item in segments:
            torch.manual_seed(args.seed)
            waves, rate = model.generate_custom_voice(text=item["text"], language="Chinese",
                speaker=args.speaker, instruct=args.instruct, non_streaming_mode=True, **generation)
            path = Path(work) / (item["name"] + ".wav")
            sf.write(str(path), waves[0], rate, subtype="PCM_16")
            print(item["name"], round(len(waves[0]) / rate, 2), "seconds", flush=True)
        for name in names:
            path = Path(work) / (name + ".wav")
            path.rename(args.destination / path.name)


if __name__ == "__main__":
    main()
