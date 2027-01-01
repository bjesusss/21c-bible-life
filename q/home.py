"""집 컴퓨터(애플 칩 맥)에서 한국어를 기존 목소리로 녹음한다. 대기열에서 일을 가져가므로 깃허브와 겹치지 않는다.
home.py 작업폴더. 작업폴더/번호 에 이 컴퓨터가 스스로 만든 번호가 있어야 한다"""
import os,sys,json,time,subprocess,shutil,glob,statistics as st,urllib.request as U,zipfile,uuid
H=os.path.dirname(os.path.abspath(__file__));Q='https://noeul-queue.jesuswaymaker.workers.dev';W=os.path.abspath(sys.argv[1]);CODE=open(W+'/번호').read().strip();OUT=W+'/결과';M=W+'/models';L=W+'/만드는중';K=W+'/lock';ME='home-'+uuid.uuid4().hex[:8]
os.makedirs(OUT,exist_ok=True);os.makedirs(L,exist_ok=True);os.makedirs(K,exist_ok=True);os.makedirs(M,exist_ok=True)
say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),*a,flush=True)
def call(p,**b):
    for t in range(6):
        try:return json.load(U.urlopen(U.Request(Q+p,json.dumps({'code':CODE,'who':ME,**b}).encode(),{'content-type':'application/json','user-agent':'noeul-home'}),timeout=60))
        except Exception as e:
            if t==5:raise
            time.sleep(4*2**t)
import imageio_ffmpeg
os.makedirs(W+'/bin',exist_ok=True);FF=W+'/bin/ffmpeg'
if not os.path.exists(FF):os.symlink(imageio_ffmpeg.get_ffmpeg_exe(),FF)
os.environ['PATH']=W+'/bin:'+os.environ['PATH']
def dec(i,o):subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+K+'/key','-in',i,'-out',o],check=True)
k=call('/gkey',c=open(H+'/key.rsa').read().strip())
with open(os.open(K+'/key',os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'w') as f:f.write(k['key'])
dec(H+'/v.enc',K+'/v.tar');subprocess.run(['tar','xf',K+'/v.tar','-C',K],check=True);KO='v1';dec(H+'/mean.enc',K+'/mean.npy')
say('목소리 모델을 받는 중입니다(몇 분)')
from huggingface_hub import snapshot_download
snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-Base',local_dir=M+'/qwen')
for u,f in(('https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx','spk.onnx'),('https://huggingface.co/YatharthS/FlashSR/resolve/main/onnx/model.onnx','flashsr.onnx')):
    if not os.path.exists(f'{M}/{f}'):subprocess.run(['curl','-fsSL','--retry','5','-o',f'{M}/{f}',u],check=True)
if not os.path.exists(M+'/sherpa-onnx-whisper-turbo'):subprocess.run('curl -fsSL --retry 5 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-turbo.tar.bz2 | tar xj -C "'+M+'"',shell=True,check=True)
total=0;sec=0;pack=[];size=0;T0=time.time()
def zipup():
    """작게 묶어 둔다. 앱에 넣을 때 이 묶음을 받는다"""
    global pack,size
    if pack:
        p=f'{W}/{ME}-{int(time.time())}.zip'
        with zipfile.ZipFile(p,'w') as z:
            for i in pack:
                for x in('.m4a','.json'):z.write(f'{L}/{i}{x}',i+x)
        os.makedirs(OUT+'/묶음',exist_ok=True);shutil.copy(p,OUT+'/묶음/');pack=[];size=0
def keep(i):
    global size,sec,total
    j=json.load(open(f'{L}/{i}.json'));v=st.median(j['voice']);bad=sorted({w[0] for w in j['weak']});ok=v>=.87 and not bad;a=f'{L}/{i}.m4a'
    subprocess.run([FF,'-y','-v','error','-i',f'{L}/{i}.flac','-ar','48000','-ac','1','-c:a','aac','-b:a','96k','-movflags','+faststart',a],check=True)
    if size+os.path.getsize(a)>7e6:zipup()
    for x in('.flac','.json','.m4a'):shutil.copy(f'{L}/{i}{x}',OUT+'/')
    pack.append(i);size+=os.path.getsize(a)
    call('/gdone',list=[dict(id=i,sec=j['d'],flag=int(not ok),note='' if ok else '집 컴퓨터: 문단 '+', '.join(str(x+1) for x in bad) if bad else '집 컴퓨터: 목소리 닮음 낮음')]);total+=1;sec+=j['d'];say('완성',i,f'닮음 {v:.3f}','' if ok else '(귀로 확인)',f'| 모두 {total}편, 소리 {sec/60:.0f}분, {(time.time()-T0)/60:.0f}분째')
while True:
    r=call('/gtake',n=int(os.environ.get('N','1500')))
    if not r.get('jobs'):say('남은 일이 없거나 아직 허락 전입니다:',r.get('why',''));break
    D={}
    for i in r['jobs']:dec(f'{H}/d/{i}.enc',K+'/d');D[i]=json.load(open(K+'/d'))['t']
    say('맡은 편',len(D));left=set(D)
    json.dump(D,open(W+'/b.json','w'),ensure_ascii=False);t1=time.time()
    for go in range(3):
        e=subprocess.run([sys.executable,'-W','ignore',H+'/home_voice.py',W+'/b.json',f'{K}/{KO}.pt',L],env={**os.environ,'MODELS':M,'RAW':W+'/raw','DRY':'0','PICK':'8','MEAN':K+'/mean.npy','SEED':str(5+go*70001)},stdout=subprocess.DEVNULL,stderr=open(W+'/err.txt','w')).returncode
        for i in sorted(left):
            if os.path.exists(f'{L}/{i}.json'):keep(i);left.discard(i)
        if not left:break
        say('다시 해 봅니다',sorted(left),e);print(open(W+'/err.txt').read()[-500:])
    say(f'{len(D)-len(left)}편에 {time.time()-t1:.0f}초')
    zipup()
    if os.environ.get('ONE'):say('시험 한 묶음 끝');break
    if left:call('/gfail',ids=sorted(left));say('만들지 못한 편',left);break
zipup();say('끝')
