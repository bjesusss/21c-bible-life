"""코랩 화면에서 사용자가 직접 돌리는 녹음. 미리 정한 편(fixed.json)만 차례로 만들어 드라이브에 저장한다.
대기열에서 일을 가져가지 않는다. 첫 편은 기존 목소리와 견주려고 만든다. CODE=잠금을 여는 번호, OUT=드라이브 폴더"""
import os,sys,json,time,subprocess,shutil,statistics as st,urllib.request as U,zipfile
H=os.path.dirname(os.path.abspath(__file__));OUT=os.environ['OUT'];M='/content/models';SL=os.environ.get('SLOT','');L='/content/out'+SL;K='/content/lock'+SL
for c in() if SL else ('q/gpu.py','multiprocessing.spawn'):subprocess.run(['pkill','-9','-f',c])   # 멈춘 뒤 다시 눌렀을 때 앞의 것이 남지 않게
for q in () if SL else subprocess.run(['pgrep','-f','q/fixed.py'],capture_output=True,text=True).stdout.split():
    if int(q)!=os.getpid():subprocess.run(['kill','-9',q])
for d in(OUT,OUT+'/묶음',L,K,M):os.makedirs(d,exist_ok=True)
say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),*a,flush=True)
def dec(i,o):subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+K+'/key','-in',i,'-out',o],check=True)
k=json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev/gkey',json.dumps({'code':os.environ['CODE'],'c':open(H+'/key.rsa').read().strip()}).encode(),{'content-type':'application/json','user-agent':'noeul'}),timeout=60))
with open(os.open(K+'/key',os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(k['key'])
dec(H+'/v.enc',K+'/v.tar');subprocess.run(['tar','xf',K+'/v.tar','-C',K],check=True);KO='v1';dec(H+'/mean.enc',K+'/mean.npy')
say('목소리 모델을 받는 중입니다(몇 분)')
from huggingface_hub import snapshot_download
snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-Base',local_dir=M+'/qwen')
for u,f in(('https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx','spk.onnx'),('https://huggingface.co/YatharthS/FlashSR/resolve/main/onnx/model.onnx','flashsr.onnx')):
    if not os.path.exists(f'{M}/{f}'):subprocess.run(['curl','-fsSL','--retry','5','-o',f'{M}/{f}',u],check=True)
A=json.load(open(f"{H}/{os.environ.get('LIST','fixed')}.json"));left=[i for i in A if not os.path.exists(f'{OUT}/{i}.json')];D={}
for i in left:dec(f'{H}/d/{i}.enc',K+'/d');D[i]=json.load(open(K+'/d'))['t']
say(f'모두 {len(A)}편 가운데 남은 {len(left)}편을 만듭니다');T0=time.time();sec=0;done=len(A)-len(left)
def keep(i):
    global sec,done
    j=json.load(open(f'{L}/{i}.json'));v=st.median(j['voice']);bad=sorted({w[0] for w in j['weak']});a=f'{L}/{i}.m4a'
    subprocess.run(['ffmpeg','-y','-v','error','-i',f'{L}/{i}.flac','-ar','48000','-ac','1','-c:a','aac','-b:a','96k','-movflags','+faststart',a],check=True)
    z=f'{L}/{i}.zip'
    with zipfile.ZipFile(z,'w') as f:
        for x in('.m4a','.json'):f.write(f'{L}/{i}{x}',i+x)
    shutil.copy(z,OUT+'/묶음/');shutil.copy(a,OUT+'/')
    if i.startswith('same') or i==A[0]:shutil.copy(f'{L}/{i}.flac',OUT+'/')
    shutil.copy(f'{L}/{i}.json',OUT+'/');sec+=j['d'];done+=1   # json이 마지막: 이것이 있으면 끝난 편
    say(f'완성 {done}/{len(A)}',i,f'닮음 {v:.3f}','(귀로 확인)' if bad or v<.87 else '',f'소리 {sec/60:.0f}분, 걸린 시간 {(time.time()-T0)/60:.0f}분')
first=[left[:2],left[2:]] if len(A)-len(left)<3 and not SL and not os.environ.get('ALL') else [left]   # 견본을 먼저 끝낸다
for part in first:
    w=set(part)
    for go in range(5):
        if not w or time.time()-T0>float(os.environ.get('SOFT','1e9')):break
        json.dump({'env':{},'shards':[{i:D[i] for i in part if i in w}]},open('/content/b'+SL+'.json','w'),ensure_ascii=False)
        p=subprocess.Popen([sys.executable,'-W','ignore',H+'/gpu.py','/content/b'+SL+'.json',f'{K}/{KO}.pt',L],env={**os.environ,'MODELS':M,'WORK':'/content/gw'+SL,'THREADS':'2','DRY':'0',**({'STORY':'1'} if all(i.startswith('sb') for i in A) else {}),'PICK':os.environ.get('PICK','2'),'MEAN':K+'/mean.npy','KEEP':os.environ.get('KEEP','110'),'BUDGET':'2200'},stdout=subprocess.DEVNULL,stderr=open('/content/err'+SL+'.txt','w'));n=0;last=time.time()+180
        while True:
            e=p.poll()
            for i in sorted(w):
                if os.path.exists(f'{L}/{i}.json') and (e is not None or time.time()-os.path.getmtime(f'{L}/{i}.json')>3):keep(i);w.discard(i)
            if e is not None:break
            time.sleep(5);n+=1
            for f in(L+'/progress0.txt',os.environ.get('WORK','/content/gw'+SL)+'/raw'):
                if os.path.exists(f):last=max(last,os.path.getmtime(f))
            if time.time()-last>600:say('10분 동안 나아가지 않아 다시 켭니다');p.kill();e=-9;break
            if n%24==0:
                try:say('만드는 중:',open(L+'/progress0.txt').read().strip().split('\n')[-1][15:])
                except OSError:pass
        if w:say('다시 켭니다',e);print(open('/content/err'+SL+'.txt').read()[-700:],flush=True);p.kill();SL or subprocess.run(['pkill','-9','-f','q/gpu.py']);time.sleep(5)
say('끝났습니다. 들려드린 뒤 좋다고 하시면 나머지를 만듭니다' if done==len(A) else f'{len(A)-done}편이 남았습니다. 단추를 다시 눌러 주세요')
