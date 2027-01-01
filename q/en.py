"""voice_en.py(고치지 않음)를 그대로 돌리되, 다시 만들 때 씨앗만 바꾼다. OFF=씨앗에 더할 수"""
import os,sys,runpy,torch
s=torch.manual_seed;o=int(os.environ.get('OFF','0'));torch.manual_seed=lambda x:s(x+o)
sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')
