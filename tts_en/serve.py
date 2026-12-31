"""녹음하는 동안, 새로 켜진 컴퓨터의 자물쇠로 열쇠를 잠가 넘긴다 (한국어 녹음의 tts/chain.py에서 가져옴)"""
import sys,os,json,time,base64,random,subprocess,urllib.request,urllib.error,io,zipfile
API='https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY'];RUN=os.environ['GITHUB_RUN_ID'];BR=os.environ['GITHUB_REF_NAME'];KEY='/tmp/lock/key'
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
def serve():
    seen=set()
    while True:
        try:
            for a in pages(f'/actions/runs/{RUN}/artifacts','artifacts'):
                k=a['name'].split('-')[-1]
                if not a['name'].startswith(f'pub-{RUN}-') or k in seen:continue
                if not seen:seen|={x.split('-')[-1] for x in names('tts_en/keys') if x.startswith(RUN+'-')}
                if k in seen:continue
                z=zipfile.ZipFile(io.BytesIO(call(f'/actions/artifacts/{a["id"]}/zip')));open('/tmp/lock/o.pem','wb').write(z.read(z.namelist()[0]))
                e=subprocess.run(f'openssl pkeyutl -encrypt -pubin -inkey /tmp/lock/o.pem -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 -in {KEY}',shell=True,capture_output=True,check=True).stdout
                put(f'tts_en/keys/{RUN}-{k}',base64.b64encode(e).decode(),'녹음 자물쇠');seen.add(k)
        except Exception as e:print('serve',type(e).__name__,file=sys.stderr)
        time.sleep(random.uniform(120,240))
if __name__=="__main__":serve()
