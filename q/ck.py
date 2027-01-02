"""완성된 영어 낭독을 처음부터 끝까지 받아쓰기로 글과 견준다. 고치지 않는다. 소리와 결과는 잠근 채로만 오가고, 기록에는 편 이름과 걸린 수만 적는다"""
import os,sys,json,time,base64,io,tarfile,hashlib,subprocess,urllib.request as U
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);KEY='/tmp/lock/key';ME=f"ck-{os.environ['GITHUB_RUN_ID']}-{os.environ['N']}"
def call(p,**b):
    for t in range(6):
        try:
            k=json.load(U.urlopen(U.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=noeul-queue',headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']}),timeout=60))['value']
            return json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev'+p,json.dumps({'who':ME,**b}).encode(),{'Authorization':'Bearer '+k,'content-type':'application/json','user-agent':'noeul-runner/1'}),timeout=90))
        except Exception:
            if t==5:raise
            time.sleep(4*2**t)
def ssl(b,*d):return subprocess.run(['openssl','enc',*d,'-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+KEY],input=b,stdout=subprocess.PIPE,check=True).stdout
def main():
    v=call('/key',c=open(H+'/key.rsa').read().strip())['key'];print('::add-mask::'+v,flush=True);os.makedirs('/tmp/lock',mode=0o700,exist_ok=True)
    with open(os.open(KEY,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(v)
    import vet,voice_en as E;h0=vet.hear;HE=[];vet.hear=lambda x:(HE.append(h0(x)),HE[-1])[1];T0=last=time.time();n=0
    while time.time()-T0<5*3600 and time.time()-last<2400:   # 일이 없으면 40분까지 기다린다
        r=call('/cktake')
        if not r.get('id'):time.sleep(25);continue
        i=r['id'];e=b''.join(base64.b64decode(call('/ckget',id='cx-'+i,i=a)['b']) for a in range(r['n']));assert hashlib.sha256(e[32:]).digest()==e[:32];t=tarfile.open(fileobj=io.BytesIO(ssl(e[32:],'-d')));F={m.name:t.extractfile(m).read() for m in t.getmembers()}
        open('/tmp/a.ogg','wb').write(F['a.ogg']);J=json.loads(F['j.json']);t0=time.time();HE.clear()
        try:
            bad,s=vet.vet('/tmp/a.ogg',J,json.loads(F['d.json']));L=[]
            for b in bad:
                q=b.split()[0]
                if q.isdigit():
                    import librosa,soundfile as sf
                    c=J['c'][int(q)-1];R=sf.info('/tmp/a.ogg').samplerate;y,sr=sf.read('/tmp/a.ogg',dtype='float32',start=int(c['s']*R),stop=int((c['s']+c['d'])*R));y=librosa.resample(y,orig_sr=sr,target_sr=16000);x=h0(y);L.append(dict(n=int(q),s=c['s'],d=c['d'],why=b.split(' ',1)[1],t=c['t'],h=x,D=E.diff(c['t'],x)[0]))
                else:L.append(dict(why=b))
        except Exception as x:s,L={},[dict(why='검사 못 함 '+type(x).__name__+' '+str(x)[:150])]
        z=ssl(json.dumps(dict(id=i,ver=r.get('ver'),s=s,bad=L),ensure_ascii=False).encode());call('/ckput',id=i,b=base64.b64encode(z).decode());n+=1;last=time.time();print(i,'걸린 곳',len(L),f'{time.time()-t0:.0f}초',flush=True)
    print('마침',n,'편')
main()
