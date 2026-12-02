import json,subprocess
from pathlib import Path
import numpy as np,soundfile as sf
ROOT=Path(__file__).resolve().parent
report=json.loads((ROOT/'sync-evaluation.json').read_text(encoding='utf-8'))
offset=float(report['mean_offset_frames']);assert offset==-2,'仅处理本次确认的两帧估计偏移，不自动做任意时间修正'
plan=json.loads((ROOT/'run-plan.json').read_text(encoding='utf-8'))
audio,rate=sf.read(plan['audio'],dtype='int16');assert audio.ndim==1
pad=round(rate*2/25);padded=np.concatenate([audio,np.zeros(pad,np.int16)])
assert np.array_equal(padded[:len(audio)],audio)
wav=ROOT/'audio/serena-demo-padded.wav';assert not wav.exists();sf.write(wav,padded,rate,subtype='PCM_16')
target=ROOT/'xiaoqing-four-reference-demo-synced.mp4';assert not target.exists()
duration=len(padded)/rate
# 视频开头保持原首帧80ms，原生242帧全部保留；音频结尾仅补等长静音，不剪字、不变速。
cmd=['ffmpeg','-nostdin','-v','error','-n','-i',plan['output'],'-i',str(wav),'-filter_complex','[0:v]tpad=start=2:start_mode=clone,setpts=PTS-STARTPTS[v]',
     '-map','[v]','-map','1:a:0','-t',str(duration),'-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(target)]
subprocess.run(cmd,check=True)
(ROOT/'sync-calibration.json').write_text(json.dumps({'source':plan['output'],'output':str(target),'source_offset_estimate_frames':-2,'video_start_hold_frames':2,'video_delay_seconds':.08,'original_generated_frames_preserved':True,'audio_source_samples_preserved':True,'audio_end_silence_samples':pad,'audio_rate':rate,'duration':duration,'note':'只根据同步评估作时间校准，尚待复测；未改变人物几何、动作速度、配音文字或音高。'},ensure_ascii=False,indent=2),encoding='utf-8')
print(str(target),flush=True)
