"""voice_en.py(고치지 않음)를 그래픽 카드에서 그대로 돌린다: 모델과 목소리만 카드로 옮기고, 글, 기준, 검사는 같다"""
import os,sys,runpy,torch
from qwen_tts import Qwen3TTSModel as Q
f=Q.from_pretrained;DT=torch.bfloat16
def load(*a,**k):
    m=f(*a,**{**k,'device_map':'cuda:0','dtype':DT});g=m.generate_voice_clone
    def go(*x,**y):
        for p in y['voice_clone_prompt']:
            p.ref_spk_embedding=p.ref_spk_embedding.to('cuda:0',DT)
            if p.ref_code is not None:p.ref_code=p.ref_code.to('cuda:0')
        return g(*x,**y)
    m.generate_voice_clone=go;return m
Q.from_pretrained=staticmethod(load);torch.cuda.manual_seed_all(5)
sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')
