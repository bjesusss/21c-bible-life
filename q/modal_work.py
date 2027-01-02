"""모달 GPU 한 대가 하는 일. 대기열에서 편을 가져와(겹치지 않음) gpu.py로 만들고, 끝난 편은 바로 잠가서 보낸다.
환경: CODE 대기열 번호, CHARS 한 번에 맡을 글자 수, END 마쳐야 할 때(유닉스 초), TEST 대기열 밖에서 만들 편(쉼표)"""
import os,sys,json,time,base64,io,tarfile,hashlib,subprocess,threading,uuid,statistics as st,urllib.request as U
H=os.path.dirname(os.path.abspath(__file__));M=os.environ['MODELS'];W='/tmp/job';K=W+'/lock';C=900000;ME='modal-'+uuid.uuid4().hex[:6];END=float(os.environ['END']);T0=time.time()
os.makedirs(K,mode=0o700,exist_ok=True);say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),ME,*a,flush=True)
def call(p,**b):
    for t in range(8):
        try:return json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev'+p,json.dumps({'code':os.environ['CODE'],'who':ME,**b}).encode(),{'content-type':'application/json','user-agent':'noeul-modal'}),timeout=120))
        except Exception:
            if t==7:raise
            time.sleep(min(60,3*2**t))
def ssl(b,*d):return subprocess.run(['openssl','enc',*d,'-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+K+'/key'],input=b,stdout=subprocess.PIPE,check=True).stdout
k=call('/gkey',c=open(H+'/key.rsa').read().strip())
with open(os.open(K+'/key',os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(k['key'])
op=lambda p:ssl(open(p,'rb').read(),'-d')
open(K+'/mean.npy','wb').write(op(H+'/mean.enc'));open(K+'/v.tar','wb').write(op(H+'/v.enc'));subprocess.run(['tar','xf',K+'/v.tar','-C',K],check=True)
def takes(i,o):
    """여러 번 읽힌 소리를 모두 한 파일로 잇는다. json의 takes에 자리와 잰 값"""
    import numpy as np,soundfile as sf,glob
    L=[];Y=[];p=0
    for f in sorted(glob.glob(W+'/gw/takes/*.npz')):
        z=np.load(f);k=os.path.basename(f).split('-')[0]
        if k not in KEYS.get(i,()):continue
        y=z['y'];L.append(dict(json.loads(str(z['m'])),a=p,b=p+len(y)));Y.append(y);p+=len(y)
    if Y:
        os.makedirs(o,exist_ok=True);sf.write(f'{o}/{i}.flac',np.concatenate(Y),24000);j=json.load(open(f'{o}/{i}.json')) if os.path.exists(f'{o}/{i}.json') else dict(s=[0],weak=[],voice=[0]);j['d']=p/24000;j['takes']=L;json.dump(j,open(f'{o}/{i}.json','w'),ensure_ascii=False)
KEYS={}
def send(i,o):
    if i[:2]=='zt':takes(i,o)
    j=json.load(open(f'{o}/{i}.json'));subprocess.run(['ffmpeg','-y','-v','error','-i',f'{o}/{i}.flac','-ar','48000','-ac','1','-c:a','aac','-b:a','96k','-movflags','+faststart',f'{o}/{i}.m4a'],check=True)
    s=io.BytesIO()
    with tarfile.open(fileobj=s,mode='w') as t:
        for x in('.flac','.json','.m4a'):t.add(f'{o}/{i}{x}',i+x)
    e=ssl(s.getvalue());e=hashlib.sha256(e).digest()+e;n=-(-len(e)//C)
    for a in range(n):call('/gput',id=i,i=a,n=n,b=base64.b64encode(e[a*C:a*C+C]).decode())
    v=st.median(j['voice']);bad=sorted({w[0]+1 for w in j['weak']});return j['d'],v,bad
def work(ids,real):
    D={i:json.loads(op(f'{H}/d/{i}.enc'))['t'] for i in ids};O=W+'/out';os.makedirs(O,exist_ok=True);left=set(ids);sec=0;t0=time.time()
    ZT=ids[0][:2]=='zt'
    if ZT:
        sys.path.insert(0,H);import voice as V
        for i in ids:KEYS[i]={hashlib.md5(' '.join(t for _,t in g).encode()).hexdigest() for g in V.pieces(D[i],lim=260)}
    for go in range(3):
        if not left or time.time()>END-240:break
        json.dump({'env':{},'shards':[{i:D[i] for i in ids if i in left}]},open(W+'/b.json','w'),ensure_ascii=False)
        p=subprocess.Popen([sys.executable,'-W','ignore',H+'/gpu.py',W+'/b.json',K+'/v1.pt',O],env={**os.environ,'WORK':W+'/gw','THREADS':'2','DRY':'0','PICK':'2',**({'STORY':'1'} if all(i[:2] in('sb','zr','zt') for i in ids) else {}),**({'HARD':'48'} if all(i[:2]=='zr' for i in ids) else {}),**({'TAKES':os.environ.get('TAKES','16'),'LIMC':'260'} if ZT else {}),'MEAN':K+'/mean.npy','SOFT':str(max(60,END-time.time()-420)),'PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True'},stdout=subprocess.DEVNULL,stderr=open(W+'/err','w'));last=time.time()+180;n=0;beat=0
        while True:
            e=p.poll()
            for i in sorted(left):
                f=f'{O}/{i}.json'
                if os.path.exists(f) and(e is not None or time.time()-os.path.getmtime(f)>3):
                    d,v,bad=send(i,O);left.discard(i);sec+=d;last=time.time()
                    if i in real:call('/gdone',list=[dict(id=i,sec=d,flag=int(bool(bad) or v<.87),note=('문단 '+','.join(map(str,bad))+' ' if bad else '')+'모달')])
                    say('완성',i,f'소리 {d:.0f}초, 닮음 {v:.3f}',f'걸린 문단 {bad}' if bad else '',f'모두 {sec/60:.0f}분을 {(time.time()-t0)/60:.1f}분에')
            if e is not None or time.time()>END-(150 if ZT else 0):break
            time.sleep(4);n+=1
            for f in(O+'/progress0.txt',W+'/gw/raw'):
                if os.path.exists(f):last=max(last,os.path.getmtime(f))
            if time.time()-beat>240 and real:beat=time.time();call('/gfail',beat=1)
            if time.time()-last>600:say('10분 동안 나아가지 않아 다시 켬');break
            if n%15==0 and os.path.exists(O+'/progress0.txt'):say(open(O+'/progress0.txt').read().strip().split('\n')[-1][15:])
        p.kill();p.wait();subprocess.run(['pkill','-9','-f','q/gpu.py'])
        if left and time.time()<END-240:say('다시 켬',len(left),open(W+'/err').read()[-500:])
    if ZT:   # 시간이 다 되면 그때까지 읽힌 것이라도 보낸다
        for i in sorted(left):
            try:send(i,O);left.discard(i);say('여기까지',i)
            except Exception as e:say('못 보냄',i,type(e).__name__)
    if left and real:call('/gfail',note='모달에서 못 마침')
    return not left
test=[i for i in os.environ.get('TEST','').split(',') if i];N=int(os.environ['CHARS'])
while time.time()<END-900:
    real=[];r={}
    for t in range(12 if N else 0):   # 여러 대가 같은 때 가져가면 빈손이 될 수 있어 다시 묻는다
        r=call('/gtake',n=N,lease=1080,pre=[x for x in os.environ.get('PRE','').split(',') if x]);real=r.get('jobs',[])
        if real or 'why' in r:break
        time.sleep(1+int(ME[-2:],16)/40)
    if not real and not test:say('남은 일이 없습니다');break
    say('맡음',test+real);ok=True;A=test+real;test=[]
    for g in([i for i in A if i[:2]=='zt'],[i for i in A if i[:2]=='zr'],[i for i in A if i[:2]=='sb'],[i for i in A if i[:2] not in('zt','zr','sb')]):   # 이야기와 강의는 고르는 규칙이 달라 따로 만든다
        if g:ok=work(g,set(real)&set(g)) and ok
    if not ok or os.environ.get('ONCE'):break
say(f'마침. 모두 {(time.time()-T0)/60:.1f}분')
