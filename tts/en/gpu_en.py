"""GPU에서 영어 낭독 6번. gpu_en.py 묶음.json 목소리.pt 결과폴더 (gpu.py가 부른다)
만드는 방법과 통과 기준은 voice_en.py 그대로. 받아쓰기만 GPU의 whisper turbo로, 목소리·높이 재기는 여러 갈래로 해서 GPU가 덜 기다리게 한다."""
import sys,os,json,time,subprocess
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);B,VP,OUT=sys.argv[1:4]
I,N=map(int,os.environ.get('PART','0/1').split('/'));DEV=os.environ.setdefault('DEV','cuda:0');GPU=DEV!='cpu';M=os.environ['MODELS'];WORK=os.environ.get('WORK','/tmp/gpuwork')
def log(*a):
    s=time.strftime('%m-%d %H:%M:%S',time.gmtime(time.time()+9*3600))+' '+' '.join(map(str,a));print(s,flush=True)
    with open(f'{OUT}/progress{I}.txt','a') as f:f.write(s+'\n')
def skips():
    try:
        subprocess.run('git fetch -q --depth 1 origin claude/project-thread-o0lgp4 && git checkout -q FETCH_HEAD -- tts/en/skip.txt',shell=True,cwd=HERE+'/../..',timeout=60)
        return set(open(HERE+'/skip.txt').read().split())
    except Exception:return set()
def main():
    os.makedirs(OUT,exist_ok=True)
    try:import num2words
    except ImportError:subprocess.run([sys.executable,'-m','pip','install','-q','num2words'],check=True)
    import numpy as np,torch,librosa,soundfile as sf,voice_en as E,qwen_tts
    from transformers import WhisperForConditionalGeneration as WF,WhisperProcessor as WP
    wt=M+'/wt' if os.path.isdir(M+'/wt') else 'openai/whisper-large-v3-turbo'
    pr=WP.from_pretrained(wt);wm=WF.from_pretrained(wt,dtype=torch.float16 if GPU else torch.float32).to(DEV).eval()
    pool=ThreadPoolExecutor(int(os.environ.get('THREADS','2')));F={};key=lambda y:hash(np.asarray(y,'f').tobytes())
    import sherpa_onnx as so
    ex=so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=M+'/spk.onnx',num_threads=1))
    def meas(x):
        t=ex.create_stream();t.accept_waveform(16000,x);t.input_finished();v=np.array(ex.compute(t));f,o,_=librosa.pyin(x,fmin=60,fmax=350,sr=16000,frame_length=1024);f=f[o]
        return v/np.linalg.norm(v),float(np.median(f)) if len(f)>10 else 0.
    def hear(X):   # 28초씩 끊어 한꺼번에 받아쓴다
        P=[(i,x[a:a+28*16000]) for i,x in enumerate(X) for a in range(0,len(x),28*16000) if len(x[a:a+28*16000])>=3200];h=['']*len(X)
        for a in range(0,len(P),8):
            q=P[a:a+8];f=pr([z for _,z in q],sampling_rate=16000,return_tensors='pt').input_features.to(DEV,wm.dtype)
            with torch.inference_mode():o=wm.generate(f,language='en',task='transcribe',max_new_tokens=200)
            for (i,_),t in zip(q,pr.batch_decode(o,skip_special_tokens=True)):h[i]+=' '+t
        return [t.strip() for t in h]
    class Ear:
        def __call__(s,y):return F.pop(key(y))
    E.Ear=Ear;Q=qwen_tts.Qwen3TTSModel;gen0=Q.generate_voice_clone;st=[0.,0.,0.]
    def gen(self,*a,**k):
        tk=self.model.speech_tokenizer
        if not hasattr(tk,'_all'):   # 소리로 바꾸는 일은 하나씩 해서 메모리를 아낀다
            tk._all=tk.decode
            def one(xs):
                r=[tk._all([x]) for x in xs];return [q[0][0] for q in r],r[0][1]
            tk.decode=one
        t=time.time();w,sr=gen0(self,*a,**k);st[0]+=time.time()-t;t=time.time();w=[np.asarray(y,'f') for y in w];G=[y for y in w if len(y)/E.SR>.5 and np.isfinite(y).all()]
        if len(G)<len(w):log('짧거나 깨진 소리',len(w)-len(G))
        X=[librosa.resample(y,orig_sr=E.SR,target_sr=16000).astype('f') for y in G];R=[pool.submit(meas,x) for x in X]
        for y,h,r in zip(G,hear(X),R):F[key(y)]=(h,*r.result())
        st[1]+=time.time()-t;st[2]+=sum(map(len,w))/E.SR;log(f'묶음 {len(w)}개, 지금까지 소리 {st[2]/60:.1f}분, 만들기 {st[0]/60:.1f}분, 검사 {st[1]/60:.1f}분');return w,sr
    Q.generate_voice_clone=gen
    D=json.load(open(B))['docs'];K=list(D);r=int(os.environ.get('START','24' if os.path.isdir('/kaggle/working') else '0'))+I*12;   # 코랩은 맨 앞, 캐글은 24번째와 36번째 편부터
    K=K[r:]+K[:r];end=time.time()+float(os.environ.get('LIMIT','5400' if os.path.isdir('/kaggle/working') else '40000'));log('영어 시작',len(K),'편, 첫 편',K[0],'GPU' if GPU else 'CPU')
    # voice_en.main은 글 목록을 앞에서부터 만든다. 다른 곳에서 끝난 편은 만들기 바로 앞에서 거른다.
    class Docs(dict):
        def __iter__(s):
            for k in K:
                if time.time()>end:return
                if os.path.exists(f'{OUT}/{k}.json') or k in skips():continue
                log('편 시작',k);yield k
                if os.path.exists(f'{OUT}/{k}.json'):j=json.load(open(f'{OUT}/{k}.json'));log('편 끝',k,round(j['d']),'초, 못 고친 것',sum(not c['ok'] for c in j['c']))
    load=json.load;p=WORK+'/en.json';os.makedirs(WORK,exist_ok=True);json.dump({},open(p,'w'));json.load=lambda f,*a,**k:Docs(D) if getattr(f,'name','')==p else load(f,*a,**k)
    os.environ['LIMIT']=str(max(60,end-time.time()));os.environ.setdefault('BATCH','24');sys.argv=['x',p,VP,OUT];os.environ.setdefault('RAW',WORK+'/raw');E.main();log('끝',sum(f.startswith('o-') and f.endswith('.json') for f in os.listdir(OUT)),'편')
if __name__=='__main__':main()
