"""모달(무료 한도 안)에서 GPU로 녹음한다. 맥북에서 부른다:
NUM=작업폴더/번호 modal run --detach q/modal_app.py --gpu A10 --n 1 --minutes 40 --chars 9000 --test zq5-v1 --once
돈을 막는 장치: 모달 화면의 Workspace budget, 여기서는 대수 x 시간(분)으로 쓸 수 있는 금액을 셈해 CAP을 넘으면 켜지 않는다. 다시 시도는 하지 않는다"""
import os,modal
CAP=25.;BR='claude/project-thread-oiz7o3';REPO='https://github.com/bjesusss/21c-bible-life'
RATE={'T4':.000150,'L4':.000206,'A10':.000275,'L40S':.000553};CPU,MEM=3.,14
A='https://github.com/k2-fsa/sherpa-onnx/releases/download'
image=(modal.Image.debian_slim(python_version='3.12').apt_install('ffmpeg','sox','git','curl','procps','openssl').pip_install('torch==2.8.0','torchaudio==2.8.0','qwen-tts==0.1.1','librosa','soundfile','scipy','num2words')
 .run_commands('pip uninstall -y onnxruntime; pip install onnxruntime-gpu==1.22.0',
  "python -c \"from huggingface_hub import snapshot_download as d;d('Qwen/Qwen3-TTS-12Hz-1.7B-Base',local_dir='/models/qwen');d('openai/whisper-large-v3-turbo')\"",
  f'curl -fsSL --retry 5 -o /models/spk.onnx {A}/speaker-recongition-models/3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx',
  'curl -fsSL --retry 5 -o /models/flashsr.onnx https://huggingface.co/YatharthS/FlashSR/resolve/main/onnx/model.onnx',
  'python -c "import torch,onnxruntime as o,qwen_tts,librosa,transformers;from torchaudio.compliance.kaldi import fbank;print(torch.__version__,o.__version__,o.get_available_providers(),transformers.__version__)"'))
app=modal.App('noeul-voice',image=image)
def go(chars,minutes,test,once,pre=''):
    import subprocess,time,sys
    end=time.time()+minutes*60
    subprocess.run(f'rm -rf /tmp/app /tmp/job; git clone -q --depth 1 -b {BR} {REPO} /tmp/app; nvidia-smi -L',shell=True,check=True)
    subprocess.run([sys.executable,'-u','-W','ignore','/tmp/app/q/'+('modal_en.py' if pre=='en' else 'modal_work.py')],env={**os.environ,'MODELS':'/models','CHARS':str(chars),'END':str(end),'TEST':test,'PRE':pre,**({'ONCE':'1'} if once else {})},timeout=minutes*60+60)
S=[modal.Secret.from_dict({'CODE':open(os.environ['NUM']).read().strip()} if modal.is_local() else {})]
O=dict(cpu=CPU,memory=MEM*1024,timeout=3*3600,max_containers=10,retries=0,secrets=S)
@app.function(gpu='T4',**O)
def t4(*a):go(*a)
@app.function(gpu='L4',**O)
def l4(*a):go(*a)
@app.function(gpu='A10',**O)
def a10(*a):go(*a)
F={'T4':t4,'L4':l4,'A10':a10}
@app.local_entrypoint()
def main(gpu:str='A10',n:int=1,minutes:int=40,chars:int=9000,test:str='',once:bool=False,pre:str=''):
    usd=n*(minutes+6)*60*(RATE[gpu]+CPU*.0000131+MEM*.00000222);print(f'{gpu} {n}대 {minutes}분, 많아야 {usd:.2f}달러')
    if usd>CAP:raise SystemExit('한도를 넘어 켜지 않습니다')
    X=[x for x in test.split(',') if x];L=[F[gpu].spawn(chars,minutes,','.join(X[i::n]),once,pre) for i in range(n)]   # 여러 대면 편을 겹치지 않게 나눈다
    for c in L:c.get()
