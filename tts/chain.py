"""녹음을 이어 가는 도구. chain.py claim | serve
claim: 앞 차례가 끝난 몫을 하나 맡고, 이미 된 글을 뺀 나머지를 /tmp/in/d.json 에 쓴다
serve: 녹음하는 동안, 새로 켜진 컴퓨터의 자물쇠로 열쇠를 잠가 넘긴다"""
import sys,os,json,time,base64,random,subprocess,urllib.request,urllib.error,io,zipfile
API='https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY'];RUN=os.environ['GITHUB_RUN_ID'];K=os.environ['K'];BR=os.environ['GITHUB_REF_NAME'];KEY='/tmp/lock/key'
PREV=open('tts/chain.txt').read().split()   # 앞서 돌린 실행 번호. 마지막 것이 지금 도는 1차
class NoAuth(urllib.request.HTTPRedirectHandler):
    def redirect_request(s,req,fp,code,msg,h,new):
        r=super().redirect_request(req,fp,code,msg,h,new)
        if r:r.headers.pop('Authorization',None);r.unredirected_hdrs.pop('Authorization',None)
        return r
OP=urllib.request.build_opener(NoAuth)
def call(path,data=None,method=None,file=None):
    q=urllib.request.Request(API+path,data=json.dumps(data).encode() if data else None,method=method,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
    for t in range(6):
        try:
            with OP.open(q,timeout=300) as r:
                if file:
                    with open(file,'wb') as f:
                        while b:=r.read(1<<20):f.write(b)
                    return
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in(404,409,422) or t==5:raise
        except Exception:
            if t==5:raise
        time.sleep(10+20*t)
def pages(path,key):
    out=[]
    for p in range(1,8):
        a=json.loads(call(f'{path}?per_page=100&page={p}'))[key];out+=a
        if len(a)<100:break
    return out
def put(path,text,msg):
    """새 파일 만들기. 이미 있으면 False"""
    for t in range(12):
        try:call(f'/contents/{path}',{'message':msg,'branch':BR,'content':base64.b64encode(text.encode()).decode()},'PUT');return True
        except urllib.error.HTTPError as e:
            if e.code==422:return False
            if e.code!=409:raise
        time.sleep(random.uniform(1,8))
    return False
def names(path):
    try:return {x['name'] for x in json.loads(call(f'/contents/{path}?ref={BR}'))}
    except urllib.error.HTTPError as e:
        if e.code==404:return set()
        raise
def claim():
    shards=json.load(open('/tmp/in/b.json'))['shards'];end=time.time()+3000
    while time.time()<end:
        time.sleep(random.uniform(0,15));C=names(f'tts/claims/{RUN}');live={}
        for r in PREV[-1:]+[RUN]:live[r]={j['name'] for j in pages(f'/actions/runs/{r}/jobs','jobs') if j['status']!='completed'}
        free=[];wait=0
        for n in range(len(shards)):
            mine=sorted((c.split('_') for c in C if c.split('_')[0]==str(n)),key=lambda c:int(c[1]))   # 몫_차례_컴퓨터 또는 몫_끝
            if any(c[2]=='end' for c in mine):continue
            busy=f'voice ({mine[-1][2]})' in live[RUN] if mine else bool(PREV) and f'voice ({n})' in live[PREV[-1]]
            if busy:wait+=1
            else:free.append((len(mine)+1,n))
        for r,n in sorted(free):
            # 같은 차례를 둘이 맡지 못하게, 차례 파일은 하나만 만들 수 있다
            if not put(f'tts/turns/{RUN}/{n}_{r}',K,'녹음 차례'):continue
            done=have(n);left={k:v for k,v in shards[n].items() if k not in done}
            put(f'tts/claims/{RUN}/{n}_{r}_{K if left else "end"}','1','녹음 차례')
            if not left:print(n,'번 몫은 끝',flush=True);continue
            json.dump(left,open('/tmp/in/d.json','w'));open('/tmp/in/who','w').write(f'{n}-{r}');print(f'{n}번 몫 {r}차, 남은 글 {len(left)}/{len(shards[n])}',flush=True);return
        if not free and not wait:break
        time.sleep(60)
    print('맡을 몫이 없음')
def have(n):
    z='/tmp/in/prev.zip'
    done=set(open('tts/skip.txt').read().split()) if os.path.exists('tts/skip.txt') else set()   # 다른 곳(Colab)에서 끝난 글
    done-=set(open('tts/mine.txt').read().split()) if os.path.exists('tts/mine.txt') else set()   # 여기서만 만들기로 한 글
    for r in PREV+[RUN]:
        for a in pages(f'/actions/runs/{r}/artifacts','artifacts'):
            m=a['name']
            if not(m==f'v-{r}-{n}' or m.startswith(f'v-{r}-{n}-')) or a['expired']:continue
            call(f'/actions/artifacts/{a["id"]}/zip',file=z)
            t=subprocess.run(f'unzip -p {z} out.enc | openssl enc -d -aes-256-cbc -pbkdf2 -iter 300000 -pass file:{KEY} | tar tf -',shell=True,capture_output=True,text=True).stdout.split();os.remove(z)
            done|={os.path.basename(x)[:-5] for x in t if x.endswith('.json')}
    return done
def serve():
    seen=set()
    while True:
        try:
            for a in pages(f'/actions/runs/{RUN}/artifacts','artifacts'):
                k=a['name'].split('-')[-1]
                if not a['name'].startswith(f'pub-{RUN}-') or k in seen:continue
                if not seen:seen|={x.split('-')[-1] for x in names('tts/keys') if x.startswith(RUN+'-')}
                if k in seen:continue
                z=zipfile.ZipFile(io.BytesIO(call(f'/actions/artifacts/{a["id"]}/zip')));open('/tmp/lock/o.pem','wb').write(z.read(z.namelist()[0]))
                e=subprocess.run(f'openssl pkeyutl -encrypt -pubin -inkey /tmp/lock/o.pem -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 -in {KEY}',shell=True,capture_output=True,check=True).stdout
                put(f'tts/keys/{RUN}-{k}',base64.b64encode(e).decode(),'녹음 자물쇠');seen.add(k)
        except Exception as e:print('serve',type(e).__name__,file=sys.stderr)
        time.sleep(random.uniform(120,240))
{'claim':claim,'serve':serve}[sys.argv[1]]()
