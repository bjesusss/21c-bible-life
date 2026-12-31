"""끝난 영어 녹음을 다른 받아쓰기(parakeet)로 다시 듣고 글과 견준다. check_en.py 녹음폴더 결과폴더 [k n]   고치지 않고 적기만 한다."""
import sys,os,json,glob,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import re
import numpy as np,soundfile as sf,librosa,sherpa_onnx as so
from voice_en import diff,W
A,O=sys.argv[1:3];k,n=map(int,sys.argv[3:5]) if len(sys.argv)>4 else (0,1);os.makedirs(O,exist_ok=True);M=os.environ['MODELS']+'/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/'
R=so.OfflineRecognizer.from_transducer(encoder=M+'encoder.int8.onnx',decoder=M+'decoder.int8.onnx',joiner=M+'joiner.int8.onnx',tokens=M+'tokens.txt',model_type='nemo_transducer',num_threads=int(os.environ.get('THREADS','4')))
def hear(y):
    s=R.create_stream();s.accept_waveform(16000,y.astype('f'));R.decode_stream(s);return s.result.text.strip()
def norm(t):   # 읽는 말은 같고 적는 법만 다른 것
    t=re.sub(r'(\d) point (\d)',r'\1.\2',t)
    for a,b in(('km','kilometers'),('cm','centimeters'),('kg','kilograms'),('m','meters')):t=re.sub(rf'(?<=\d )\b{a}\b',b,t)
    return t
def load(f):
    x,r=librosa.load(f,sr=16000);return x
F=sorted(f for f in glob.glob(A+'/**/*.json',recursive=True) if os.path.basename(f)[:2] in('o-','f-'))[k::n]
for f in F:
    b=os.path.basename(f)[:-5];o=f'{O}/{b}.json';snd=[f[:-4]+e for e in('flac','m4a','ogg') if os.path.exists(f[:-4]+e)]
    if os.path.exists(o) or not snd:continue
    j=json.load(open(f));y=load(snd[0]);t0=time.time();bad=[];C=j['c']
    for i,c in enumerate(C):
        a=int(c['s']*16000);z=y[a:a+int((c['d']+.15)*16000)] if i+1==len(C) else y[a:int((C[i+1]['s']-.05)*16000)]
        if len(z)<1600:bad.append([i,c['s'],'소리 없음','','']);continue
        h=hear(z);D,r,g=diff(norm(c['t']),h);w={str(x) for x in c.get('D',[])}
        if D:
            q=np.abs(z)>.01;e=next((m for m in(int(np.argmax(q)),) ),0);bad.append([i,c['s'],round(r,3),g,[list(d) for d in D],[list(d) for d in D if any(set(d[0].split())&set(p[0].split()) or (not d[0] and d[1]==p[1]) for p in c.get('D',[]))],h])
        s=np.flatnonzero(np.abs(z)>.01);gap=np.diff(s).max()/16000 if len(s)>1 else 0
        if gap>1.6:bad.append([i,c['s'],'긴 쉼',round(float(gap),1),''])
    json.dump({'d':j['d'],'n':len(C),'bad':bad},open(o,'w'),ensure_ascii=False);print(b,round(j['d']),'초 걸림',round(time.time()-t0),'다른 덩이',len(bad),'/',len(C),flush=True)
