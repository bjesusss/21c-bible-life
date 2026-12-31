"""전수조사: 녹음마다 짧은 구절로 나누어 글, 목소리, 높이, 크기, 빠르기, 잡음, 침묵을 잰다. 소리는 고치지 않는다.
audit/<글>.json 에 구절마다 잰 값을 남긴다"""
import os,sys,json
if os.path.exists('/tmp/chk.json') and os.path.isdir('/kaggle/working') and 'en' in json.load(open('/tmp/chk.json')):   # 캐글 둘째는 영어 녹음을 한다
    sys.path.insert(0,'/tmp/w/tts/en');import kg2;kg2.go();sys.exit()
import os,sys,json,re,time,difflib,unicodedata;os.environ['MODELS']='/tmp/k/models';sys.path.insert(0,'/tmp/k/job')
import numpy as np,librosa,torch,sherpa_onnx as so,voice as V
D=os.environ.get('SRC','/tmp/k/got');O=os.environ.get('DST','/tmp/k/audit');os.makedirs(O,exist_ok=True);docs=json.load(open('/tmp/k/docs2.json'));T=int(os.environ.get('THR','2'))
Z='/tmp/k/models/sherpa-onnx-zipformer-korean-2024-06-24/';r=so.OfflineRecognizer.from_transducer(encoder=Z+'encoder-epoch-99-avg-1.int8.onnx',decoder=Z+'decoder-epoch-99-avg-1.onnx',joiner=Z+'joiner-epoch-99-avg-1.int8.onnx',tokens=Z+'tokens.txt',num_threads=T)
TEXT=os.environ.get('TEXT')
C=None if TEXT else V.Voice(torch.load('/tmp/k/prompt.pt',weights_only=True)['check'])
def cut(y,sr):
    """0.18초 넘는 쉼에서 나눈 구절(1.2초보다 짧으면 이웃과, 12초까지)"""
    P=[]
    for a,b in librosa.effects.split(y,top_db=36,frame_length=512,hop_length=128):
        if P and (a-P[-1][1]<.18*sr or P[-1][1]-P[-1][0]<1.2*sr or b-a<.5*sr and a-P[-1][1]<.5*sr) and b-P[-1][0]<12*sr:P[-1][1]=int(b)
        else:P.append([int(a),int(b)])
    return P
def f0(x):
    f=librosa.yin(x,fmin=65,fmax=400,sr=16000,frame_length=1024,hop_length=256);e=librosa.feature.rms(y=x,frame_length=1024,hop_length=256)[0][:len(f)];f=f[:len(e)];f=f[(e>np.percentile(e,40))&(f>70)&(f<380)]
    return (float(np.median(f)),float(np.percentile(f,90)),float(np.percentile(f,10))) if len(f)>5 else (0,0,0)
from scipy.signal import butter,sosfilt
HB=butter(6,[9000,20000],'band',fs=48000,output='sos')
def fine(x,w,st):
    """구절 안을 잘게: 1초 창 크기의 최저와 최고, 0.2초 창 고음역 최고, 여덟 글자 빠르기의 최고와 최저"""
    fr=lambda z,n:z[:len(z)//n*n].reshape(-1,n);e=np.sqrt((fr(x,1600)**2).mean(1))+1e-6;db=20*np.log10(e);L=[np.percentile(db[i:i+10],75) for i in range(0,max(1,len(db)-9),3)] if len(db)>4 else [-99]
    h=sosfilt(HB,w);h=20*np.log10(np.sqrt((fr(h,9600)**2).mean(1))+1e-6) if len(h)>9600 else np.array([-99.]);t=list(st.result.timestamps);n=[len(z.strip('▁ ')) for z in st.result.tokens]
    s=[];
    for i in range(len(t)):
        c=0
        for j in range(i,len(t)-1):
            c+=n[j]
            if c>=8:s.append(c/max(.08,t[j+1]-t[i]));break
    return [round(float(min(L)),1),round(float(max(L)),1),round(float(h.max()),1),round(max(s),1) if s else 0,round(min(s),1) if s else 0]
def run(k):
    t0=time.time();y48,sr=librosa.load(f'{D}/{k}.flac',sr=None);y=librosa.resample(y48,orig_sr=sr,target_sr=16000,res_type='soxr_hq');P=cut(y,16000);S=[];Q=[]
    for i in range(0,len(P),16):
        q=[]
        for a,b in P[i:i+16]:
            st=r.create_stream();st.accept_waveform(16000,np.pad(y[max(0,a-1600):b+1600],3200));q.append(st)
        r.decode_streams(q);S+=q
    for (a,b),st in zip(P,S):
        if TEXT:Q.append([round(a/16000,2),round(b/16000,2),st.result.text.strip(),0,0,0,0,0,0,0,0,0,0,0,0]);continue
        x=y[a:b];n=x[abs(x)>.003];m=f0(x);v=x if len(x)>=16000 else np.pad(x,8000);w=y48[a*3:b*3];U=[v[max(0,len(v)-48000)//2:][:48000]] if len(v)<96000 else [v[4000:52000],v[-52000:-4000]];d=np.abs(np.diff(w,2)) if len(w)>9 else np.zeros(3)
        Q.append([round(a/16000,2),round(b/16000,2),st.result.text.strip(),round(min(float(C.r@C.v(u.astype('f'))) for u in U),3),*[round(z,1) for z in m],round(float(20*np.log10(np.sqrt((n**2).mean())+1e-9)),1) if len(n) else -99,round(float(20*np.log10(abs(x).max()+1e-9)),1),round(float(d.max()/(np.sqrt((d**2).mean())+1e-9)),1),*fine(x,w,st)])
    g=[(P[i][1],P[i+1][0]) for i in range(len(P)-1)];gap=[[round(a/16000,2),round((b-a)/16000,2),round(float(20*np.log10(np.sqrt((y[a+800:b-800]**2).mean())+1e-9)),1) if b-a>2400 else None,round(float(20*np.log10(abs(y[a+800:b-800]).max()+1e-9)),1) if b-a>2400 else None] for a,b in g]
    json.dump({'q':Q,'gap':gap,'rms':round(float(20*np.log10(np.sqrt((y48**2).mean())+1e-9)),1),'peak':round(float(20*np.log10(abs(y48).max()+1e-9)),1),'d':len(y)/16000},open(f'{O}/{k}.json','w'),ensure_ascii=False);print(k,round(len(y)/16000),'초 소리',round(time.time()-t0),'초',flush=True)
if __name__=='__main__':
    p,n=map(int,os.environ.get('PART','0/1').split('/'))
    K=sys.argv[1:] or sorted(k for k in docs if '_' not in k and os.path.exists(f'{D}/{k}.json') and not(os.path.exists(f'{O}/{k}.json') and os.path.getmtime(f'{O}/{k}.json')>os.path.getmtime(f'{D}/{k}.json')))[p::n]
    for k in K:
        try:run(k)
        except Exception as e:print(k,type(e).__name__,str(e)[:200],flush=True)
