"""무료 한국어 음성 프로그램이 깃허브 컴퓨터에서 얼마나 빠른지 잰다. 이미 공개된 audio/in001.m4a만 참고 소리로 쓴다."""
import json,re,subprocess,sys,time,torch
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4);dt=sys.argv[1]
subprocess.run('ffmpeg -y -loglevel error -ss 4 -t 20 -i audio/in001.m4a -ar 24000 -ac 1 /tmp/ref.wav',shell=True,check=True)
print(subprocess.run("lscpu | grep 'Model name'; free -g | sed -n 2p",shell=True,capture_output=True,text=True).stdout,flush=True)
m=Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base',device_map='cpu',dtype=torch.bfloat16 if dt=='bf' else torch.float32)
p=m.create_voice_clone_prompt(ref_audio='/tmp/ref.wav',x_vector_only_mode=True)
S=[x.strip() for k,t in json.load(open('fw/pr001.json')) if k=='p' for x in re.split(r'(?<=다\.) ',t) if 40<len(x)<110]
for n in map(int,sys.argv[2:]):
    a=time.time()
    with torch.inference_mode():w,s=m.generate_voice_clone(text=S[:n],language=['Korean']*n,voice_clone_prompt=p*n,max_new_tokens=200,temperature=.45,subtalker_temperature=.45)
    T=time.time()-a;d=sum(map(len,w))/s;print(dt,'batch',n,'work',round(T),'audio',round(d),'ratio',round(T/d,2),flush=True)
