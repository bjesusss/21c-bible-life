"""구글 Colab GPU에서 뒤쪽 글부터 녹음한다. colab.py 묶음.json 목소리.pt 결과폴더"""
import sys,os,json,time,shutil
os.environ['DEV']='cuda:0';os.environ.setdefault('TONE','8')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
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
V.main()
