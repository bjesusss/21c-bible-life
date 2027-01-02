"""모달 GPU 한 대가 영어 문단을 읽힌다. 대기열 뒤쪽에서 가져와 깃허브와 겹치지 않는다. 덩이 나누기, 목소리 자료, 검사 잣대, 잇기는 voice_en.py와 같다.
환경: CODE 대기열 번호, CHARS 한 번에 맡을 글자 수, END 마쳐야 할 때(유닉스 초), ONCE 한 번만"""
import os,sys,json,time,base64,io,tarfile,hashlib,subprocess,uuid,statistics as st,urllib.request as U
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
def pitch(x):
    import librosa,numpy as np
    f,o,_=librosa.pyin(x,fmin=60,fmax=350,sr=16000,frame_length=1024);f=f[o];return float(np.median(f)) if len(f)>10 else 0.
def main():
    M=os.environ['MODELS'];W='/tmp/job';K=W+'/lock';C0=900000;ME='modal-'+uuid.uuid4().hex[:6];END=float(os.environ['END']);T0=time.time();os.makedirs(K,mode=0o700,exist_ok=True)
    say=lambda *a:print(time.strftime('%H:%M:%S',time.gmtime(time.time()+32400)),ME,*a,flush=True)
    def call(p,**b):
        for t in range(8):
            try:return json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev'+p,json.dumps({'code':os.environ['CODE'],'who':ME,**b}).encode(),{'content-type':'application/json','user-agent':'noeul-modal'}),timeout=120))
            except Exception:
                if t==7:raise
                time.sleep(min(60,3*2**t))
    def ssl(b,*d):return subprocess.run(['openssl','enc',*d,'-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+K+'/key'],input=b,stdout=subprocess.PIPE,check=True).stdout
    with open(os.open(K+'/key',os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(call('/gkey',c=open(H+'/key.rsa').read().strip())['key'])
    op=lambda p:ssl(open(p,'rb').read(),'-d');open(K+'/v.tar','wb').write(op(H+'/v.enc'));subprocess.run(['tar','xf',K+'/v.tar','-C',K],check=True)
    import numpy as np,torch,librosa,soundfile as sf,onnxruntime as ort,voice_en as E
    from torchaudio.compliance.kaldi import fbank
    from transformers import pipeline
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    kt=torch.bfloat16;v=torch.load(K+'/v6.pt',weights_only=True);R=v.pop('check').numpy();v['ref_spk_embedding']=v['ref_spk_embedding'].to(kt);P=VoiceClonePromptItem(**v)
    m=Qwen3TTSModel.from_pretrained(M+'/qwen',device_map='cuda:0',dtype=kt);p=pipeline('automatic-speech-recognition',model='openai/whisper-large-v3-turbo',torch_dtype=torch.float16,device=0)
    e=ort.InferenceSession(M+'/spk.onnx',providers=['CPUExecutionProvider']);pool=ProcessPoolExecutor(3,mp_context=mp.get_context('spawn'));say('준비',round(time.time()-T0),'초')
    def spk(x):
        f=fbank(torch.as_tensor(x)[None],num_mel_bins=80,sample_frequency=16000,dither=0,snip_edges=False,high_freq=-400,window_type='povey');z=e.run(None,{'x':(f-f.mean(0))[None].numpy()})[0][0];return z/np.linalg.norm(z)
    def ears(ys):
        X=[librosa.resample(y,orig_sr=E.SR,target_sr=16000).astype('f') for y in ys];hz=pool.map(pitch,X);S=[];w=[]
        for i,x in enumerate(X):
            for a in range(0,len(x),28*16000):
                if len(x[a:a+28*16000])>=3200:S.append({'raw':x[a:a+28*16000],'sampling_rate':16000});w.append(i)
        h=['']*len(ys)
        for i,r in zip(w,p(S,batch_size=16,generate_kwargs={'language':'english','task':'transcribe'}) if S else []):h[i]+=' '+r['text'].strip()
        V=[spk(x) if len(x)>8000 else R*0 for x in X];return list(zip([x.strip() for x in h],V,hz))
    class Done(Exception):pass
    def read(D):
        raw=W+'/raw';O=W+'/out';os.makedirs(raw,exist_ok=True);os.makedirs(O,exist_ok=True);T=[];best={};heard={};t0=time.time();made=0;beat=t0
        for i in D:T+=[(i,j,c) for j,c in enumerate(E.prep(D[i]))]
        todo=list(range(len(T)))
        for go in range(6):
            todo.sort(key=lambda q:len(T[q][2]['t']));bad=[];tp=(.85,.85,.75,.85,.75,.7)[go]
            for a in range(0,len(todo),16):
                if time.time()>END-60:raise Done()
                q=todo[a:a+16];k=len(q);t=[T[x][2]['t'] for x in q];torch.manual_seed(go*1000+int(hashlib.md5(('m'+str(t)).encode()).hexdigest()[:6],16)%900)
                with torch.inference_mode():w,_=m.generate_voice_clone(text=t,language=['English']*k,voice_clone_prompt=[P]*k,max_new_tokens=int(max(len(x.split()) for x in t)*12.5*.62)+60,temperature=tp,subtalker_temperature=tp)
                w=[np.asarray(y,'f') for y in w]
                for x,y,(h,z,hz) in zip(q,w,ears(w)):   # 재는 것과 기준은 voice_en.py와 같다
                    sec=len(y)/E.SR;made+=sec;c=T[x][2];d,r,g=E.diff(c['t'],h);wpm=len(c['t'].split())/max(sec,.1)*60;f=float(R@z);cut=float(np.sqrt((y[-1200:]**2).mean())/(np.sqrt((y**2).mean())+1e-9));same=x in heard and d==heard[x];heard[x]=d
                    ok=[(r<=.05 and g<3) or same and g<4 and r<.2,120<=wpm<=285,76<=hz<=130,f>=.6,cut<.3];tone=(f>=.775)+(92.5<=hz<=103.5)   # 토막마다 완성본의 범위에 드는 것을 먼저 고른다
                    s=dict(ok=all(ok),sc=round(sum(ok)*2-min(r,1)*6-g*.5-abs(np.log2(max(hz,50)/98)),2),d=round(sec,2),wpm=round(wpm),hz=round(hz),f=round(f,2),cut=round(cut,2),D=d,go=go,gpu=1);sc=(s['ok'],tone,s['sc'])
                    if x not in best or sc>best[x][0]:best[x]=(sc,s,y)
                    if not best[x][0][0] or best[x][0][1]<2 and go<2:bad.append(x)
                if time.time()-beat>200:beat=time.time();call('/gfail',beat=1)
            say(f'{go+1}번째',len(T),'토막, 다시',len(bad),f'{made:.0f}초를 {time.time()-t0:.0f}초에');todo=bad
            if not todo:break
        for x,(sc,s,y) in best.items():
            f=raw+'/'+hashlib.md5((T[x][0]+str(T[x][1])+T[x][2]['t']).encode()).hexdigest();sf.write(f+'.flac',y,E.SR);json.dump(s,open(f+'.json','w'))
        json.dump(D,open(W+'/in.json','w'));a,b,c=sys.argv,E.Ear,Qwen3TTSModel.from_pretrained;os.environ['RAW']=raw   # 잇기는 voice_en.py가 한다(모델은 부르지 않는다)
        sys.argv=['x',W+'/in.json',K+'/v6.pt',O];E.Ear=lambda:None;Qwen3TTSModel.from_pretrained=classmethod(lambda *a,**k:None)
        try:
            for _ in D:
                try:E.main();break
                except ZeroDivisionError:pass   # 한 편을 다 쓴 뒤 배속을 찍다가 0으로 나눈 것. 쓴 편은 건너뛰고 이어 간다
        finally:sys.argv,E.Ear=a,b;Qwen3TTSModel.from_pretrained=c
        for i in D:
            j=json.load(open(f'{O}/{i}.json'));q=j['c'];n=sum(not c['ok'] for c in q);f=st.median(c['f'] for c in q);hz=st.median(c['hz'] for c in q);s=io.BytesIO()
            with tarfile.open(fileobj=s,mode='w') as t:
                for x in('.flac','.json'):t.add(f'{O}/{i}{x}',i+x)
            z=ssl(s.getvalue());z=hashlib.sha256(z).digest()+z;N=-(-len(z)//C0)
            for a in range(N):call('/gput',id=i,i=a,n=N,b=base64.b64encode(z[a*C0:a*C0+C0]).decode())
            flag=int(n>0 or f<.775 or not 92.5<=hz<=103.5);call('/gdone',list=[dict(id=i,sec=j['d'],flag=flag,note=f'모달 걸린 토막 {n}' if flag else '모달')])
        say('보냄',len(D),'일',f'{time.time()-t0:.0f}초에','닮음',round(st.median(b[1]['f'] for b in best.values()),3),'높이',st.median(b[1]['hz'] for b in best.values()),'빠르기',st.median(b[1]['wpm'] for b in best.values()),'못 고친 토막',sum(not b[0][0] for b in best.values()))
    while time.time()<END-240:
        r=call('/gtake',n=int(os.environ['CHARS']),en=1,lease=1080);L=r.get('jobs',[])
        if not L:say('남은 일이 없습니다',r.get('why',''));break
        say('맡음',len(L))
        try:read({i:json.loads(op(f'{H}/d/{i}.enc'))['t'] for i in L})
        except Done:call('/gfail',note='시간이 다 됨');say('시간이 다 되어 돌려줌');break
        except Exception:call('/gfail',note='모달 오류');raise
        if os.environ.get('ONCE'):break
    say(f'마침 {(time.time()-T0)/60:.1f}분');pool.shutdown()
if __name__=='__main__':main()
