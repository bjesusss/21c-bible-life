"""글 묶음을 정해진 목소리로 읽어 소리 파일과 문단 시작 시각을 만든다.
사용: voice.py 묶음.json 목소리.pt 결과폴더 [몇번째 전체]   (글: {id:[문단,...]})"""
import json,os,re,sys,time,subprocess,difflib,tempfile
import numpy as np,torch,soundfile as sf,librosa,onnxruntime as ort
from scipy.signal import butter,sosfiltfilt
HERE=os.path.dirname(os.path.abspath(__file__));M=os.environ.get('MODELS','/tmp/models')
LOW,HIGH=126.,141.;BATCH=int(os.environ.get('BATCH','8'));SR=24000
D='영일이삼사오육칠팔구'
def sino(n):
    n=int(n)
    if n==0:return '영'
    out=''
    for u,w in((10**8,'억'),(10**4,'만')):
        if n>=u:
            q,n=divmod(n,u);out+=('' if q==1 and w=='만' else sino(q))+w
    for u,w in((1000,'천'),(100,'백'),(10,'십')):
        if n>=u:
            q,n=divmod(n,u);out+=('' if q==1 else D[q])+w
    return out+(D[n] if n else '')
def native(n):
    n=int(n)
    if not 0<n<100:return sino(n)
    return ['','열','스물','서른','마흔','쉰','예순','일흔','여든','아흔'][n//10]+['','한','두','세','네','다섯','여섯','일곱','여덟','아홉'][n%10] if n!=20 else '스무'
NAT='가지|명|사람|살|시간|시(?![편편])|번(?!째 ?장)|개(?!월|국|혁)|마리|권(?!세)|달|곳|분(?=[이은을의께])|배(?!의)|쌍|그루|켤레|벌'
def words(t):
    t=re.sub(r'(?<=\d),(?=\d{3})','',t)
    t=re.sub(r'(\d+)\s?[:]\s?(\d+)(?:\s?[-–]\s?(\d+))?',lambda m:f'{m[1]}장 {m[2]}절'+(f'에서 {m[3]}절' if m[3] else ''),t)
    t=re.sub(r'(\d+)\s?[-–~]\s?(\d+)',r'\1에서 \2',t)
    t=re.sub(r'(\d+)\.(\d+)(?=\s?(%|퍼센트|배|점|k|c|m|$))',lambda m:sino(m[1])+' 점 '+''.join(D[int(c)] for c in m[2]),t)
    t=re.sub(r'\s?%',' 퍼센트',t)
    t=re.sub(r'(?<![제\d])(\d+)\s?('+NAT+')',lambda m:native(m[1])+' '+m[2],t)
    return re.sub(r'\d+',lambda m:sino(m[0]),t)
def clean(t):
    t=words(re.sub(r'[\[\]"“”‘’\'『』「」《》<>*#]',' ',t));t=re.sub(r'\s[/|]\s|[;·…]|\s[-–—]\s|:',', ',t)
    t=re.sub(r'\s+',' ',t);t=re.sub(r'\s+([,.!?])',r'\1',t);t=re.sub(r',(\s*[,.!?])+',lambda m:m[1].strip(),t);t=re.sub(r'([.!?])[,.]+',r'\1',t).strip(' ,')
    if t and t[-1] not in '.!?':t+='.'
    return t
def chunks(t,lim=170):
    S=[]
    for x in re.findall(r'[^.!?]+[.!?]*',t):
        x=x.strip()
        while len(x)>190:
            c=max(x.rfind(', ',60,170)+1,0) or x.rfind(' ',60,170)
            S.append(x[:c].strip());x=x[c:].strip()
        if re.search('[가-힣a-zA-Z]',x):S.append(x)
    out=[]
    for x in S:
        if out and len(out[-1])+len(x)<lim:out[-1]+=' '+x
        else:out.append(x)
    return out
key=lambda t:re.sub(r'[^가-힣a-z]','',words(t.lower()))
def like(a,b):return difflib.SequenceMatcher(None,key(a),key(b),autojunk=False).ratio()
class Ear:
    def __init__(s):
        import sherpa_onnx as so
        d=M+'/sherpa-onnx-whisper-turbo/turbo-'
        s.r=so.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',language='ko',task='transcribe',num_threads=4)
    def __call__(s,y):
        y=librosa.resample(y,orig_sr=SR,target_sr=16000);out=''
        for a in range(0,len(y),28*16000):
            z=y[a:a+28*16000]
            if len(z)<3200:continue
            st=s.r.create_stream();st.accept_waveform(16000,z);s.r.decode_stream(st);out+=' '+st.result.text
        return out
def rb(y,**k):
    with tempfile.TemporaryDirectory() as d:
        sf.write(d+'/a.wav',y,SR);subprocess.run(['ffmpeg','-y','-loglevel','error','-i',d+'/a.wav','-af','rubberband='+':'.join(f'{a}={b}' for a,b in k.items())+':formant=preserved:pitchq=quality',d+'/b.wav'],check=True)
        return sf.read(d+'/b.wav',dtype='float32')[0]
def tidy(y):
    y,_=librosa.effects.trim(y,top_db=42);f0,v,_=librosa.pyin(librosa.resample(y,orig_sr=SR,target_sr=8000),fmin=60,fmax=350,sr=8000,frame_length=1024)
    m=np.nanmedian(f0[v]) if v.any() else LOW;r=float(np.clip(np.clip(m,LOW,HIGH)/m,2**(-3/12),2**(3/12)))
    y=rb(y,pitch=round(r,4)) if abs(r-1)>.004 else y;e=np.sqrt((y[abs(y)>.01]**2).mean()) if (abs(y)>.01).any() else .1
    y=y*min(.11/e,4);n=int(.012*SR);y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n);return y,m
_up=None
def bright(y):
    global _up;S=48000
    _up=_up or ort.InferenceSession(M+'/flashsr.onnx',providers=['CPUExecutionProvider'])
    a=librosa.resample(y,orig_sr=SR,target_sr=S);x=librosa.resample(y,orig_sr=SR,target_sr=16000).astype('f');h=[]
    for i in range(0,len(x),16000*20):h.append(np.squeeze(_up.run(None,{'audio_values':x[None,i:i+16000*20]})[0])[:3*len(x[i:i+16000*20])])
    h=np.concatenate(h);n=min(len(a),len(h));f=lambda t:butter(6,10500,t,fs=S,output='sos')
    return sosfiltfilt(f('low'),a[:n])+.8*sosfiltfilt(f('high'),h[:n])
def main():
    docs=json.load(open(sys.argv[1]));out=sys.argv[3];os.makedirs(out,exist_ok=True)
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    torch.set_num_threads(4);kind=torch.bfloat16 if os.environ.get('KIND')=='bf' else torch.float32
    v=torch.load(sys.argv[2],weights_only=True);v['ref_spk_embedding']=v['ref_spk_embedding'].to(kind);P=VoiceClonePromptItem(**v)
    m=Qwen3TTSModel.from_pretrained(M+'/qwen',device_map='cpu',dtype=kind);ear=Ear()
    end=time.time()+float(os.environ.get('LIMIT','1e9'));names=list(docs)
    for name in names:
        if os.path.exists(f'{out}/{name}.json'):continue
        if time.time()+sum(map(len,docs[name]))*float(os.environ.get('PACE','.65'))>end:continue
        T0=time.time();J=[(i,c) for i,t in enumerate(docs[name]) for c in chunks(clean(t))];done={};heard={};tries=0;todo=list(range(len(J)));seed=5
        for go in range(3):
            todo.sort(key=lambda j:len(J[j][1]));bad=[]
            for a in range(0,len(todo),BATCH):
                q=todo[a:a+BATCH];torch.manual_seed(seed+a);n=len(q);tp=(.7,.6,.5,.8)[go]
                with torch.inference_mode():
                    w,_=m.generate_voice_clone(text=[J[j][1] for j in q],language=['Korean']*n,voice_clone_prompt=[P]*n,max_new_tokens=int(max(len(J[j][1]) for j in q)*3.2+30),temperature=tp,subtalker_temperature=tp)
                for j,y in zip(q,w):
                    y=np.asarray(y,dtype='float32');t=J[j][1];sec=len(y)/SR;h=ear(y) if sec>.4 else '';s=like(t,h);tries+=1
                    if not len(t)*.075<sec+.6<len(t)*.26+2.2:s*=.8
                    if j not in done or s>done[j][0]:done[j]=(s,y)
                    # 두 번 똑같이 들리면 받아쓰기 쪽 차이로 보고 더 만들지 않는다
                    same=j in heard and like(heard[j],h)>.97 and s>.8;heard[j]=h
                    if done[j][0]<(.92 if len(t)>25 else .75) and not same:bad.append(j)
            seed+=1000;todo=bad
            if not todo:break
        parts=[];pos=0;start=[];last=-1;pitch=[]
        for j,(i,t) in enumerate(J):
            if i!=last:
                gap=0 if last<0 else .85
                parts.append(np.zeros(int(gap*SR),'f'));pos+=len(parts[-1])
                while len(start)<=i:start.append(round(pos/SR,2))
                last=i
            elif j:parts.append(np.zeros(int(.45*SR),'f'));pos+=len(parts[-1])
            y,p=tidy(done[j][1]);pitch.append(p);parts.append(y.astype('f'));pos+=len(y)
        while len(start)<len(docs[name]):start.append(round(pos/SR,2))
        y=bright(np.concatenate(parts));wav=f'/tmp/{name}.wav';sf.write(wav,y,48000)
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wav,'-af','highpass=f=65,equalizer=f=280:t=q:w=1:g=-1.5,equalizer=f=4000:t=q:w=1:g=1.5,loudnorm=I=-17:TP=-1.5,aresample=48000','-sample_fmt','s16','-c:a','flac','-compression_level','8',f'{out}/{name}.flac'],check=True);os.remove(wav)
        weak=[[J[j][0],round(done[j][0],2),J[j][1],heard[j]] for j in range(len(J)) if done[j][0]<.92]
        json.dump({'s':start,'d':round(pos/SR,2),'weak':weak,'chunks':len(J)},open(f'{out}/{name}.json','w'))
        print(f'{name[:2]}* 소리 {pos/SR:.0f}초, 작업 {time.time()-T0:.0f}초, 확인할 곳 {len(weak)}/{len(J)}, 만든 횟수 {tries}',flush=True)
if __name__=='__main__':main()
