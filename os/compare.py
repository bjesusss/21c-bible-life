"""새로 만든 소리, 21세기 말씀의 삶 앱의 소리, 옛 원스토리 저자 음성을 같은 잣대로 잰다. compare.py tts폴더 목소리.pt 결과폴더"""
import glob,json,os,subprocess,sys
sys.path.insert(0,sys.argv[1])
import numpy as np,torch,librosa,voice as V
out=sys.argv[3];check=V.Voice(torch.load(sys.argv[2],weights_only=True)['check']);R={}
def grab(src,name):
    f=f'/tmp/cmp_{name}.wav'
    r=subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-t','240','-ac','1','-ar','48000',f],capture_output=True,text=True)
    return f if not r.returncode and os.path.getsize(f)>200000 else print(name,'못 받음',r.stderr[-160:])
def measure(f,name):
    y,_=librosa.load(f,sr=V.SR,duration=240);w,_=librosa.load(f,sr=48000,duration=240)
    S=np.abs(librosa.stft(w,n_fft=4096))**2;fr=librosa.fft_frequencies(sr=48000,n_fft=4096);T=S.sum()
    band=lambda a,b:round(float(10*np.log10(S[(fr>=a)&(fr<b)].sum()/T+1e-12)),1)
    fl=librosa.feature.rms(y=w,frame_length=2400,hop_length=1200)[0];lv=lambda p:round(float(20*np.log10(np.percentile(fl,p)+1e-7)),1)
    sim=[check(y[a:a+12*V.SR])[0] for a in range(0,len(y)-6*V.SR,12*V.SR)]
    L=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr[-700:]
    R[name]={'목소리 일치 평균':round(float(np.mean(sim)),3),'가장 낮은 12초':round(float(min(sim)),3),'높이Hz':round(V.tone(y[:60*V.SR]),1),'8-12k dB':band(8000,12000),'12-20k dB':band(12000,20000),'조용한 곳 dBFS':lv(5),'말소리 dBFS':lv(80),'LUFS':(L.split('I:')[-1].split('LUFS')[0].strip() if 'I:' in L else '')}
    print(name,json.dumps(R[name],ensure_ascii=False),flush=True)
for f in sorted(glob.glob(out+'/*.flac')):measure(f,'새 음성 '+os.path.basename(f)[:-5])
B='https://21c-bible-life.pages.dev/voice/'
for i in ('in001-s','os003-s','os006-s'):
    f=grab(f'{B}{i}.m4a',i) or grab(f'{B}{i}/i.m3u8',i)
    if f:measure(f,'앱 '+i);subprocess.run(['cp',f,f'{out}/app_{i}.wav'])
f=grab('https://raw.githubusercontent.com/bjesusss/jesus/main/audio/os1_01.mp3','old')
if f:measure(f,'옛 저자 음성 os1_01')
json.dump(R,open(out+'/compare.json','w'),ensure_ascii=False,indent=1)
