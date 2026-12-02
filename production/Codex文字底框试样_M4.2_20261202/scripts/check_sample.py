"""检查导出时长、所有帧、人物保留及原声截取。"""
import json,subprocess,hashlib
from pathlib import Path
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pcm(path,start=None,seconds=None):
    args=['ffmpeg','-nostdin','-v','error']
    if start is not None:args+=['-ss',str(start)]
    args+=['-i',str(path)]
    if seconds is not None:args+=['-t',str(seconds)]
    return np.frombuffer(subprocess.check_output(args+['-vn','-ac','1','-ar','24000','-f','f32le','pipe:1']),dtype='<f4')
def main():
    rec=read(ROOT/'制作记录.json');video=Path(rec['output']);meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(video)]));v=next(s for s in meta['streams'] if s['codec_type']=='video');a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'25/1',415)
    assert abs(float(v['duration'])-16.6)<.04 and abs(float(a['duration'])-16.6)<.05
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(video),'-f','null','-'],check=True)
    cap=cv2.VideoCapture(str(video));black=[]
    for i in range(415):
        ok,im=cap.read();assert ok,i
        if im.mean()<3:black.append(i)
    cap.release();assert not black
    old=pcm(Path(rec['source_video']),5.92,16.6);new=pcm(video,seconds=16.6);length=min(len(old),len(new));old=old[:length].astype('float64');new=new[:length].astype('float64')
    correlation=float(np.dot(old,new)/np.sqrt(np.dot(old,old)*np.dot(new,new)));gain=float(20*np.log10(np.sqrt(np.dot(new,new)/np.dot(old,old))))
    assert correlation>.995 and abs(gain)<.1,'原声截取有偏移或响度变化，需要复查'
    avatar=read(ROOT/'qa/avatar-preservation.json');assert avatar['max_channel_difference']==0
    sourcehash=hashlib.sha256(Path(rec['source_video']).read_bytes()).hexdigest();assert sourcehash=='fda3178208c64bcefae3955738c7a6fe7d6eacbbdc668ab4efecf97c455acafa'
    report={'status':'PASSED','duration':16.6,'frames':415,'size':[1920,1080],'fps':25,'black_frames':black,'source_M4_unchanged':True,'audio_correlation_to_M4_cut':correlation,'audio_gain_difference_dB':gain,'audio_note':'从原M4配音截取并重编码AAC；不是逐包相同，未重配音或变速。','face_pixels_unchanged_before_encoding':True,'face_frames_compared':avatar['frames_compared'],'sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'limits':'没有重新执行身份或逐音素同步认证；人物保留检查证明文字图层未改变非转场脸部像素。'}
    (ROOT/'qa/technical-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
