"""구글 Colab GPU에서 뒤쪽 글부터 녹음한다. colab.py 묶음.json 목소리.pt 결과폴더"""
import sys,os,json,time,shutil
os.environ['DEV']='cuda:0';os.environ.setdefault('TONE','8')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
LOG=os.path.join(sys.argv[3],'진행상황.txt');os.makedirs(sys.argv[3],exist_ok=True)
def log(*a):
    try:open(LOG,'a').write(time.strftime('%m-%d %H:%M:%S ',time.gmtime(time.time()+32400))+' '.join(map(str,a))+'\n')
    except OSError:pass
def boom(t,e,tb):
    import traceback;log('오류',t.__name__,str(e)[:300],'|',' < '.join(f'{os.path.basename(f.filename)}:{f.lineno}' for f in traceback.extract_tb(tb)[-5:][::-1]));sys.__excepthook__(t,e,tb)
sys.excepthook=boom;log('시작',*sys.argv[4:])
import torch,numpy as np,librosa,voice as V
from transformers import pipeline
class Ear:
    def __init__(s):s.p=pipeline('automatic-speech-recognition',model='openai/whisper-large-v3-turbo',torch_dtype=torch.float16,device=0)
    def __call__(s,y):
        y=librosa.resample(y,orig_sr=V.SR,target_sr=16000).astype('f');z=[y[a:a+28*16000] for a in range(0,len(y),28*16000)]
        return ' '.join(s.p(x,generate_kwargs={'language':'korean','task':'transcribe'})['text'] for x in z if len(x)>=3200)
V.Ear=Ear
b=json.load(open(sys.argv[1]));out=sys.argv[3];os.makedirs(out,exist_ok=True)
S=[list(s)[::-1] for s in b['shards']];D={k:v for s in b['shards'] for k,v in s.items()}
order=[s[i] for i in range(max(map(len,S))) for s in S if i<len(s)]
kind,batch=sys.argv[4],int(sys.argv[5]);V.cpu=lambda:(kind,batch)
first=min(order[:40],key=lambda k:sum(map(len,D[k])));order.remove(first);order.insert(0,first)   # 짧은 글로 먼저 시험
if shutil.disk_usage(out).free<3e9:sys.exit('드라이브 빈 공간이 3GB보다 적습니다')
json.dump({k:D[k] for k in order},open('/tmp/order.json','w'));sys.argv[1]='/tmp/order.json';sys.argv=sys.argv[:4]
log('GPU',torch.cuda.get_device_name(0),'글',len(order))
import builtins;say=builtins.print
def tell(*a,**k):log(*a);say(*a,**k)
V.print=tell
gen=[0,0.]   # 첫 묶음들의 속도를 적는다
from qwen_tts import Qwen3TTSModel as Q
old=Q.generate_voice_clone
def timed(m,**k):
    t=time.time();w,r=old(m,**k);gen[0]+=1
    if gen[0]<=6 or gen[0]%50==0:log('묶음',len(k['text']),'소리',round(sum(map(len,w))/r),'초, 작업',round(time.time()-t),'초')
    return w,r
Q.generate_voice_clone=timed
V.main();log('끝')
