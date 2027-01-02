"""voice_en.py(고치지 않음)를 애플 GPU에서 그대로 돌린다: 모델과 목소리만 옮기고 글, 기준, 검사는 같다.
en_mac.py 작업폴더 편… : lock/key, lock/v6.pt, models를 쓴다. 결과는 작업폴더/영어시험, 잰 값은 화면에"""
import os,sys,io,json,time,runpy,builtins,subprocess,statistics as st
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK','1');H=os.path.dirname(os.path.abspath(__file__));W=os.path.abspath(sys.argv[1]);ids=sys.argv[2:];O=W+'/영어시험';os.makedirs(O,exist_ok=True);os.environ.setdefault('MODELS',W+'/models');os.environ.setdefault('BATCH','4')
import torch
from qwen_tts import Qwen3TTSModel as Q
dec=lambda i:subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','300000','-pass','file:'+W+'/lock/key','-in',i],stdout=subprocess.PIPE,check=True).stdout
if not os.path.exists(W+'/lock/v6.pt'):subprocess.run(['tar','xf','-','-C',W+'/lock'],input=dec(H+'/v.enc'),check=True)
json.dump({i:json.loads(dec(f'{H}/d/{i}.enc'))['t'] for i in ids},open(W+'/en.json','w'))
op=builtins.open;builtins.open=lambda p,*a,**k:io.StringIO('') if p=='/proc/cpuinfo' else op(p,*a,**k)
DT=torch.float32 if os.environ.get('KIND')=='f32' else torch.float16;f=Q.from_pretrained
def load(*a,**k):
    m=f(*a,**{**k,'device_map':'mps','dtype':DT});g=m.generate_voice_clone
    def go(*x,**y):
        for p in y['voice_clone_prompt']:
            p.ref_spk_embedding=p.ref_spk_embedding.to('mps',DT)
            if p.ref_code is not None:p.ref_code=p.ref_code.to('mps')
        r=g(*x,**y);torch.mps.empty_cache();return r
    t=m.model.speech_tokenizer;t.model.encoder=None;t.model.to('cpu',torch.float32);t.device=torch.device('cpu');torch.mps.empty_cache()   # 소리로 바꾸는 마지막 단계는 애플 GPU가 못 해 CPU에서 한다
    m.generate_voice_clone=go;return m
Q.from_pretrained=staticmethod(load);T=time.time()
sys.path.insert(0,H);sys.argv=['voice_en.py',W+'/en.json',W+'/lock/v6.pt',O];runpy.run_path(H+'/voice_en.py',run_name='__main__')
for i in ids:
    j=json.load(op(f'{O}/{i}.json'));c=j['c'];print(json.dumps(dict(id=i,sec=j['d'],like=round(st.median(x['f'] for x in c),3),hz=st.median(x['hz'] for x in c),wpm=st.median(x['wpm'] for x in c),bad=sum(not x['ok'] for x in c),n=len(c),took=round(time.time()-T))),flush=True)
