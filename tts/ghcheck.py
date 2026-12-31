"""보관해 둔 녹음(잠긴 파일)을 나누어 받아 전수조사한다. ghcheck.py 몫 전체"""
import os,sys,json,base64,subprocess,urllib.request,urllib.error,glob,time
n,N=int(sys.argv[1]),int(sys.argv[2]);W='/tmp/k';API='https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY'];H={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'}
class R(urllib.request.HTTPRedirectHandler):
    def redirect_request(s,req,fp,code,msg,h,new):
        r=super().redirect_request(req,fp,code,msg,h,new)
        if r:r.headers.pop('Authorization',None)
        return r
op=urllib.request.build_opener(R)
def get(u,f=None):
    for t in range(5):
        try:
            with op.open(urllib.request.Request(u,headers=H),timeout=300) as r:
                if not f:return json.load(r)
                with open(f,'wb') as o:
                    while b:=r.read(1<<20):o.write(b)
                return
        except Exception:
            if t==4:raise
            time.sleep(10+10*t)
b=json.load(open('/tmp/chk.json'));open(W+'/prompt.pt','wb').write(base64.b64decode(b['voice']));json.dump(b['docs'],open(W+'/docs2.json','w'));A=[]
done=set();SITE=b.get('site')   # 이미 앱에 공개된 녹음은 앱 주소에서 바로 받아 잰다
if not SITE:
    for r in open('tts/check.txt').read().split():
        for p in range(1,5):
            x=get(f'{API}/actions/runs/{r}/artifacts?per_page=100&page={p}')['artifacts'];A+=[a for a in x if a['name'].startswith('v-') and not a['expired']]
            if len(x)<100:break
    A.sort(key=lambda a:-a['size_in_bytes']);done=set(b.get('done',[]));os.makedirs('/tmp/x',exist_ok=True)
    for a in A[n::N]:
        get(f'{API}/actions/artifacts/{a["id"]}/zip','/tmp/z.zip');subprocess.run('unzip -p /tmp/z.zip out.enc | openssl enc -d -aes-256-cbc -pbkdf2 -iter 300000 -pass file:/tmp/lock/key | tar xf - -C /tmp/x',shell=True,capture_output=True);os.remove('/tmp/z.zip')
K=[]
if SITE:
    g=lambda k:k if k.endswith('f') else k+'2';o=sorted(SITE,key=lambda k:-b['dur'][g(k)])
    for i,k in enumerate(o):
        if (i%(2*N) if i%(2*N)<N else 2*N-1-i%(2*N))!=n:continue
        for t in range(4):
            if not subprocess.run(['ffmpeg','-v','error','-y','-i',f'https://21c-bible-life.pages.dev/voice/{k}/i.m3u8','-ac','1','-ar','48000','-sample_fmt','s16',f'{W}/got/{g(k)}.flac'],stdin=subprocess.DEVNULL).returncode:break
            time.sleep(10)
        else:continue
        import soundfile as sf
        if abs(sf.info(f'{W}/got/{g(k)}.flac').duration-b['dur'][g(k)])<.3:K.append(g(k))
for f in sorted(glob.glob('/tmp/x/**/*.json',recursive=True)):
    k=os.path.basename(f)[:-5]
    if k in b['dur'] and k not in done and k not in K and abs(json.load(open(f))['d']-b['dur'][k])<.02:
        K.append(k)
        for e in('.json','.flac'):os.replace(f[:-5]+e,W+'/got/'+k+e)
print('맡은 글',len(K),flush=True);E={**os.environ,'DST':'/tmp/res/audit'};P=[subprocess.Popen(['python','-W','ignore',W+'/audit.py',*K[i::2]],env=E,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for i in(0,1) if K[i::2]]
[p.wait() for p in P]
for t in range(2):   # 둘이 함께 켜지다 하나가 멈추는 일이 있어, 빠진 글은 혼자 다시 잰다
    L=[k for k in K if not os.path.exists(f'/tmp/res/audit/{k}.json')]
    if L:print('다시 재는 글',len(L),flush=True);subprocess.run(['python','-W','ignore',W+'/audit.py',*L],env=E,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if K:subprocess.run(['python','-W','ignore',W+'/second.py',*K],env=E,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
print('잰 글',len(glob.glob('/tmp/res/audit/*.json')),'다시 들은 글',len(glob.glob('/tmp/res/audit2/*.json')),flush=True)
