"""깃허브가 Claude 없이 하는 녹음 검사. 끝난 편을 받아 다른 받아쓰기로 한 번 더 듣고, 글과 같은지, 빠르기, 쉼을 잰다. 고치거나 녹음하지 않는다.
통과한 편과 걸린 편의 이름과 숫자만 /tmp/vet/통과목록.json에 적는다(글과 소리는 적지 않는다). vet.py 실행번호[,실행번호]"""
import os,sys,re,json,time,subprocess,zipfile,io,tarfile,glob
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import numpy as np,soundfile as sf,librosa,sherpa_onnx as so
M=os.environ.get('MODELS','/tmp/models');RULE=dict(wpm=(118,290),mid=(188,232),gap=1.3,lost=3,diff=.2)
_r=None
def hear(x):
    global _r
    if not _r:
        d=M+'/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/';_r=so.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',joiner=d+'joiner.int8.onnx',tokens=d+'tokens.txt',num_threads=int(os.environ.get("VT","4")),model_type='nemo_transducer')
    s=_r.create_stream();s.accept_waveform(16000,np.pad(x,(4000,8000)));_r.decode_stream(s);return s.result.text
def vet(fl,j,doc=None):
    """걸린 까닭 목록과 잰 숫자"""
    from voice_en import diff
    from prep_en import prep
    y,sr=sf.read(fl,dtype='float32');x=librosa.resample(y,orig_sr=sr,target_sr=16000);bad=[];w=[];G=[];n=160
    if doc is not None and [c['t'] for c in prep(doc)]!=[c['t'] for c in j['c']]:bad.append('글이 지금 글과 다름')
    if abs(len(y)/sr-j['d'])>.5:bad.append('길이가 안 맞음')
    for k,c in enumerate(j['c']):
        z=x[int(c['s']*16000):int((c['s']+c['d'])*16000)];q=len(c['t'].split())
        if len(z)<3000:bad.append(f'{k+1} 소리 없음');continue
        D,r,g=diff(c['t'],hear(z))
        if g>=RULE['lost'] or r>RULE['diff']:h=len(z)//2;r,g=min((r,g),diff(c['t'],hear(z[:h])+' '+hear(z[h:]))[1:])   # 길면 받아쓰기가 말을 건너뛸 때가 있어 둘로 나누어 다시 듣는다
        if q>3 and (g>=RULE['lost'] or r>RULE['diff']):bad.append(f'{k+1} 글과 다름 {r:.2f}/{g}')
        if q>5:
            w.append(c['wpm'])
            if not RULE['wpm'][0]<=c['wpm']<=RULE['wpm'][1]:bad.append(f'{k+1} 빠르기 {c["wpm"]}')
        f=z[:len(z)//n*n].reshape(-1,n);db=20*np.log10(np.sqrt((f**2).mean(1))+1e-6);s=db<np.percentile(db,92)-32;L=np.flatnonzero(~s);a=b=0
        for v in s[L[0]:L[-1]]:a=a+1 if v else 0;b=max(b,a)
        G.append(b/100)
        if b/100>RULE['gap']:bad.append(f'{k+1} 쉼 {b/100:.1f}초')
    m=float(np.median(w)) if w else 0
    if w and not RULE['mid'][0]<=m<=RULE['mid'][1]:bad.append(f'편 빠르기 {m:.0f}')
    return bad,dict(wpm=round(m),gap=max(G or [0]),sec=j['d'])
KEY='/tmp/lock/key'
def keys():
    import urllib.request as U
    k=json.load(U.urlopen(U.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=noeul-queue',headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']}),timeout=60))['value']
    v=json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev/key',json.dumps({'who':'vet','c':open(H+'/key.rsa').read().strip()}).encode(),{'Authorization':'Bearer '+k,'content-type':'application/json','user-agent':'noeul-runner/1'}),timeout=60))['key']
    print('::add-mask::'+v,flush=True);os.makedirs('/tmp/lock',mode=0o700,exist_ok=True)
    with open(os.open(KEY,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(v)
def main():
    R='repos/'+os.environ['GITHUB_REPOSITORY'];runs=sys.argv[1].split(',');O='/tmp/vet';os.makedirs(O,exist_ok=True);os.makedirs('/tmp/vw',exist_ok=True);keys();T=time.time()
    def api(p,raw=False):
        b=subprocess.run(['gh','api',R+p],capture_output=True,check=True).stdout;return b if raw else json.loads(b)
    def arts(r):
        A=[]
        for p in range(1,9):
            a=api(f'/actions/runs/{r}/artifacts?per_page=100&page={p}')['artifacts'];A+=a
            if len(a)<100:break
        return A
    dec=lambda b:subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+KEY],input=b,stdout=subprocess.PIPE,check=True).stdout
    S={'seen':[],'pass':{},'look':{}};me=os.environ['GITHUB_RUN_ID']   # 앞 차례가 남긴 목록을 이어받는다
    old=[a for a in arts(me) if a['name'].startswith('통과목록')]
    if old:S=json.loads(zipfile.ZipFile(io.BytesIO(api(f'/actions/artifacts/{max(old,key=lambda a:a["created_at"])["id"]}/zip',True))).read('통과목록.json'))
    new=0
    while time.time()-T<1500:
        todo=[a for r in runs for a in arts(r) if a['id'] not in S['seen'] and a['name'].startswith('en-')]
        for a in sorted(todo,key=lambda a:a['created_at']):
            z=zipfile.ZipFile(io.BytesIO(api(f'/actions/artifacts/{a["id"]}/zip',True)))
            for n in z.namelist():
                i=os.path.basename(n)
                if not i.endswith('.enc'):continue
                i=i[:-4].replace('확인필요-','')
                try:
                    t=tarfile.open(fileobj=io.BytesIO(dec(z.read(n))));F={os.path.basename(m.name):t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
                    open('/tmp/vw/a.flac','wb').write(F[i+'.flac']);info=json.loads(F[i+'.info.json']);doc=json.loads(dec(open(f'{H}/d/{i}.enc','rb').read()))['t']
                    bad,s=vet('/tmp/vw/a.flac',json.loads(F[i+'.json']),doc);bad=(['첫 검사 '+info['note']] if info['flag'] else [])+bad
                except Exception as e:bad,s,info=['열지 못함 '+type(e).__name__],{},{}
                v={**s,'like':info.get('like'),'hz':info.get('hz'),'art':a['id']};S['pass'].pop(i,0);S['look'].pop(i,0)
                if bad:S['look'][i]={**v,'why':bad}
                else:S['pass'][i]=v
                new+=1;print('걸림' if bad else '통과',i,v,bad,flush=True)
            S['seen'].append(a['id'])
        live=any(api(f'/actions/runs/{r}')['status']!='completed' for r in runs)
        if not live or new>=40:break
        time.sleep(120)
    json.dump(S,open(O+'/통과목록.json','w'),ensure_ascii=False,indent=1);print('검사',len(S['pass'])+len(S['look']),'통과',len(S['pass']),'걸림',len(S['look']))
    if not live and not todo:open(os.environ['GITHUB_ENV'],'a').write('FIN=1\n')
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f'up={int(new>0)}\n')
if __name__=='__main__':main()
