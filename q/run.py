"""목록에서 일을 꺼내 녹음하고, 완성본과 견주는 검사를 하고, 통과하지 못하면 같은 설정으로 다시 만든다.
run.py round : 앞에 올린 것을 끝으로 적고 약 20분어치를 만든다.  run.py end : 마지막으로 올린 것만 적는다."""
import os,sys,re,json,time,subprocess,threading,shutil,glob,hashlib,base64,urllib.request
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);W='/tmp/w';UP='/tmp/up';U='https://noeul-queue.jesuswaymaker.workers.dev';KEY='/tmp/lock/key'
WHO=f"{os.environ['GITHUB_RUN_ID']}-{os.environ['N']}-{os.environ.get('GITHUB_RUN_ATTEMPT','1')}";T0=float(os.environ['T0']);LIM=5*3600+600;TEST=os.environ.get('TEST')=='1'
FAST=any(x in open('/proc/cpuinfo').read() for x in('amx_bf16','avx512_bf16'))
BASE={'en':(.775,92.5,103.5),'v1':(.87,),'v2':(.835,)}   # 완성본의 편마다 가운데값이 모두 이 안에 있다
def call(p,**b):
    for t in range(6):
        try:
            r=urllib.request.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=noeul-queue',headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']});k=json.load(urllib.request.urlopen(r,timeout=60))['value']
            r=urllib.request.Request(U+p,json.dumps({'who':WHO,**b}).encode(),{'Authorization':'Bearer '+k,'content-type':'application/json','user-agent':'noeul-runner/1'});return json.load(urllib.request.urlopen(r,timeout=90))
        except Exception as e:
            if t==5:raise
            print('다시 부름',p,type(e).__name__,getattr(e,'code',''),flush=True);time.sleep(5*2**t)
def ssl(a,i,o,d=False):subprocess.run(['openssl','enc',*(['-d'] if d else []),'-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+KEY,'-in',i,'-out',o],check=True)
def keys():
    if os.path.exists(KEY):return
    os.makedirs('/tmp/lock',mode=0o700,exist_ok=True);k=call('/key',c=open(H+'/key.rsa').read().strip())
    for n,v in(('key',k['key']),('listen',k['listen'])):
        print('::add-mask::'+v);f=os.open('/tmp/lock/'+n,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600);os.write(f,v.encode());os.close(f)
    ssl(0,H+'/mean.enc','/tmp/lock/mean.npy',True);ssl(0,H+'/v.enc','/tmp/lock/v.tar',True);subprocess.run(['tar','xf','/tmp/lock/v.tar','-C','/tmp/lock'],check=True)
LAST=[time.time(),''];STALL=float(os.environ.get('STALL','600'))
def sh(c,env,log):
    """묶음이 하나 끝날 때마다 log에 줄이 생긴다. 10분 동안 새 줄이 없으면 멈춘 것으로 보고 다시 켠다(끝난 묶음은 이어서 쓴다). 두 번 켜도 안 되면 편을 돌려준다"""
    for go in range(3):
        with open(log,'a') as f:p=subprocess.Popen(c,env={**os.environ,**{k:str(v) for k,v in env.items()}},stdout=f,stderr=subprocess.STDOUT)
        z=os.path.getsize(log);LAST[0]=time.time()
        while p.poll() is None:
            time.sleep(3);y=os.path.getsize(log)
            if y!=z:z=y;LAST[0]=time.time()
            elif time.time()-LAST[0]>STALL:p.kill();p.wait();print('10분 동안 나아가지 않아 다시 켬',flush=True);break
        else:return p.returncode
    raise RuntimeError('두 번 다시 켜도 나아가지 않음')
_z=None;HEARD={}
def hear2(doc,j,fl,skip=()):
    """다른 받아쓰기로 문단마다 한 번 더 듣는다. 둘 다 어긋난 문단 번호"""
    global _z;import numpy as np,soundfile as sf,librosa,sherpa_onnx as so;sys.path.insert(0,H);import voice as V
    if not _z:
        D=V.M+'/sherpa-onnx-zipformer-korean-2024-06-24/';_z=[so.OfflineRecognizer.from_transducer(encoder=D+'encoder-epoch-99-avg-1.int8.onnx',decoder=D+'decoder-epoch-99-avg-1.onnx',joiner=D+'joiner-epoch-99-avg-1.int8.onnx',tokens=D+'tokens.txt',num_threads=4),V.Ear()]
    y,sr=sf.read(fl,dtype='float32');x=librosa.resample(y,orig_sr=sr,target_sr=16000);s=j['s']+[j['d']];bad=[]
    if len(j['s'])!=len(doc):return list(range(len(doc)))
    for i,t in enumerate(doc):
        LAST[0]=time.time()
        if len(V.key(t))<2:continue
        z=x[int(max(0,s[i]-.1)*16000):int(s[i+1]*16000)];h=[]
        if len(z)<1600:bad.append(i);continue
        for a in range(0,len(z),20*16000):
            q=_z[0].create_stream();q.accept_waveform(16000,np.concatenate([np.zeros(4000,'f'),z[a:a+20*16000+8000],np.zeros(6000,'f')]));_z[0].decode_stream(q);h.append(q.result.text)
        if V.like(t,' '.join(h))<.9:
            w=_z[1](librosa.resample(np.pad(z,(3000,6000)),orig_sr=16000,target_sr=24000));b=V.like(t,w);old=HEARD.get(t,'');HEARD[t]=w
            if b<(.93 if len(V.key(t))>12 else .8) and not (b>.8 and old and V.like(old,w)>.97):bad.append(i)   # 새로 읽혀도 똑같이 들리면 받아쓰기가 글자를 다르게 적는 것이다(voice.py와 같은 규칙)
    return bad
def one(job):
    import statistics as st
    id=job['id'];t=time.time();d=f'{W}/{id}';shutil.rmtree(d,ignore_errors=True);os.makedirs(d);ssl(0,f'{H}/d/{id}.enc',d+'/d.json',True);D=json.load(open(d+'/d.json'));e=D['eng'];k=D.get('key',id);o=d+'/o';raw=d+'/raw';os.makedirs(o);json.dump({k:D['t']},open(d+'/in.json','w'));best=None
    for r in range(4):
        if r and time.time()-T0>LIM-900:break
        for x in('.json','.flac'):
            if os.path.exists(o+'/'+k+x):os.remove(o+'/'+k+x)
        E={'RAW':raw,'MALLOC_ARENA_MAX':2}
        if e=='en':c=[sys.executable,'-W','ignore',H+'/en.py',H+'/voice_en.py',d+'/in.json','/tmp/lock/v6.pt',o];E['OFF']=r*100003
        elif e=='ms':c=[sys.executable,'-W','ignore',H+'/ms.py',d+'/in.json','/tmp/lock/v2.pt',o];E.update(HZ=131,SEED=5+r*7001)
        else:c=[sys.executable,'-W','ignore',H+'/voice.py',d+'/in.json','/tmp/lock/v1.pt',o];E.update(SEED=5+r*70001,PICK=2,MEAN='/tmp/lock/mean.npy')
        rc=sh(c,E,d+'/log')
        if rc or not os.path.exists(f'{o}/{k}.json'):
            err=[x for x in open(d+'/log',errors='ignore').read().split('\n') if 'Error' in x][-1:];raise RuntimeError('만들지 못함 '+str(rc)+' '+(err[0].split(':')[0][:60] if err else ''))
        j=json.load(open(f'{o}/{k}.json'))
        if e=='en':
            bad=[i for i,c in enumerate(j['c']) if not c['ok']];f=st.median(c['f'] for c in j['c']);hz=st.median(c['hz'] for c in j['c']);b=BASE['en'];tone=f>=b[0] and b[1]<=hz<=b[2];n=[len(bad),0]
            R={p:json.load(open(p)) for p in glob.glob(raw+'/*.json')};G=[p for p,c in R.items() if not c['ok']]
            if not tone:G+=[p for p,c in R.items() if c['ok'] and (c['f']<b[0] or not b[1]<=c['hz']<=b[2])] or list(R)   # 편 전체의 가운데값이 완성본 밖이면, 밖에 있는 토막도 다시 읽힌다(짧은 편)
            for p in G:os.remove(p);os.path.exists(p[:-5]+'.flac') and os.remove(p[:-5]+'.flac')
        else:
            h=hear2(D['t'],j,f'{o}/{k}.flac');f=st.median(j['voice']);hz=0;tone=f>=BASE[D['voice']][0];bad=sorted({w[0] for w in j['weak']}|set(h));h0=h
            # 아주 짧은 문단(한 단어 등)은 받아쓰기가 원래 잘 틀린다. 한 번만 더 해 보고, 완성본과 같은 첫 검사를 통과했으면 받아들인다
            if r:h=[i for i in h if len(re.sub('[^가-힣0-9]','',D['t'][i]))>12]
            short=sorted(set(h0)-set(h));bad=sorted({w[0] for w in j['weak']}|set(h));n=[len(j['weak']),len(h)]
            if e=='voice':
                import voice as V
                low=set() if tone else set(sorted(range(len(j['voice'])),key=lambda x:j['voice'][x])[:len(j['voice'])//2+1])   # 닮음이 모자라면 가장 덜 닮은 토막을 다시 만든다
                for q,g in enumerate(V.pieces(D['t'],lim=170)):
                    if q in low or any(i in h0 for i,_ in g):
                        p=f"{raw}/{hashlib.md5(' '.join(x for _,x in g).encode()).hexdigest()}.pt"
                        if os.path.exists(p):os.remove(p)
        s=(not tone,sum(n))
        print(f'{id} {r+1}번째: 걸린 {time.time()-t:.0f}초, 소리 {j["d"]:.0f}초, 약한 곳 {n[0]}, 다시 들어 어긋난 문단 {n[1]}, 닮음 {f:.3f}{f", 높이 {hz:.0f}" if hz else ""}',flush=True)
        if best is None or s<best[0]:
            best=(s,dict(id=id,sec=j['d'],flag=int(s!=(False,0)),note='' if s==(False,0) else ('목소리 닮음이 완성본보다 낮음 ' if not tone else '')+('문단 '+', '.join(str(x+1) for x in bad[:20]) if bad else ''),like=round(f,3),hz=round(hz,1),rounds=r+1))
            for x in('.json','.flac'):shutil.copy(f'{o}/{k}{x}',f'{d}/best{x}')
        if s==(False,0):break
    m=best[1];m['work']=round(time.time()-t);os.makedirs(UP+'/m',exist_ok=True);p=f'{d}/pack';os.makedirs(p);shutil.copy(d+'/best.flac',f'{p}/{id}.flac');shutil.copy(d+'/best.json',f'{p}/{id}.json');json.dump({**m,'idx':D.get('idx')},open(f'{p}/{id}.info.json','w'),ensure_ascii=False)
    a=f'{UP}/m/{id}.m4a';subprocess.run(['ffmpeg','-y','-v','error','-i',f'{p}/{id}.flac','-ar','48000','-ac','1','-c:a','aac','-b:a','96k','-movflags','+faststart',a],check=True)
    shutil.copy(a,p);subprocess.run(['tar','cf',d+'/p.tar','-C',p,'.'],check=True);ssl(0,d+'/p.tar',f'{UP}/{"확인필요-" if m["flag"] else ""}{id}.enc');shutil.rmtree(d);return m
ST={'Z':{},'best':{},'c':0}
def load():
    """앞 차례에서 다시 읽힐 토막이 남은 편을 이어받는다"""
    f=f'{W}/state.json'
    if os.path.exists(f):ST.update(json.load(open(f)));HEARD.update(ST.pop('H',{}))
def many(jobs,more=False):
    """여러 편을 한꺼번에 읽힌다. 검사와 기준은 one()과 같다. more면 걸린 토막을 혼자 다시 읽히지 않고 다음 편들과 한 묶음으로 읽힌다(편마다 네 번까지)"""
    import statistics as st,voice as V
    Z=ST['Z'];best=ST['best'];out=[];d=f'{W}/m';raw=d+'/raw';os.makedirs(d+'/o',exist_ok=True);os.makedirs(raw,exist_ok=True)
    for j in jobs:
        ssl(0,f'{H}/d/{j["id"]}.enc',d+'/d.json',True);D=json.load(open(d+'/d.json'))
        if D['eng']!='voice':out.append(one(j));continue
        Z[j['id']]=dict(t=D['t'],v=D['voice'],idx=D.get('idx'),r=0,w=0)
    def pack(id):
        b=best.pop(id);D=Z.pop(id);m=b[1];m['work']=round(D['w']);os.makedirs(UP+'/m',exist_ok=True);p=f'{d}/p-{id}';shutil.rmtree(p,ignore_errors=True);os.makedirs(p)
        for x in('.json','.flac'):shutil.move(f'{d}/best-{id}{x}',f'{p}/{id}{x}')
        json.dump({**m,'idx':D['idx']},open(f'{p}/{id}.info.json','w'),ensure_ascii=False)
        a=f'{UP}/m/{id}.m4a';subprocess.run(['ffmpeg','-y','-v','error','-i',f'{p}/{id}.flac','-ar','48000','-ac','1','-c:a','aac','-b:a','96k','-movflags','+faststart',a],check=True)
        shutil.copy(a,p);subprocess.run(['tar','cf',d+'/p.tar','-C',p,'.'],check=True);ssl(0,d+'/p.tar',f'{UP}/{"확인필요-" if m["flag"] else ""}{id}.enc');out.append(m);json.dump(OUT+out,open(f'{W}/list.json','w'),ensure_ascii=False)
    while Z:
        late=time.time()-T0>LIM-1500;t=time.time();N=list(Z)
        for f in glob.glob(d+'/o/*'):os.remove(f)
        json.dump({k:D['t'] for k,D in Z.items()},open(d+'/in.json','w'));ST['c']+=1
        rc=sh([sys.executable,'-W','ignore',H+'/'+os.environ.get('VOICE','voice.py'),d+'/in.json','/tmp/lock/v1.pt',d+'/o'],dict(RAW=raw,MALLOC_ARENA_MAX=2,SEED=5+ST['c']*70001,PICK=2,POOL=os.environ.get('POOLN','16'),GOS=1 if more else 3,MEAN='/tmp/lock/mean.npy'),d+'/log')
        if rc or not all(os.path.exists(f'{d}/o/{k}.json') for k in Z):
            err=[x for x in open(d+'/log',errors='ignore').read().split('\n') if 'Error' in x][-1:];raise RuntimeError('만들지 못함 '+str(rc)+' '+(err[0][:80] if err else ''))
        for f in glob.glob(raw+'/b-*'):os.remove(f)
        for id in N:
            D=Z[id];r=D['r'];j=json.load(open(f'{d}/o/{id}.json'));h=hear2(D['t'],j,f'{d}/o/{id}.flac');h0=h;f=st.median(j['voice']);tone=f>=BASE[D['v']][0]
            if r:h=[i for i in h if len(re.sub('[^가-힣0-9]','',D['t'][i]))>12]
            bad=sorted({w[0] for w in j['weak']}|set(h));n=[len(j['weak']),len(h)];s=[not tone,sum(n)];ok=s==[False,0]
            low=set() if tone else set(sorted(range(len(j['voice'])),key=lambda x:j['voice'][x])[:len(j['voice'])//2+1])
            for q,g in enumerate(V.pieces(D['t'])):
                if q in low or any(i in h0 for i,_ in g):
                    p=f"{raw}/{hashlib.md5(' '.join(x for _,x in g).encode()).hexdigest()}.pt"
                    if os.path.exists(p):os.remove(p)
            if id not in best or s<best[id][0]:
                best[id]=[s,dict(id=id,sec=j['d'],flag=int(not ok),note='' if ok else ('목소리 닮음이 완성본보다 낮음 ' if not tone else '')+('문단 '+', '.join(str(x+1) for x in bad[:20]) if bad else ''),like=round(f,3),hz=0,rounds=r+1)]
                for x in('.json','.flac'):shutil.copy(f'{d}/o/{id}{x}',f'{d}/best-{id}{x}')
            D['r']=r+1
            print(f'{id} {r+1}번째: 모두 {time.time()-t:.0f}초, 소리 {j["d"]:.0f}초, 약한 곳 {n[0]}, 다시 들어 어긋난 문단 {n[1]}, 닮음 {f:.3f}',flush=True)
        for id in N:Z[id]['w']+=(time.time()-t)/len(N)
        for id in N:
            if best[id][0]==[False,0] or Z[id]['r']>=4 or late:pack(id)
        json.dump({**ST,'H':HEARD},open(f'{W}/state.json','w'),ensure_ascii=False)
        if more:break
    return out
OUT=[]
def settle():
    f='/tmp/w/list.json'
    if os.path.exists(f):
        a=os.environ.get('ART','')
        if a:call('/done',art=a,list=json.load(open(f)));print('올림',a,flush=True)
        else:[call('/fail',id=m['id'],note='올리지 못함') for m in json.load(open(f))]
        os.remove(f)
def seed():
    """목록 파일에 새로 적힌 편을 대기열에 넣는다. 이미 있는 편은 그대로 둔다"""
    print('새로 넣음',call('/seed',rows=json.load(open(H+'/list.json'))))
def main():
    if sys.argv[1]=='seed':return seed()
    os.makedirs(W,exist_ok=True);settle()
    if sys.argv[1]=='end':return
    shutil.rmtree(UP,ignore_errors=True);os.makedirs(UP);keys();t=time.time();L=[]
    os.environ['MODELS']='/tmp/models'
    load()
    while time.time()-t<(480 if L and L[0]['id'].startswith('en-') else 1200):   # 영어는 잘게 나눠 집고 자주 올린다
        el=time.time()-T0;J=[];wait=False;end=el>4.2*3600;n=sum(sum(map(len,D['t'])) for D in ST['Z'].values())/4   # 이어받은 편은 걸린 토막만 다시 읽힌다
        while not end and n<(1300 if J and J[0]['id'].startswith('en-') else 3300) and len(J)<(1 if J and J[0]['id'].startswith('en-') else 8):   # 짧은 편은 모아서, 긴 편은 하나씩
            r=call('/take',fast=FAST,max=4500 if el<2*3600 else 1600,test=TEST,lease=1080)
            if not r.get('job'):
                if not r.get('closed') and not J and not ST['Z'] and el<4*3600:   # 새 글이 곧 들어올 수 있다. 만든 것은 먼저 올리고, 준비된 채로 15분까지 기다린다
                    if L:wait=True;break
                    if time.time()-t<900:time.sleep(20);continue
                print('남은 일 없음' if not r.get('closed') else '아직 시작 전',flush=True);end=True;break
            J.append(r['job']);n+=r['job']['n']
            if not os.path.exists(f"{H}/d/{r['job']['id']}.enc"):   # 켜진 뒤에 새로 올라온 글이면 받아 온다
                b=os.environ['GITHUB_REF_NAME'];subprocess.run(['git','fetch','-q','--depth','1','origin',b],cwd=H);subprocess.run(['git','checkout','-q','FETCH_HEAD','--','d'],cwd=H)
        if J or ST['Z']:
            go=threading.Event();A=[j['id'] for j in J]+list(ST['Z'])
            def beat():
                while not go.wait(240):
                    if time.time()-LAST[0]>STALL+120:print('멈춤: 이 컴퓨터를 끝내고 편을 넘김',flush=True);os._exit(1)
                    for i in A:
                        try:call('/beat',id=i,lease=1080,ago=int(time.time()-LAST[0]))
                        except Exception:pass
            threading.Thread(target=beat,daemon=True).start();OUT[:]=L
            try:L+=many(J,not end);json.dump(L,open('/tmp/w/list.json','w'),ensure_ascii=False)
            except Exception as e:
                print('실패',A,type(e).__name__,str(e)[:200],flush=True);ok={m['id'] for m in L}
                for i in A:
                    if i not in ok:call('/fail',id=i,note=f'{type(e).__name__} {str(e)[:150]}')
                ST.update(Z={},best={});os.path.exists(W+'/state.json') and os.remove(W+'/state.json')
            finally:go.set()
        if end:open('/tmp/w/stop','w');break
        if wait:break
    if L:
        subprocess.run(['zip','-q','-j','-0','-P',open('/tmp/lock/listen').read(),UP+'/듣기.zip',*glob.glob(UP+'/m/*.m4a')],check=True,stdout=subprocess.DEVNULL);shutil.rmtree(UP+'/m')
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('up=1\nname='+L[0]['id']+(f'-외{len(L)-1}' if len(L)>1 else '')+'\n')
main()
