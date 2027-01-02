"""깃허브 밖의 컴퓨터에서 만든 편을 잠가서 대기열로 보내고(send), 작업 컴퓨터에서 받는다(get).
send.py 작업폴더 send [편 ...] : 완성 폴더의 편을 보냄. 편을 적지 않으면 새 편을 계속 기다림. 보낸 편은 작업폴더/보냄 에 적음. 원본은 지우지 않음
send.py 작업폴더 get 받을폴더 : 다 올라온 편을 받아 풀고, 소리를 열어 본 뒤 대기열의 사본만 지움"""
import os,sys,json,time,base64,io,tarfile,hashlib,subprocess,urllib.request as U
W,M,*A=sys.argv[1:];W=os.path.abspath(W);CODE=open(W+'/번호').read().strip();KEY=W+'/lock/key';C=900000
say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),*a,flush=True)
def call(p,**b):
    for t in range(6):
        try:return json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev'+p,json.dumps({'code':CODE,**b}).encode(),{'content-type':'application/json','user-agent':'noeul-home'}),timeout=120))
        except Exception:
            if t==5:raise
            time.sleep(min(120,5*2**t))
ssl=lambda b,*d:subprocess.run(['openssl','enc',*d,'-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+KEY],input=b,stdout=subprocess.PIPE,check=True).stdout
X=('.flac','.json','.m4a')
def send(i):
    s=io.BytesIO()
    with tarfile.open(fileobj=s,mode='w') as t:
        for x in X:t.add(f'{W}/완성/{i}{x}',i+x)
    e=ssl(s.getvalue());e=hashlib.sha256(e).digest()+e;n=-(-len(e)//C)
    for k in range(n):call('/gput',id=i,i=k,n=n,b=base64.b64encode(e[k*C:k*C+C]).decode())
    open(W+'/보냄','a').write(i+'\n');say('보냄',i,f'{len(e)/1e6:.1f}MB')
if M=='send':
    while True:
        sent=set(open(W+'/보냄').read().split()) if os.path.exists(W+'/보냄') else set()
        # .m4a가 마지막에 놓이므로 그것이 있으면 세 파일이 다 있음
        L=A or sorted(f[:-4] for f in os.listdir(W+'/완성') if f.endswith('.m4a') and not f.startswith('.') and f[:-4] not in sent)
        for i in L:
            try:send(i)
            except Exception as x:say('못 보냄',i,type(x).__name__,str(x)[:100])
        if A:break
        time.sleep(60)
else:
    import soundfile as sf
    O=A[0];os.makedirs(O,exist_ok=True)
    for p in call('/glist')['parts']:
        i=p['id']
        if p['c']!=p['n']:continue
        e=b''.join(base64.b64decode(call('/gget',id=i,i=k)['b']) for k in range(p['n']))
        if hashlib.sha256(e[32:]).digest()!=e[:32]:say('깨짐',i);continue
        with tarfile.open(fileobj=io.BytesIO(ssl(e[32:],'-d'))) as t:
            m=t.getmembers();assert sorted(x.name for x in m)==sorted(i+x for x in X) and all(x.isfile() for x in m)
            for x in m:open(f'{O}/{x.name}','wb').write(t.extractfile(x).read())
        d=sf.info(f'{O}/{i}.flac').duration;json.load(open(f'{O}/{i}.json'));call('/grm',id=i);say('받음',i,f'{d:.0f}초')
