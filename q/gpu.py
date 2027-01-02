"""GPU에서 쉬지 않고 녹음한다. gpu.py 묶음.json 목소리.pt 결과폴더
만드는 일, 검사, 마무리를 따로 돌려 GPU가 기다리지 않게 한다. 모델, 목소리, 검사 기준은 voice.py와 같다."""
import sys,os,json,time,hashlib,subprocess,queue
import multiprocessing as mp
os.environ.setdefault('DEV','cuda:0');os.environ.setdefault('TONE','8')
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
B_PATH,V_PATH,OUT=sys.argv[1:4];PART=os.environ.get('PART','0/1').split('/');WORK=os.environ.get('WORK','/tmp/gpuwork');RAW=WORK+'/raw'
GPU=os.environ['DEV']!='cpu';TRY=int(os.environ.get('TRY','5'));LIKE=float(os.environ.get('LIKE','.8'));LO,MID,HI=map(float,os.environ.get('PITCH','108 130 155').split())   # 말 높이(Hz): 낮은 끝, 가운데, 높은 끝
PICK=int(os.environ.get('PICK','0'));HALF=PICK//2 or 1;HARD=int(os.environ.get('HARD','0'));TAKES=int(os.environ.get('TAKES','0'));HALF=8 if TAKES else HALF   # HARD: 잘 안 되는 대사만 모아 여러 번(이 횟수까지) 읽힌다
#  # 한 토막을 여러 번 읽혀 원본의 평균 목소리에 가장 가까운 것을 고른다(voice.py의 pick과 같은 기준)
def log(*a):
    s=time.strftime('%m-%d %H:%M:%S',time.gmtime(time.time()+9*3600))+' '+' '.join(map(str,a))
    with open(f'{OUT}/progress{PART[0]}.txt','a') as f:f.write(s+'\n')
rf=lambda t:f'{RAW}/{hashlib.md5(t.encode()).hexdigest()}.pt'
def save(x,p):
    import torch
    torch.save(x,p+'.tmp');os.replace(p+'.tmp',p)
def ort_session(name,gb):
    import onnxruntime as ort
    c='CUDAExecutionProvider'
    if GPU and c in ort.get_available_providers():   # 길이가 바뀔 때마다 방법을 새로 고르느라 늦어지지 않게 한다
        try:return ort.InferenceSession(os.environ['MODELS']+name,providers=[(c,{'cudnn_conv_algo_search':'DEFAULT','arena_extend_strategy':'kSameAsRequested','gpu_mem_limit':int(gb*2**30)}),'CPUExecutionProvider'])
        except Exception as e:log('CPU로 함',name,type(e).__name__)
    o=ort.SessionOptions();o.intra_op_num_threads=2
    return ort.InferenceSession(os.environ['MODELS']+name,o,providers=['CPUExecutionProvider'])
def voice_class():
    import voice as V,numpy as np,torch
    from torchaudio.compliance.kaldi import fbank
    class Voice(V.Voice):
        def __init__(s,ref):s.r=np.asarray(ref);s.e=ort_session('/spk.onnx',1.)
        def v(s,x):
            f=fbank(torch.as_tensor(np.asarray(x,'f'))[None],num_mel_bins=80,sample_frequency=16000,dither=0,snip_edges=False,high_freq=-400,window_type='povey');f=f-f.mean(0)
            f=f[None].numpy()
            s.k=getattr(s,'k',0)+1
            if GPU and s.k>=150 and 'CUDAExecutionProvider' not in s.e.get_providers():s.k=0;s.e=ort_session('/spk.onnx',1.)   # 잠깐 CPU로 밀렸으면 다시 GPU로
            try:z=s.e.run(None,{'x':f})[0][0]
            except Exception:   # GPU 메모리가 모자라면 그 토막만 CPU로 재고, GPU 쪽은 비워 새로 연다
                import onnxruntime as ort,gc
                s.c=getattr(s,'c',None) or ort.InferenceSession(os.environ['MODELS']+'/spk.onnx',providers=['CPUExecutionProvider']);z=s.c.run(None,{'x':f})[0][0]
                s.e=None;gc.collect();s.e=ort_session('/spk.onnx',1.)
            return z/np.linalg.norm(z)
    return Voice
def guard(name,f,q):
    try:f(*q)
    except BaseException as e:
        import traceback
        log('오류',name,type(e).__name__,str(e)[:200],'|',' < '.join(f'{os.path.basename(x.filename)}:{x.lineno}' for x in traceback.extract_tb(e.__traceback__)[-4:][::-1]));os._exit(3)
def in_parts(f,S,n=8,wait=5):
    """메모리가 모자라면 더 적게 묶어 이어 간다. 하나씩도 안 되면 잠시 기다렸다 다시 한다"""
    import torch,gc
    r=[];miss=0
    while len(r)<len(S):
        try:r+=f([dict(x) for x in S[len(r):len(r)+n]],n);miss=0;continue
        except torch.cuda.OutOfMemoryError:miss+=1
        if miss>12:raise RuntimeError('검사할 메모리가 계속 모자람')
        gc.collect();torch.cuda.empty_cache() if GPU else None
        if n>1:n=max(1,n//2);log('검사 묶음을 줄임',n)
        else:time.sleep(wait)
    return r
def firm(t,y,sr):
    """원본보다 빨리 읽거나, 높낮이가 크게 흔들리거나, 고음이 많은 만큼 점수를 뺀다. 견준 값은 앱의 완성본 31편에서 잰 평균(글자 6.54/초, 높낮이 3.7반음, 고음 비율). 소리는 바꾸지 않는다"""
    import numpy as np,librosa
    f0,v,_=librosa.pyin(y,fmin=70,fmax=260,sr=sr,frame_length=2048,hop_length=480);f=f0[v]
    if len(f)<20:return .05,(0,0,0)
    sp=float(np.std(12*np.log2(f/np.median(f))));z=np.flatnonzero(abs(y)>.02*abs(y).max());ra=len(t.replace(' ',''))/max((z[-1]-z[0])/sr,.5)
    P=abs(np.fft.rfft(y))**2;fr=np.fft.rfftfreq(len(y),1/sr);hi=10*np.log10(P[(fr>=2000)&(fr<8000)].sum()/P[(fr>=70)&(fr<2000)].sum())
    return .02*max(0,sp-3.5)+.03*max(0,ra-6.5)+.01*max(0,hi+float(os.environ.get('HI','-15.2'))*-1),(round(sp,1),round(ra,2),round(hi,1))
def judge(inq,outq):
    """만든 소리를 받아 적고 목소리와 높이를 재서 통과한 것만 둔다"""
    import torch,numpy as np,librosa,voice as V,ms
    MS=os.environ.get('MS');torch.set_num_threads(2);check=voice_class()(torch.load(V_PATH,weights_only=True)['check'])
    if GPU:
        torch.cuda.set_per_process_memory_fraction(.24)
        from transformers import pipeline
        p=pipeline('automatic-speech-recognition',model='openai/whisper-large-v3-turbo',torch_dtype=torch.float16,device=0)
        def hear(ys):
            S=[];w=[]
            for i,y in enumerate(ys):
                y=librosa.resample(y,orig_sr=V.SR,target_sr=16000).astype('f')
                for a in range(0,len(y),28*16000):
                    if len(y[a:a+28*16000])>=3200:S.append({'raw':y[a:a+28*16000],'sampling_rate':16000});w.append(i)
            r=in_parts(lambda x,n:p(x,batch_size=n,generate_kwargs={'language':'korean','task':'transcribe'}),S);o=['']*len(ys)
            for i,x in zip(w,r):o[i]=(o[i]+' '+x['text']).strip()
            return o
    else:
        E=V.Ear();hear=lambda ys:[E(y) for y in ys]
    MEAN=np.load(os.environ['MEAN']) if PICK else None;SC=[];FM={}
    PT=[];best={};heard={};n={};why=[0,0,0];tot=[0,0,0.];log('검사 준비')
    while (z:=inq.get()) is not None:
        t0=time.time();U,W=z;ys=[np.asarray(y,'float32')/32767 for y in W]
        H=hear(ys)
        for t,y,h in zip(U,ys,H):
            sec=len(y)/V.SR;s=V.like(t,h);n[t]=n.get(t,0)+1;tot[0]+=1
            if not len(t)*.075<sec+.6<len(t)*.26+2.2:s*=.8
            same=t in heard and V.like(heard[t],h)>.97 and s>.8;heard[t]=h
            f,l=check(y)
            if PICK:
                pt=V.tone(y);e=float(MEAN@check.v(librosa.resample(y,orig_sr=V.SR,target_sr=16000)));g=e-.01*abs(12*np.log2(max(pt,60)/128));PT.append(pt);fm=firm(t,y,V.SR) if os.environ.get('FIRM') and s>=.92 else (0,0);g-=fm[0]
                okt=s>=.92;okv=f>=.8 and l>=.6;okp=108<=pt<=155
                if os.environ.get('STORY'):hi=max(0.,V.high(y));g-=.05*hi;okp=okp and hi<=((0 if n[t]<=4 else .7 if n[t]<=7 else 1.5) if not HARD else 0 if n[t]<=24 else .7 if n[t]<=36 else 1.5)   # 아이 목소리를 흉내 내다 음이 튄 것(voice.py와 같은 규칙)
                ok=okt and okv and okp;why[0]+=not okt;why[1]+=not okv;why[2]+=not okp
                r=((ok,g+min(s/.92,1)),y,round(s,2),round(f,2),round(l,2),h)
                if TAKES and s>=.9 and l>=.55:   # 여러 번 읽힌 것을 모두 모아 두고, 앞뒤와 말투가 이어지는 것은 나중에 고른다
                    np.savez(f'{WORK}/takes/{hashlib.md5(t.encode()).hexdigest()}-{n[t]}.npz',y=(y*32767).astype('int16'),m=json.dumps(dict(s=round(s,3),f=round(f,3),l=round(l,3),e=round(e,4),hi=round(float(hi),2) if os.environ.get('STORY') else 0,tone=round(float(pt),1),h=h)))
                if t not in best or r[0]>best[t][0]:best[t]=r;FM[t]=fm[1]
                if n[t]%HALF:outq.put((t,None));continue
                b=best[t][0];fine=b[0] and (n[t]>=PICK or b[1]-1>=V.ENOUGH) and not TAKES
                if fine or n[t]>=(TAKES or HARD or (5 if os.environ.get('STORY') else 3)*PICK):
                    if os.environ.get('FIRM'):log('고름',round(b[1]-1,3),'높낮이/빠르기/고음',FM.get(t))
                    SC.append(b[1]-1);tot[1]+=bool(b[0]);tot[2]+=sec;save(best.pop(t),rf(t));outq.put((t,True))
                else:outq.put((t,False))
                continue
            okv=f>=LIKE and l>=.6;okt=s>=.92 or same;bad=0.
            if MS:   # 원고: 높이가 고른 것만 통과시키고, 빠지거나 더 들어간 말을 본다
                pt,sd,mx=ms.pit(y);semi=abs(12*np.log2(max(pt,50)/ms.HZ));de,ins=ms.gap(t,h);okt=s>=.92 and de<6 and ins<8;bad=sd+.6*max(0,semi-1)+.12*mx;need=ms.NEED[min(n[t],4)-1];okp=(sd<=need and semi<=ms.SEMI and mx<=ms.MX) or (n[t]>1 and bad<=need+ms.LATE)
            else:pt=V.tone(y);okp=LO<=pt<=HI
            PT.append(pt);why[0]+=not okt;why[1]+=not okv;why[2]+=not okp
            b0=okv and okp and okt;d=V.dry(y) if b0 and V.DRY and not MS else 99.   # 울림이 적은 것을 고르는 규칙은 voice.py와 같다
            r=((b0 and d>=V.DRY,b0,.5*min(d-V.DRY,0)+min(f/.8,1)+min(l/.6,1)-abs(np.log2(max(pt,60)/MID))+2*min(s/.92,1)),y,round(s,2),round(f,2),round(l,2),h)
            if MS:r=((okv and okp and okt,(-bad if okv and okt else -bad-10*(1-s)-.3*de-5*(not okv)),okv and okt),)+r[1:]
            if t not in best or r[0]>best[t][0]:best[t]=r
            if MS and n[t]>1 and best[t][0][2] and -best[t][0][1]<=ms.NEED[min(n[t],4)-1]+ms.LATE:best[t]=((True,)+best[t][0][1:],)+best[t][1:]   # 앞서 만든 것이 이번 기준에 맞으면 쓴다
            ok=bool(best[t][0][0] or not MS and best[t][0][1] and n[t]>=3)
            if ok or n[t]>=TRY:
                save(best.pop(t),rf(t));tot[1]+=ok;tot[2]+=sec;outq.put((t,True))
            else:outq.put((t,False))
        if tot[0]%200<len(U):log(f'검사 {tot[0]}번, 통과 {tot[1]}, 통과한 소리 {tot[2]/60:.0f}분, 까닭 글/목소리/높이 {why}, 높이 {np.percentile(PT,[10,50,90]).round()}, 원본과의 닮음 {np.median(SC) if PICK and SC else 0:.3f}, 이번 {len(U)}개 {time.time()-t0:.0f}초, 밀린 묶음 {inq.qsize()}')
def finish(inq,path):
    """토막이 다 모인 글을 이어 붙이고 다듬어 저장한다"""
    import torch,voice as V,qwen_tts
    os.environ['RAW']=RAW;torch.set_num_threads(2);V.Voice=voice_class();V.Ear=lambda:None;V.cpu=lambda:('fp',1)
    G=[ort_session('/flashsr.onnx',1.6),None,0]   # GPU 쪽, CPU 쪽, 다시 열기까지 남은 횟수
    def sharp(z):
        import onnxruntime as ort,gc
        if G[0] is None and G[2]<=0:G[0]=ort_session('/flashsr.onnx',1.6)
        if G[0] is not None:
            try:return G[0].run(None,{'audio_values':z})[0]
            except Exception as e:log('다듬기를 잠깐 CPU로',type(e).__name__);G[0]=None;G[2]=15;gc.collect()
        G[2]-=1;G[1]=G[1] or ort.InferenceSession(os.environ['MODELS']+'/flashsr.onnx',providers=['CPUExecutionProvider']);return G[1].run(None,{'audio_values':z})[0]
    V.UP=sharp;V._up=True;V.PICK=0   # 여기서는 고른 토막을 잇기만 한다. 검사에 걸린 토막이 있어도 멈추지 않고 '귀로 확인'으로 적는다
    class T:
        class model:
            class speech_tokenizer:decode=None
        def generate_voice_clone(s,**k):raise RuntimeError('토막이 모자람')
    import qwen_tts as Q
    Q.Qwen3TTSModel.from_pretrained=classmethod(lambda c,*a,**k:T())
    D=json.load(open(path))
    class Docs(dict):
        def __iter__(s):
            while (k:=inq.get()) is not None:yield k
    class J:
        def __getattr__(s,n):return getattr(json,n)
        def load(s,f):return Docs(D)
    say=print
    def tell(*a,**k):log(*a)
    V.json=J();V.print=tell;sys.argv=['x',path,V_PATH,OUT];os.environ.pop('SOFT',None);V.main()
def skips():return set()
def main():
    import torch,numpy as np,voice as V
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    os.makedirs(OUT,exist_ok=True);os.makedirs(RAW,exist_ok=True);os.makedirs(WORK+'/takes',exist_ok=True);b=json.load(open(B_PATH));os.environ.update(b.get('env',{}));S=[list(s)[::-1] for s in b['shards']];D={k:v for s in b['shards'] for k,v in s.items()}
    order=[s[i] for i in range(max(map(len,S))) for s in S if i<len(s)]
    r=int(len(order)*float(os.environ.get('ROT','0')));order=(order[r:]+order[:r])[int(PART[0])::int(PART[1])]   # 여러 곳에서 돌릴 때 겹치지 않게 시작 자리를 옮긴다
    path=f'{WORK}/docs.json';json.dump({k:D[k] for k in order},open(path,'w'))
    x=mp.get_context('spawn');jq,rq,fq=x.Queue(3),x.Queue(),x.Queue()
    J=x.Process(target=guard,args=('검사',judge,(jq,rq)));F=x.Process(target=guard,args=('마무리',finish,(fq,path)));J.start();F.start()
    dt=torch.float16 if GPU else torch.bfloat16
    v=torch.load(V_PATH,weights_only=True);v.pop('check');v['ref_spk_embedding']=v['ref_spk_embedding'].to(dt);P=VoiceClonePromptItem(**v)
    if GPU:torch.cuda.set_per_process_memory_fraction(float(os.environ.get('FRAC','.54')))   # 검사와 마무리가 쓸 자리를 남긴다
    m=Qwen3TTSModel.from_pretrained(os.environ['MODELS']+'/qwen',device_map=os.environ['DEV'],dtype=dt);tk=m.model.speech_tokenizer;dec=tk.decode
    def one(xs):
        r=[dec([x]) for x in xs];return [a[0][0] for a in r],r[0][1]
    tk.decode=one
    t0=time.time();soft=t0+float(os.environ.get('SOFT','1e9'));budget=float(os.environ.get('BUDGET','3000'));full=budget;good=0;top=int(os.environ.get('TOP','40'));KEEP=int(os.environ.get('KEEP','160'))
    todo=[k for k in order if not os.path.exists(f'{OUT}/{k}.json')];wait={};need={};age={};pool=[];asked=0;skip=set();c=0;made=0.;fly=0;log('시작',len(todo),'글')
    def settle(t):
        for k in wait.pop(t,()):
            need[k].discard(t)
            if not need[k]:del need[k];fq.put(k)
    while True:
        if J.exitcode is not None or F.exitcode is not None:log('돕는 일이 멈춰 처음부터 다시 켬');J.kill();F.kill();os._exit(3)
        while True:
            try:t,ok=rq.get_nowait()
            except queue.Empty:break
            fly-=1
            if ok:settle(t)
            elif ok is False:pool+=[t]*HALF
        while todo and len(pool)<KEEP and time.time()<soft:
            if time.time()-asked>600:skip=skips();asked=time.time()
            k=todo.pop(0)
            if k in skip:continue
            X={' '.join(t for _,t in g) for g in V.pieces(D[k],lim=int(os.environ.get('LIMC','170')))};X={t for t in X if not os.path.exists(rf(t))};need[k]=set(X)
            if not X:del need[k];fq.put(k);continue
            for t in X:
                if t not in wait:pool+=[t]*HALF;age[t]=len(age)   # 먼저 시작한 글부터 끝낸다
                wait.setdefault(t,[]).append(k)
        if not pool:
            if fly:time.sleep(.5);continue
            break
        if fly and len(pool)<8 and not (todo and time.time()<soft):time.sleep(.5)   # 끝에는 남은 것을 모아서 만든다
        pool.sort(key=len);i=(c*7919)%len(pool) if c%4==3 else min(range(len(pool)),key=lambda j:age.get(pool[j],0));u=[pool[i]];lo=hi=i   # 길이가 비슷한 것끼리 묶는다
        while len(u)<top:
            a=len(pool[i])-len(pool[lo-1]) if lo>0 else 1e9;z=len(pool[hi+1])-len(pool[i]) if hi+1<len(pool) else 1e9
            if min(a,z)>=1e9:break
            if a<=z:lo-=1
            else:hi+=1
            if (hi-lo+1)*len(pool[hi])>budget:
                if a<=z:lo+=1
                else:hi-=1
                break
            u=pool[lo:hi+1]
        u=pool[lo:hi+1];tp=(.7,.6)[c%2];torch.manual_seed(5+c+100000*int(PART[0]));c+=1;t1=time.time()
        try:
            with torch.inference_mode():w,_=m.generate_voice_clone(text=u,language=['Korean']*len(u),voice_clone_prompt=[P]*len(u),max_new_tokens=int(max(map(len,u))*3+40),temperature=tp,subtalker_temperature=tp)
        except torch.cuda.OutOfMemoryError:
            budget*=.8;good=0;log('메모리가 모자라 묶음을 줄임',round(budget));w=None
        if w is None:
            torch.cuda.empty_cache()
            if budget<300:raise SystemExit('메모리가 모자람')
            continue
        good+=1
        if good>=8 and budget<full:budget=min(full,budget*1.12);good=0   # 잠깐 모자랐던 것이면 묶음을 다시 키운다
        del pool[lo:hi+1];w=[(np.clip(np.asarray(y,'float32'),-1,1)*32767).astype('int16') for y in w];s=sum(map(len,w))/V.SR;made+=s;fly+=len(u)
        while True:
            try:jq.put((u,w),timeout=20);break
            except queue.Full:
                if J.exitcode is not None:break
        if c<=6 or c%15==0:log(f'묶음 {c}: {len(u)}개 소리 {s:.0f}초 작업 {time.time()-t1:.0f}초, 모두 {made/60:.0f}분을 {(time.time()-t0)/60:.0f}분에, 남은 토막 {len(pool)}, 만드는 글 {len(need)}, 마무리 기다림 {fq.qsize()}')
    log('만들기 끝, 마무리 기다림',fq.qsize());jq.put(None);fq.put(None);J.join();F.join()
    if F.exitcode:os._exit(3)
    log('끝',sum(f.endswith('.json') for f in os.listdir(OUT)),'편')
if __name__=='__main__':
    main()
