"""구글 Colab GPU에서 뒤쪽 글부터 녹음한다. colab.py 묶음.json 목소리.pt 결과폴더"""
import sys,os,json,time,shutil
os.environ['DEV']='cuda:0';os.environ.setdefault('TONE','8')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
PART=os.environ.get('PART','0/1').split('/');LOG=os.path.join(sys.argv[3],'진행상황.txt' if PART[1]=='1' else f'progress{PART[0]}.txt');os.makedirs(sys.argv[3],exist_ok=True)
def log(*a):
    try:open(LOG,'a').write(time.strftime('%m-%d %H:%M:%S ',time.gmtime(time.time()+32400))+' '.join(map(str,a))+'\n')
    except OSError:pass
def boom(t,e,tb):
    import traceback;log('오류',t.__name__,str(e)[:300],'|',' < '.join(f'{os.path.basename(f.filename)}:{f.lineno}' for f in traceback.extract_tb(tb)[-5:][::-1]));sys.__excepthook__(t,e,tb)
sys.excepthook=boom;log('시작',*sys.argv[4:])
import torch,numpy as np,librosa,voice as V
from transformers import pipeline
class Ear:
    def __init__(s):s.p=pipeline('automatic-speech-recognition',model='openai/whisper-large-v3-turbo',torch_dtype=torch.float16,device=0)
    def __call__(s,y):
        y=librosa.resample(y,orig_sr=V.SR,target_sr=16000).astype('f');z=[y[a:a+28*16000] for a in range(0,len(y),28*16000)]
        return ' '.join(s.p(x,generate_kwargs={'language':'korean','task':'transcribe'})['text'] for x in z if len(x)>=3200)
V.Ear=Ear
import onnxruntime as ort,threading,queue,hashlib,subprocess
from torchaudio.compliance.kaldi import fbank
class Voice(V.Voice):
    """같은 검사 모델을 GPU로 돌린다"""
    def __init__(s,ref):
        s.r=np.asarray(ref);s.e=ort.InferenceSession(V.M+'/spk.onnx',providers=[p for p in('CUDAExecutionProvider','CPUExecutionProvider') if p in ort.get_available_providers()]);log('검사',s.e.get_providers()[0])
    def v(s,x):
        f=fbank(torch.as_tensor(np.asarray(x,'f'))[None],num_mel_bins=80,sample_frequency=16000,dither=0,snip_edges=False,high_freq=-400,window_type='povey');f=f-f.mean(0)
        z=s.e.run(None,{'x':f[None].numpy()})[0][0];return z/np.linalg.norm(z)
V.Voice=Voice
def session(gpu):
    o=[('CUDAExecutionProvider',{'arena_extend_strategy':'kSameAsRequested','gpu_mem_limit':5<<30})] if gpu and 'CUDAExecutionProvider' in ort.get_available_providers() else ['CPUExecutionProvider']
    return ort.InferenceSession(V.M+'/flashsr.onnx',providers=o)
class Up:
    """소리를 맑게 하는 단계. GPU 메모리가 모자라면 CPU로 한다(결과는 같다)"""
    g=c=None
    def __call__(s,z):
        try:
            if s.g is None:torch.cuda.empty_cache();s.g=session(True);log('다듬기',s.g.get_providers()[0])
            if s.g is not False:return s.g.run(None,{'audio_values':z})[0]
        except Exception as e:log('다듬기를 CPU로 바꿈',type(e).__name__);s.g=False
        s.c=s.c or session(False);return s.c.run(None,{'audio_values':z})[0]
V.UP=Up();V._up=True
b_path=sys.argv[1];b=json.load(open(b_path));out=sys.argv[3];os.makedirs(out,exist_ok=True)
S=[list(s)[::-1] for s in b['shards']];D={k:v for s in b['shards'] for k,v in s.items()}
order=[s[i] for i in range(max(map(len,S))) for s in S if i<len(s)]
order=order[int(PART[0])::int(PART[1])]
kind,batch=sys.argv[4],int(sys.argv[5]);V.cpu=lambda:(kind,batch)
first=min(order[:40],key=lambda k:sum(map(len,D[k])));order.remove(first);order.insert(0,first)   # 짧은 글로 먼저 시험
if shutil.disk_usage(out).free<3e9:sys.exit('드라이브 빈 공간이 3GB보다 적습니다')
json.dump({k:D[k] for k in order},open(f'/tmp/order{PART[0]}.json','w'));sys.argv[1]=f'/tmp/order{PART[0]}.json';sys.argv=sys.argv[:4]
log('GPU',torch.cuda.get_device_name(0),'글',len(order))
import builtins;say=builtins.print
def tell(*a,**k):log(*a);say(*a,**k)
V.print=tell
WORK=os.environ.get('WORK') or ('/content' if os.path.isdir('/content') else '');RAW=os.environ['RAW']=WORK+'/raw' if WORK else '/tmp/rawc';os.makedirs(RAW,exist_ok=True)
from qwen_tts import Qwen3TTSModel as Q
gen=[0];old=Q.generate_voice_clone
def timed(m,**k):
    t=time.time();w,r=old(m,**k);gen[0]+=1
    if gen[0]<=8 or gen[0]%40==0:log('묶음',len(k['text']),'소리',round(sum(map(len,w))/r),'초, 작업',round(time.time()-t),'초')
    return w,r
Q.generate_voice_clone=timed
SRC=os.path.dirname(os.path.abspath(__file__))
def fresh():
    """새로 고친 도구나 다른 곳에서 끝난 글이 있으면 받는다. 도구가 바뀌었으면 처음부터 다시 켠다"""
    try:
        h=lambda:[hashlib.md5(open(f'{SRC}/{f}','rb').read()).hexdigest() for f in('colab.py','voice.py')]
        a=h();subprocess.run('git fetch -q --depth 1 origin claude/project-thread-o0lgp4 && git checkout -q FETCH_HEAD -- tts',shell=True,cwd=SRC+'/..',timeout=120)
        if h()!=a:log('새 도구로 다시 켬');os.execv(sys.executable,[sys.executable,'-W','ignore',__file__,b_path,*sys.argv[2:],kind,str(batch)])
        return set(open(SRC+'/skip.txt').read().split()) if os.path.exists(SRC+'/skip.txt') else set()
    except Exception as e:log('확인 못 함',type(e).__name__);return set()
# V.main은 글을 하나씩 다룬다. 그 전에 여러 글의 토막을 한데 모아 크게 묶어 만들고, 통과한 것만 RAW에 둔다
BIG=int(os.environ.get('BIG','64'));done=lambda k:os.path.exists(f'{out}/{k}.json')
class Docs(dict):
    def __iter__(s):
        todo=[k for k in order if not done(k)];first_go=True
        while True:
            skip=fresh() if WORK else set();todo=[k for k in todo if k not in skip and not done(k)]
            if not todo:return
            now=[];n=0
            while todo and n<(BIG if first_go else BIG*4):k=todo.pop(0);now.append(k);n+=len(V.pieces(D[k]))
            while True:
                try:pre(now);break
                except torch.cuda.OutOfMemoryError:
                    if BIG<=8:raise
                    globals()['BIG']=BIG//2;log('메모리가 모자라 한 번에',BIG,'토막씩')
                torch.cuda.empty_cache()
            first_go=False;torch.cuda.empty_cache()
            yield from now
def pre(now):
    m,P,ear,check=H['m'],H['P'],H['ear'],H['check'];t0=time.time();rf=lambda t:f'{RAW}/{hashlib.md5(t.encode()).hexdigest()}.pt'
    X=sorted({' '.join(t for _,t in g) for k in now for g in V.pieces(D[k])}-{None},key=len);X=[t for t in X if not os.path.exists(rf(t))];N=len(X);best={};heard={};why=[0,0,0];sec_ok=[0.];first=None
    def judge(q):
        while (z:=q.get()) is not None:
            for t,y in zip(*z):
                try:
                    y=np.asarray(y,dtype='float32');sec=len(y)/V.SR;f,l=check(y);p=V.tone(y);h=ear(y) if sec>.4 else '';s=V.like(t,h)
                    if not len(t)*.075<sec+.6<len(t)*.26+2.2:s*=.8
                    same=t in heard and V.like(heard[t],h)>.97 and s>.8;heard[t]=h
                    okv=f>=.8 and l>=.6;okp=108<=p<=155;okt=s>=.92 or same;why[0]+=not okt;why[1]+=not okv;why[2]+=not okp
                    r=((okv and okp and okt,min(f/.8,1)+min(l/.6,1)-abs(np.log2(max(p,60)/130))+2*min(s/.92,1)),y,round(s,2),round(f,2),round(l,2),h)
                    if t not in best or r[0]>best[t][0]:best[t]=r
                    if best[t][0][0]:torch.save(best[t],rf(t));sec_ok[0]+=sec
                except Exception as e:log('검사 오류',type(e).__name__,str(e)[:100])
    for go,tp in enumerate((.7,.6,.7,.5,.6)):
        q=queue.Queue();j=threading.Thread(target=judge,args=(q,));j.start()
        try:
            for a in range(0,len(X),BIG):
                u=X[a:a+BIG];torch.manual_seed(5+a+1000*go)
                with torch.inference_mode():w,_=m.generate_voice_clone(text=u,language=['Korean']*len(u),voice_clone_prompt=[P]*len(u),max_new_tokens=int(max(map(len,u))*3+40),temperature=tp,subtalker_temperature=tp)
                q.put((u,w))
        finally:q.put(None);j.join()
        X=[t for t in X if t not in best or not best[t][0][0]]
        if first is None:first=N-len(X)
        if not X:break
    for t in X:
        if t in best:torch.save(best[t],rf(t))   # 끝까지 못 통과한 것은 가장 나은 것을 두고 '확인할 곳'으로 남긴다
    log(f'{len(now)}편 토막 {N}, 한 번에 통과 {first}, 끝내 못 통과 {len(X)}, 소리 {sec_ok[0]:.0f}초, 작업 {time.time()-t0:.0f}초, 떨어진 까닭 글/목소리/높이 {why}')
# V.main이 만든 모델을 함께 쓰려고 잡아 둔다
H={}
def keep(cls,name):
    def f(*a,**k):H[name]=x=cls(*a,**k);return x
    return f
V.Ear=keep(V.Ear,'ear');V.Voice=keep(V.Voice,'check');fp=Q.from_pretrained
Q.from_pretrained=classmethod(lambda c,*a,**k:H.setdefault('m',fp(*a,**k)))
import qwen_tts.inference.qwen3_tts_model as QM;QM.VoiceClonePromptItem=keep(QM.VoiceClonePromptItem,'P')
class J:   # V.main이 읽는 글 묶음을 바꿔 끼운다
    def __getattr__(s,n):return getattr(json,n)
    def load(s,f):return Docs(json.load(f))
V.json=J();V.main();log('끝')
