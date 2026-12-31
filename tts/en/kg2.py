"""줄을 서 있는 둘째 캐글 GPU(author-voice-w)에 영어 강의안을 맡긴다. 그 프로그램은 audit.py를 부르므로 거기서 넘어온다.
첫째(author-voice-m)는 25번째와 37번째 편부터, 둘째는 49번째와 61번째 편부터. 1시간 녹음, 늦어도 85분에 끝낸다."""
import os,sys,json,base64,subprocess,time
def go(cpu=False):
    T='/tmp/k';R='/tmp/w/tts';DST=os.environ['DST'];OUT='/kaggle/working/out';M='/tmp/m';t0=time.time()
    open(T+'/second.py','w').write('')
    try:os.mkdir('/tmp/kg2.lock')
    except FileExistsError:return   # 넷 가운데 하나만 일한다
    b=json.load(open('/tmp/chk.json'))
    def sh(c):
        r=subprocess.run(c,shell=True,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(c[:50]+' '+(r.stderr or '')[-800:])
    try:
        os.makedirs(OUT,exist_ok=True);os.makedirs(M,exist_ok=True)
        json.dump({k:v for k,v in b.items() if k!='dur'},open(T+'/b.json','w'));open(T+'/v.pt','wb').write(base64.b64decode(b['voice']))
        G=int(subprocess.run('nvidia-smi -L | wc -l',shell=True,capture_output=True,text=True).stdout or 0)
        if not G:raise RuntimeError('GPU 없음')
        sh('apt-get -qq install -y ffmpeg sox librubberband2');sh('pip install -q qwen-tts==0.1.1 && pip uninstall -q -y onnxruntime && pip install -q onnxruntime-gpu')
        sh(f"""python -c "from huggingface_hub import snapshot_download as d;d('Qwen/Qwen3-TTS-12Hz-1.7B-Base',local_dir='{M}/qwen')" """)
        sh(f'curl -fsSL --retry 5 -o {M}/spk.onnx https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx')
        P=[]
        for i in range(G):
            sh(f'cp -r /tmp/w /tmp/w{i}; mkdir -p /tmp/r{i}')
            P.append(subprocess.Popen([sys.executable,'-W','ignore',f'/tmp/w{i}/tts/gpu.py',T+'/b.json',T+'/v.pt',OUT],stdout=subprocess.DEVNULL,stderr=open(f'/tmp/err{i}.txt','w'),env={**os.environ,'MODELS':M,'ROT':'0','WORK':f'/tmp/r{i}','PART':f'{i}/{G}','CUDA_VISIBLE_DEVICES':str(i),'OMP_NUM_THREADS':'2','PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True','START':'48','LIMIT':'3600'}));time.sleep(45)
        while any(p.poll() is None for p in P) and time.time()-t0<5100:time.sleep(10)
        for i,p in enumerate(P):
            if p.poll() is None:p.kill()
            elif p.returncode:print(i,p.returncode,open(f'/tmp/err{i}.txt').read()[-1200:],flush=True)
    except Exception as e:print('멈춤',str(e)[-900:],flush=True)
    finally:   # 부른 프로그램이 끝나게 한다
        for d in (DST+'2',DST):
            os.makedirs(d,exist_ok=True)
            for k in b['dur']:open(f'{d}/{k}.json','w').write('{}')
