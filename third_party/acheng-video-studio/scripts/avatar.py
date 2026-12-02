"""Animate a licensed, steady, front-facing portrait or clip with MuseTalk 1.5 and a new WAV."""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="MuseTalk checkout with local models/")
    parser.add_argument("portrait", type=Path, help="image or steady reference video")
    parser.add_argument("audio", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--face", type=int, nargs=4, required=True, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()
    if args.output.exists() or not 8 <= args.fps <= 30:
        parser.error("Choose a new MP4 and a frame rate between 8 and 30")
    source = args.portrait.resolve(strict=True)
    audio = args.audio.resolve(strict=True)
    still = source.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,duration", "-of", "json", str(source)])
    stream = json.loads(probe)["streams"][0]
    w, h = stream["width"], stream["height"]
    x1, y1, x2, y2 = args.face
    if not (0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h and min(x2-x1,y2-y1) >= 32):
        parser.error("Face crop must cover the whole face in original pixel coordinates")
    if not still:
        audio_duration = float(subprocess.check_output(["ffprobe", "-v", "error",
            "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)]))
        source_duration = stream.get("duration")
        if source_duration and source_duration != "N/A" and float(source_duration) + 1 / args.fps < audio_duration:
            parser.error("The reference clip is shorter than this narration. Use a continuous take, split the shot, or generate a fresh performance from a still.")
    repo = args.repo.resolve(strict=True)
    sys.path.insert(0, str(repo))
    import cv2
    import numpy as np
    import torch
    from diffusers import UNet2DConditionModel
    from transformers import AutoFeatureExtractor, WhisperModel
    from musetalk.models.unet import PositionalEncoding
    from musetalk.models.vae import VAE
    wave = np.frombuffer(subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error",
        "-i", str(audio), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"]), dtype="<f4")
    if len(wave) < 3200 or len(wave) > 27 * 16000:
        parser.error("Use 0.2–27 seconds of audio per shot. Split longer narration at a sentence boundary.")
    gpu = torch.cuda.is_available()
    device = torch.device("cuda:0" if gpu else "cpu")
    dtype = torch.float16 if gpu else torch.float32
    torch.manual_seed(7)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    models = repo / "models"
    whisper = models / "whisper"
    extractor = AutoFeatureExtractor.from_pretrained(str(whisper), local_files_only=True)
    listener = WhisperModel.from_pretrained(str(whisper), local_files_only=True).eval()
    with torch.inference_mode():
        observed = listener.encoder(extractor(wave, sampling_rate=16000,
            return_tensors="pt").input_features, output_hidden_states=True).hidden_states
        features = torch.stack(observed, dim=2)[:, :max(1,len(wave)*50//16000)]
        features = torch.cat([features[:, :1].repeat(1, 4, 1, 1), features,
            features[:, -1:].repeat(1, 12, 1, 1)], dim=1).to(device, dtype=dtype)
    del listener, observed
    vae = VAE(model_path=str(models / "sd-vae"), use_float16=gpu)
    vae.vae.eval()
    folder = models / "musetalkV15"
    config = UNet2DConditionModel.load_config(str(folder / "musetalk.json"))
    with torch.device("meta"):
        unet = UNet2DConditionModel.from_config(config)
    weights = torch.load(folder / "unet.pth", map_location="cpu", weights_only=True, mmap=True)
    unet.load_state_dict(weights, strict=True, assign=True)
    del weights
    unet = unet.to(device, dtype=dtype).eval()
    position = PositionalEncoding(d_model=384).to(device, dtype=dtype).eval()
    step = torch.tensor([0], device=device)
    fps = args.fps
    frames = math.ceil(len(wave) * fps / 16000)
    rw, rh = x2-x1, y2-y1
    mask = np.zeros((rh, rw), dtype=np.float32)
    cv2.ellipse(mask, (rw//2, int(rh*0.64)), (max(1,int(rw*0.36)),max(1,int(rh*0.25))), 0, 0, 360, 1, -1)
    mask = cv2.GaussianBlur(mask, (0,0), max(1, rw*0.036))[..., None]
    loop_args = ["-loop","1","-framerate",str(fps)] if still else []
    read = ["ffmpeg","-nostdin","-v","error",*loop_args,"-i",str(source),"-an",
        "-vf",f"fps={fps},tpad=stop_mode=clone:stop_duration={1/fps}","-frames:v",str(frames),"-pix_fmt","bgr24","-f","rawvideo","-"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        movie = Path(tmp) / "portrait.mp4"
        write = ["ffmpeg","-nostdin","-v","error","-f","rawvideo","-pix_fmt","bgr24",
            "-video_size",f"{w}x{h}","-framerate",str(fps),"-i","-","-i",str(audio),"-map","0:v","-map","1:a",
            "-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-crf","17","-preset","veryfast",
            "-pix_fmt","yuv420p","-c:a","aac","-shortest","-movflags","+faststart",str(movie)]
        with subprocess.Popen(read, stdout=subprocess.PIPE) as reader, subprocess.Popen(write,stdin=subprocess.PIPE) as writer:
            try:
                batch_size = 4 if gpu else 2
                with torch.inference_mode():
                    for first in range(0,frames,batch_size):
                        batch = []
                        for _ in range(min(batch_size, frames-first)):
                            data = reader.stdout.read(w*h*3)
                            if len(data) != w*h*3:
                                raise ValueError("Reference video ended before requested frames")
                            batch.append(np.frombuffer(data,np.uint8).reshape(h,w,3).copy())
                        crops = [cv2.resize(v[y1:y2,x1:x2],(256,256),interpolation=cv2.INTER_LANCZOS4) for v in batch]
                        halves = [vae.preprocess_img(c,half_mask=True) for c in crops]
                        refs = [vae.preprocess_img(c) for c in crops]
                        a,b = vae.encode_latents(torch.cat(halves+refs)).chunk(2)
                        latent = torch.cat([a,b],dim=1)
                        indexes = [i*50//fps for i in range(first,first+len(batch))]
                        prompt = position(torch.cat([features[:,i:i+10] for i in indexes]).reshape(len(batch),-1,384))
                        predicted = unet(latent,step,encoder_hidden_states=prompt).sample
                        for frame,face in zip(batch,vae.decode_latents(predicted)):
                            patch = cv2.resize(face,(rw,rh),interpolation=cv2.INTER_CUBIC)
                            frame[y1:y2,x1:x2] = (patch*mask+frame[y1:y2,x1:x2]*(1-mask)).round().astype(np.uint8)
                            writer.stdin.write(frame.tobytes())
                        if first % 24 == 0:
                            print(first+len(batch),"/",frames,flush=True)
                writer.stdin.close()
                if writer.wait() or reader.wait():
                    raise RuntimeError("Media conversion failed")
            finally:
                if reader.poll() is None:
                    reader.kill()
                if writer.poll() is None:
                    writer.kill()
        movie.rename(args.output)


if __name__ == "__main__":
    main()
