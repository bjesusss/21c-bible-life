"""글 묶음을 정해진 목소리로 읽어 소리 파일과 문단 시작 시각을 만든다.
사용: voice.py 묶음.json 목소리.pt 결과폴더 [몇번째 전체]   (글: {id:[문단,...]})"""
import hashlib,json,os,re,sys,time,subprocess,difflib,tempfile
import numpy as np,torch,soundfile as sf,librosa,onnxruntime as ort
from scipy.signal import butter,sosfiltfilt
HERE=os.path.dirname(os.path.abspath(__file__));M=os.environ.get('MODELS','/tmp/models')
LOW,HIGH=126.,141.;SR=24000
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
def tone(y):
    y=y[:int(float(os.environ.get('TONE','1e6'))*SR)]
    f0,v,_=librosa.pyin(librosa.resample(y,orig_sr=SR,target_sr=16000),fmin=60,fmax=350,sr=16000,frame_length=1024);f=f0[v]
    return float(np.median(f)) if len(f)>10 else 0.
STORY=set()   # 이야기 글의 토막. 대사를 아이 목소리로 흉내 내다 음이 튀는 것을 거른다
def high(y):
    """말소리가 한동안(1초 안팎) 평소보다 얼마나 높게 머무는지. 0보다 크면 흉내 낸 목소리로 본다. 견준 값은 앱의 완성본(위쪽 5% 자리)"""
    f0,v,_=librosa.pyin(librosa.resample(np.asarray(y,'float32'),orig_sr=SR,target_sr=16000),fmin=60,fmax=350,sr=16000,frame_length=1024);f=f0[v]
    if len(f)<15:return 0.
    w=lambda n:12*np.log2(max(np.median(f[i:i+n]) for i in range(0,max(1,len(f)-n+1),3))/127)
    return float(max(w(60)-8.8,w(90)-7.9))
def tidy(y):
    """앞뒤 침묵과 소리 크기만 고른다. 음높이는 손대지 않는다(바꾸면 다른 사람 목소리가 된다)"""
    y,_=librosa.effects.trim(y,top_db=42);e=np.sqrt((y[abs(y)>.01]**2).mean()) if (abs(y)>.01).any() else .1
    y=y*min(.11/e,4);n=int(.012*SR);y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n);return y
def dry(y):
    """울림이 적을수록 크다. 말소리 크기가 천천히 오르내리는 몫과 빠르게 떨리는 몫의 비(dB). 짧은 소리는 재지 않는다"""
    from scipy.signal import hilbert,resample_poly
    y=librosa.resample(np.asarray(y,'f'),orig_sr=SR,target_sr=16000)
    if len(y)<4*16000:return 99.
    R=[]
    for fc in (400,700,1100,1700):
        e=resample_poly(abs(hilbert(sosfiltfilt(butter(2,[fc*.85,fc*1.18],'band',fs=16000,output='sos'),y))),1,20);sp=0
        for i in range(0,len(e)-800,400):
            z=e[i:i+800]
            if z.mean()>e.mean()*.5:sp=sp+abs(np.fft.rfft(z*np.hanning(800)))**2
        h=np.fft.rfftfreq(800,1/800);R.append(10*np.log10(sp[(h>=3)&(h<20)].sum()/sp[(h>=20)&(h<60)].sum()))
    return float(np.mean(R))
_up=None
def bright(y):
    global _up;S=48000
    _up=_up or ort.InferenceSession(M+'/flashsr.onnx',providers=[x for x in ('CUDAExecutionProvider','CPUExecutionProvider') if x in ort.get_available_providers()])
    run=getattr(sys.modules[__name__],'UP',None) or (lambda z:_up.run(None,{'audio_values':z})[0])
    a=librosa.resample(y,orig_sr=SR,target_sr=S);x=librosa.resample(y,orig_sr=SR,target_sr=16000).astype('f');h=[]
    for i in range(0,len(x),16000*20):h.append(np.squeeze(run(x[None,i:i+16000*20]))[:3*len(x[i:i+16000*20])])
    h=np.concatenate(h);n=min(len(a),len(h));f=lambda t:butter(6,10500,t,fs=S,output='sos')
    return sosfiltfilt(f('low'),a[:n])+.8*sosfiltfilt(f('high'),h[:n])
class Voice:
    """정해진 목소리와 얼마나 같은지 잰다(전체, 가장 다른 4초)"""
    def __init__(s,ref):
        import sherpa_onnx as so
        s.e=so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=M+'/spk.onnx',num_threads=4));s.r=np.asarray(ref)
    def v(s,x):
        st=s.e.create_stream();st.accept_waveform(16000,x);st.input_finished();z=np.array(s.e.compute(st));return z/np.linalg.norm(z)
    def __call__(s,y):
        x=librosa.resample(librosa.effects.trim(y,top_db=42)[0],orig_sr=SR,target_sr=16000).astype('f')
        if len(x)<8000:return 0.,0.
        return float(s.r@s.v(x)),min(float(s.r@s.v(x[a:a+64000])) for a in range(0,max(1,len(x)-40000),40000))
def verses(t):
    """성경 구절만 늘어놓은 문단은 한 번에 많이 읽히면 몇 구절을 건너뛰므로, 둘씩 끊어 짧은 덩어리로 만든다"""
    n=[0]
    def f(m):n[0]+=1;return '절. ' if n[0]%2==0 else m[0]
    return (re.sub('절, ',f,t),75) if len(re.findall('절, ',t))>=3 and len(re.findall('절',t))*28>len(t) else (t,0)
def pieces(elems,low=55,lim=170):
    """짧은 제목은 혼자 만들면 목소리가 일그러지므로 이웃 문장과 한 덩어리로 묶는다. 덩어리: [(문단 번호, 글),...]"""
    out=[];n=lambda g:sum(len(t)+1 for _,t in g)
    for i,t in enumerate(elems):
        v,k=verses(clean(t));top=k+30 if k else lim+60
        for c in chunks(v,k or lim):
            if out and (n(out[-1])<low or (len(c)<low and i==out[-1][-1][0])) and n(out[-1])+len(c)<top:out[-1].append((i,c))
            else:out.append([(i,c)])
    if len(out)>1 and n(out[-1])<low:x=out.pop();out[-1]+=x
    return out
def split(y,g):
    """한 덩어리를 문단이 바뀌는 쉼에서 나눈다"""
    n=SR//100;db=20*np.log10(np.sqrt((y[:len(y)//n*n].reshape(-1,n)**2).mean(1))+1e-6);q=db<np.percentile(db,90)-26;P=[];i=0
    while i<len(q):
        j=i
        while j<len(q) and q[j]:j+=1
        if j-i>=9 and i>0 and j<len(q):P.append(((i+j)/2*n,j-i))
        i=j+1
    T=sum(len(t)+1 for _,t in g);at=0;cuts=[];prev=0
    for k in range(len(g)-1):
        at+=len(g[k][1])+1
        if g[k][0]==g[k+1][0]:continue
        want=at/T*len(y);C=[p for p in P if p[0]>prev+.2*SR and abs(p[0]-want)<max(1.6*SR,.12*len(y))]
        c=int(max(C,key=lambda p:p[1]/40-abs(p[0]-want)/(1.2*SR))[0]) if C else None
        cuts.append((k+1,c));prev=c or prev
    out=[];a=0;s=0
    for k,c in cuts:
        if c is None:out.append((g[s][0],y[a:a]));s=k;continue   # 쉼을 못 찾으면 앞뒤를 붙여 둔다
        out.append((g[s][0],y[a:c]));a=c;s=k
    out.append((g[s][0],y[a:]));return out
def cpu():
    f=open('/proc/cpuinfo').read()
    return ('bf',10) if 'amx_bf16' in f or 'avx512_bf16' in f or ' bf16 ' in f.replace('\n',' ') else ('bf',8) if 'avx512f' in f else ('fp',5)
def finish(name,docs,G,X,done,out,check,tries,T0):
    """고른 토막을 이어 붙이고 다듬어 저장한다"""
    parts=[];pos=0;start=[];last=-1
    def add(z):
        nonlocal pos
        parts.append(np.asarray(z,'f'));pos+=len(z)
    for j,g in enumerate(G):
        for i,z in split(tidy(done[j][1]),g):
            if i!=last:
                if last>=0:add(np.zeros(int(.85*SR)))
                while len(start)<=i:start.append(round(pos/SR,2))
                last=i
            elif parts:add(np.zeros(int(.45*SR)))
            if len(z):z=z.copy();e=min(200,len(z)//2);z[:e]*=np.linspace(0,1,e);z[-e:]*=np.linspace(1,0,e)
            add(z)
    while len(start)<len(docs[name]):start.append(round(pos/SR,2))
    y=bright(np.concatenate(parts));wav=f'/tmp/{name}.wav';sf.write(wav,y,48000)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wav,'-af','highpass=f=65,equalizer=f=280:t=q:w=1:g=-1.5,equalizer=f=4000:t=q:w=1:g=1.5,loudnorm=I=-17:TP=-1.5,aresample=48000','-sample_fmt','s16','-c:a','flac','-compression_level','8',f'{out}/{name}.flac'],check=True);os.remove(wav)
    fin,_=librosa.load(f'{out}/{name}.flac',sr=SR);B=start+[pos/SR];late=[[i,round(B[i],1),*[round(q,2) for q in check(fin[int(B[i]*SR):int(B[i+1]*SR)])]] for i in range(len(start)) if B[i+1]-B[i]>4.5];late=[x for x in late if x[2]<.75 or x[3]<.5]
    weak=[[G[j][0][0],*done[j][2:5],X[j],done[j][5]] for j in range(len(G)) if not done[j][0][0]]
    json.dump({'fix':1,'s':start,'d':round(pos/SR,2),'weak':weak,'late':late,'chunks':len(G),'voice':[done[j][3] for j in range(len(G))]},open(f'{out}/{name}.json','w'),ensure_ascii=False)
    print(f'{name[:2]}* 소리 {pos/SR:.0f}초, 작업 {time.time()-T0:.0f}초, 확인할 곳 {len(weak)}/{len(G)}, 완성본에서 다른 목소리 {len(late)}, 만든 횟수 {tries}',flush=True)
DRY=float(os.environ.get('DRY','0'));PICK=int(os.environ.get('PICK','0'))
HEARD={}
def one_batch(X,q,C,m,P,check,seed,mean,hz):
    K=os.environ.get('RAW') and os.path.join(os.environ['RAW'],'b-'+hashlib.md5(('|'.join(X[j] for j in q)+str(seed)).encode()).hexdigest()+'.pt')
    if K and os.path.exists(K):   # 다시 켰을 때 이미 읽힌 묶음은 이어서 쓴다
        for i,c in torch.load(K,weights_only=False):C[q[i]].append(c)
        return
    n0={j:len(C[j]) for j in set(q)};t0=time.time();torch.manual_seed(seed)
    with torch.inference_mode():w,_=m.generate_voice_clone(text=[X[j] for j in q],language=['Korean']*len(q),voice_clone_prompt=[P]*len(q),max_new_tokens=int(max(len(X[j]) for j in q)*3+40),temperature=.7,subtalker_temperature=.7)
    for j,y in zip(q,w):
        y=np.asarray(y,'f')
        if len(y)<SR*.4:continue
        f,l=check(y);p=tone(y);e=float(mean@check.v(librosa.resample(y,orig_sr=SR,target_sr=16000)));C[j].append((e-.01*abs(12*np.log2(max(p,60)/hz)),y,f,l,p,e))
    if K:torch.save([(q.index(j),c) for j in n0 for c in C[j][n0[j]:]],K+'.t');os.replace(K+'.t',K)
    print(f'묶음 {len(q)}개 {time.time()-t0:.0f}초',flush=True)
ENOUGH=.925   # 여덟 번 읽혀 고른 첫 편의 가운데 값. 네 번 만에 이만큼 가까우면 더 읽히지 않는다
def pick(X,todo,done,m,P,check,ear,BATCH,seed,mean,n=PICK,hz=128):
    """같은 글도 읽을 때마다 높이와 음색이 달라진다. 덩어리마다 n번 읽혀, 검사를 통과한 것 가운데 원본의 평균 목소리(mean)와 높이(hz)에 가장 가까운 것을 쓴다"""
    C={j:[] for j in todo};tries=0;H={j:HEARD.setdefault(X[j],[]) for j in todo};good=lambda c:c[2]>=.8 and c[3]>=.6 and 108<=c[4]<=155 and c[0]>=ENOUGH;Q=[]
    for part in range(2):
        L=sorted([j for j in todo for _ in range(n//2) if part==0 or not any(map(good,C[j]))],key=lambda j:len(X[j]))
        for a in range(0,len(L),BATCH):Q.append((part,a,L[a:a+BATCH]));one_batch(X,Q[-1][2],C,m,P,check,seed+a+part*2500,mean,hz);tries+=len(Q[-1][2])
    for j,c in C.items():   # 가까운 차례로 받아 적어, 글이 맞는 첫째 것을 쓴다
        for g,y,f,l,p,e in sorted(c,key=lambda x:-x[0]):
            t=X[j];h=ear(y);k=like(t,h);sec=len(y)/SR
            if not len(t)*.075<sec+.6<len(t)*.26+2.2:k*=.8
            same=k>.8 and any(like(o,h)>.97 for o in H[j]);H[j].append(h)   # 두 번 똑같이 들리면 받아쓰기 쪽 차이로 본다(main과 같은 규칙)
            ok=f>=.8 and l>=.6 and 108<=p<=155 and (k>=.92 or same)
            if t in STORY:
                hi=max(0.,high(y));g-=.05*hi;ok=ok and hi<=(0 if len(H[j])<=4 else .7 if len(H[j])<=7 else 1.5)
                if hi:print('높은 대사',j,round(hi,1),'다시 읽힘' if not ok else '받음',flush=True)
            z=((ok,g+min(k/.92,1)),y,round(k,2),round(f,2),round(l,2),h)
            if j not in done or z[0]>done[j][0]:done[j]=z
            if ok:print('고름',j,f'{len(c)}번 중, 평균 목소리와 {e:.3f}, 높이 {p:.0f}',flush=True);break
    return tries
def main():
    docs=json.load(open(sys.argv[1]));out=sys.argv[3];os.makedirs(out,exist_ok=True)
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    kind,BATCH=(os.environ['KIND'],int(os.environ['BATCH'])) if os.environ.get('KIND') else cpu();torch.set_num_threads(int(os.environ.get('THREADS',0)) or os.cpu_count() or 4);DEV=os.environ.get('DEV','cpu');kt={'bf':torch.bfloat16,'f16':torch.float16}.get(kind,torch.float32)
    v=torch.load(sys.argv[2],weights_only=True);check=Voice(v.pop('check'));v['ref_spk_embedding']=v['ref_spk_embedding'].to(kt);P=VoiceClonePromptItem(**v)
    m=Qwen3TTSModel.from_pretrained(M+'/qwen',device_map=DEV,dtype=kt);ear=Ear()
    tk=m.model.speech_tokenizer;dec=tk.decode
    def one(xs):
        r=[dec([x]) for x in xs];return [a[0][0] for a in r],r[0][1]
    tk.decode=one   # 한 번에 하나씩 풀어 메모리를 아낀다
    print('방식',kind,BATCH,flush=True);end=time.time()+float(os.environ.get('LIMIT','1e9'));soft=time.time()+float(os.environ.get('SOFT','1e9'))
    if PICK and os.environ.get('POOL'):   # 여러 편의 토막을 한 묶음으로 읽힌다. 짧은 편을 하나씩 만들면 묶음이 비어 세 배쯤 느리다
        T0=time.time();RAW=os.environ['RAW'];os.makedirs(RAW,exist_ok=True);mean=np.load(os.environ['MEAN']);B=int(os.environ['POOL']);seed=int(os.environ.get('SEED','5'))
        A=[(n,pieces(docs[n])) for n in docs];X=[' '.join(t for _,t in g) for _,G in A for g in G];STORY.update(' '.join(t for _,t in g) for n,G in A if n.startswith('sb') for g in G);rf=lambda j:f'{RAW}/{hashlib.md5(X[j].encode()).hexdigest()}.pt'
        done={j:torch.load(rf(j),weights_only=False) for j in range(len(X)) if os.path.exists(rf(j))};tries=0
        HF=RAW+'/heard.json';HEARD.update(json.load(open(HF)) if os.path.exists(HF) else {})
        for go in range(int(os.environ.get('GOS','3'))):
            todo=[j for j in range(len(X)) if j not in done or not done[j][0][0]]
            if not todo:break
            tries+=pick(X,todo,done,m,P,check,ear,B,seed+go*5000,mean)
            for j in todo:
                if j in done and done[j][0][0]:torch.save(done[j],rf(j))
            print(f'읽힘 {tries}/{len(X)} {time.time()-T0:.0f}초',flush=True)
        json.dump(HEARD,open(HF,'w'),ensure_ascii=False);a=0
        for n,G in A:
            finish(n,docs,G,X[a:a+len(G)],{i:done[a+i] for i in range(len(G))},out,check,tries,T0);a+=len(G)
        return
    for name in docs:
        if os.path.exists(f'{out}/{name}.json'):continue
        if time.time()>soft:break
        if os.environ.get('CLAIM'):   # 한 컴퓨터에서 여럿이 돌 때 같은 글을 맡지 않게 한다
            try:os.close(os.open(os.environ['CLAIM']+'/'+name,os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
        if time.time()+sum(map(len,docs[name]))*float(os.environ.get('PACE','.8'))>end:continue
        T0=time.time();G=pieces(docs[name],lim=int(os.environ.get('LIMC','170')));X=[' '.join(t for _,t in g) for g in G];done={};heard={};tries=0;todo=list(range(len(G)));seed=int(os.environ.get('SEED','5'));RAW=os.environ.get('RAW')
        if RAW:
            os.makedirs(RAW,exist_ok=True);rf=lambda j:f'{RAW}/{hashlib.md5(X[j].encode()).hexdigest()}.pt'
            for j in todo:
                if os.path.exists(rf(j)):done[j]=torch.load(rf(j),weights_only=False)
            todo=[j for j in todo if j not in done]
        if PICK:
            mean=np.load(os.environ['MEAN'])
            for go in range(3):
                todo=[j for j in range(len(G)) if j not in done or not done[j][0][0]]
                if todo:tries+=pick(X,todo,done,m,P,check,ear,BATCH,seed+go*5000,mean)
                for j in todo:
                    if RAW and j in done and done[j][0][0]:torch.save(done[j],rf(j))
            todo=[]
        for go in range(0 if PICK else 5):
            todo.sort(key=lambda j:len(X[j]));bad=[]
            for a in range(0,len(todo),BATCH):
                q=todo[a:a+BATCH];torch.manual_seed(seed+a);n=len(q);tp=(.7,.7,.7,.7,.7)[go]
                with torch.inference_mode():
                    w,_=m.generate_voice_clone(text=[X[j] for j in q],language=['Korean']*n,voice_clone_prompt=[P]*n,max_new_tokens=int(max(len(X[j]) for j in q)*3+40),temperature=tp,subtalker_temperature=tp)
                for j,y in zip(q,w):
                    y=np.asarray(y,dtype='float32');t=X[j];sec=len(y)/SR;tries+=1;h=ear(y) if sec>.4 else '';s=like(t,h)
                    if not len(t)*.075<sec+.6<len(t)*.26+2.2:s*=.8
                    same=j in heard and like(heard[j],h)>.97 and s>.8;heard[j]=h   # 두 번 똑같이 들리면 받아쓰기 쪽 차이로 본다
                    f,l=check(y);p=tone(y);okv=f>=.8 and l>=.6 and 108<=p<=155;okt=s>=.92 or same
                    b0=okv and okt;d=dry(y) if b0 and DRY else 99.;sc=(b0 and d>=DRY,b0,.5*min(d-DRY,0)+min(f/.8,1)+min(l/.6,1)-abs(np.log2(max(p,60)/130))+2*min(s/.92,1))
                    if j not in done or sc>done[j][0]:done[j]=(sc,y,round(s,2),round(f,2),round(l,2),h)
                    if not (done[j][0][0] or done[j][0][1] and go>=2):bad.append(j)
                    elif RAW:torch.save(done[j],rf(j))
            seed+=1000;todo=bad
            if not todo:break
        for j in done:
            if len(done[j][0])==3:done[j]=((done[j][0][1],done[j][0][2]),)+done[j][1:]   # 울림만 아쉬운 것은 통과한 것 가운데 가장 나은 것을 쓴다
        finish(name,docs,G,X,done,out,check,tries,T0)
if __name__=='__main__':main()
