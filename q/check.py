"""집 컴퓨터에서 완성된 편을 내려받아 문단마다 다시 듣고, 빠지거나 다르게 읽은 말을 찾는다. 녹음은 하지 않고 고치지도 않는다.
check.py 작업폴더. 결과는 작업폴더/검사/결과.json. ONE=편 이름이면 그 편만 한다. 모두 끝날 때까지 10분마다 새로 나온 편을 이어서 본다"""
import os,sys,json,time,subprocess,re,difflib,shutil,tarfile,glob,urllib.request as U
H=os.path.dirname(os.path.abspath(__file__));W=os.path.abspath(sys.argv[1]);C=W+'/검사';T=C+'/임시';K=W+'/lock/key';M=W+'/models';Q='https://noeul-queue.jesuswaymaker.workers.dev';G='https://github.com/bjesusss/21c-bible-life/releases/download/audio/'
os.makedirs(C,exist_ok=True);RES=C+'/결과.json';R=json.load(open(RES)) if os.path.exists(RES) else {}
say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),*a,flush=True)
def dec(i,o):subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+K,'-in',i,'-out',o],check=True)
import numpy as np,soundfile as sf,librosa,sherpa_onnx as so
E={}
def ear(l,x):
    if l not in E:
        d=M+'/sherpa-onnx-whisper-turbo/turbo-';E[l]=so.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',language=l,task='transcribe',num_threads=2)
    h=''
    for a in range(0,len(x),28*16000):
        z=x[a:a+28*16000]
        if len(z)<3200:continue
        s=E[l].create_stream();s.accept_waveform(16000,z);E[l].decode_stream(s);h+=' '+s.result.text
    return h.strip()
def words(t,l):
    t=t.lower().replace('’',"'")
    return re.findall(r"[a-z0-9']+",t) if l=='en' else list(re.sub(r'[^가-힣a-z0-9]','',t))
def one(i):
    n=i[:-2]+'-s' if i.endswith('-n') else i;shutil.rmtree(T,ignore_errors=True);os.makedirs(T)
    subprocess.run(['curl','-fsSL','--retry','3','-o',T+'/a.enc',G+n+'.enc'],check=True);dec(T+'/a.enc',T+'/a.tar');os.makedirs(T+'/o')
    with tarfile.open(T+'/a.tar') as z:
        for m in z.getmembers():
            if m.isfile() and m.name.endswith(('.flac','.json')):
                with z.extractfile(m) as s,open(T+'/o/'+os.path.basename(m.name),'wb') as d:shutil.copyfileobj(s,d)
    fl=glob.glob(T+'/o/*.flac')[0];j=json.load(open(fl[:-5]+'.json'));dec(f'{H}/d/{i}.enc',T+'/d.json');D=json.load(open(T+'/d.json'));l='en' if D.get('eng')=='en' else 'ko'
    X=[t[1] if isinstance(t,list) else t for t in D['t']];S=j['s'];P=sorted((int(a),b) for a,b in S.items()) if isinstance(S,dict) else list(enumerate(S))
    y,sr=sf.read(fl,dtype='float32');x=librosa.resample(y,orig_sr=sr,target_sr=16000);bad=[];t0=time.time()
    for q,(k,a) in enumerate(P):
        b=P[q+1][1] if q+1<len(P) else j['d'];w=words(X[k],l);z=x[int(max(0,a-.1)*16000):int(b*16000)]
        if len(w)<2:continue
        h=ear(l,np.pad(z,(2000,4000)));v=words(h,l);f=difflib.SequenceMatcher(None,w,v,autojunk=False);r=f.ratio();lost=max([e-s for o,s,e,_,_ in f.get_opcodes() if o=='delete']+[0])
        if r<(.85 if l=='en' else .88) or lost>=(3 if l=='en' else 6):bad.append({'문단':k+1,'같음':round(r,2),'이어서빠진말':lost,'글':X[k][:400],'들린말':h[:400],'시각':round(a,1)})
    R[i]={'문단수':len(P),'확인할곳':bad};json.dump(R,open(RES+'.tmp','w'),ensure_ascii=False,indent=1);os.replace(RES+'.tmp',RES)
    say('검사',i,f'{len(P)}문단, 확인할 곳 {len(bad)}, {time.time()-t0:.0f}초')
miss={}
while True:
    q=json.load(U.urlopen(U.Request(Q+'/done.json',headers={'user-agent':'noeul-home'}),timeout=60));L=[x['id'] for x in q['done'] if x['id'] not in R]
    if os.environ.get('ONE'):L=[os.environ['ONE']]
    for i in L:
        try:one(i)
        except subprocess.CalledProcessError:miss[i]=1   # 아직 보관함에 올라오지 않은 편
        except Exception as e:say('못 함',i,type(e).__name__,str(e)[:150])
    if os.environ.get('ONE') or q['left']==0 and not [i for i in L if i not in R]:break
    time.sleep(600)
say('끝',len(R),'편, 확인할 곳이 있는 편',sum(bool(r['확인할곳']) for r in R.values()))
