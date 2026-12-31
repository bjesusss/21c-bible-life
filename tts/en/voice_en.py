"""영어 낭독 6번. voice_en.py 글.json 목소리.pt 결과폴더   글: {id:[["h"|"p"|"q",글],...]}
결과: id.flac, id.json(덩이마다 시작 초, 덩어리마다 잰 값). 만든 소리의 높이나 음색은 손대지 않는다."""
import hashlib,json,os,re,sys,time,difflib
import numpy as np,torch,soundfile as sf,librosa
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from prep_en import prep
from num2words import num2words
M=os.environ.get('MODELS','/tmp/models');SR=24000;TH=int(os.environ.get('THREADS','4'))
DROP=set('chapter chapters verse verses to and first second third one two three through'.split())
def W(t):
    t=t.lower().replace('’',"'").replace('-',' ').replace('–',' ');t=re.sub(r'\b(\d+)(st|nd|rd|th)\b',lambda m:num2words(int(m[1]),to='ordinal'),t);t=re.sub(r'(?<=\d),(?=\d{3})','',t)
    t=re.sub(r'\b(\d{4})\b',lambda m:num2words(int(m[1]),to='year') if 1500<int(m[1])<2000 else m[1],t)
    t=re.sub(r'\d+',lambda m:' '+num2words(int(m[0]))+' ',t).replace('-',' ')
    return [w for w in re.sub(r"[^a-z ]",'',t).split() if w not in DROP]
def diff(a,b):
    x,z=W(a),W(b);D=[(' '.join(x[c:d]),' '.join(z[e:f])) for o,c,d,e,f in difflib.SequenceMatcher(None,x,z,autojunk=False).get_opcodes() if o!='equal' and ''.join(x[c:d])!=''.join(z[e:f])]
    n=[max(len(p.split()),len(q.split())) for p,q in D];gap=max([len(p.split())-len(q.split()) for p,q in D]+[len(q.split())-len(p.split()) for p,q in D]+[0])
    return D,sum(n)/max(len(x),1),gap
class Ear:
    def __init__(s):
        import sherpa_onnx as so
        d=M+'/sherpa-onnx-whisper-turbo/turbo-'
        s.r=so.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',language='en',task='transcribe',num_threads=TH)
        s.e=so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=M+'/spk.onnx',num_threads=TH))
    def __call__(s,y):
        x=librosa.resample(y,orig_sr=SR,target_sr=16000).astype('f');h=''
        for a in range(0,len(x),28*16000):
            z=x[a:a+28*16000]
            if len(z)<3200:continue
            t=s.r.create_stream();t.accept_waveform(16000,z);s.r.decode_stream(t);h+=' '+t.result.text
        t=s.e.create_stream();t.accept_waveform(16000,x);t.input_finished();v=np.array(s.e.compute(t))
        f,o,_=librosa.pyin(x,fmin=60,fmax=350,sr=16000,frame_length=1024);f=f[o]
        return h.strip(),v/np.linalg.norm(v),float(np.median(f)) if len(f)>10 else 0.
def kind():
    f=open('/proc/cpuinfo').read()
    return (torch.bfloat16,6) if 'amx_bf16' in f or 'avx512_bf16' in f else (torch.bfloat16,4) if 'avx512f' in f else (torch.float32,4)
def main():
    docs=json.load(open(sys.argv[1]));out=sys.argv[3];raw=os.environ.get('RAW',out+'/raw');os.makedirs(raw,exist_ok=True)
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    DEV=os.environ.get('DEV','cpu');kt,B=(getattr(torch,os.environ.get('DT','float16')),16) if DEV!='cpu' else kind();B=int(os.environ.get('BATCH',B));torch.set_num_threads(TH);v=torch.load(sys.argv[2],weights_only=True);R=v.pop('check').numpy();v['ref_spk_embedding']=v['ref_spk_embedding'].to(DEV,kt);P=VoiceClonePromptItem(**v)
    m=Qwen3TTSModel.from_pretrained(os.environ.get('QWEN',M+'/qwen'),device_map=DEV,dtype=kt);ear=Ear();print('방식',kt,B,flush=True)
    end=time.time()+float(os.environ.get('LIMIT','1e9'));gen=0.;made=0.
    for id in docs:
        if os.path.exists(f'{out}/{id}.json'):continue
        C=prep(docs[id]);T0=time.time();best={};heard={};todo=[]
        rf=lambda j:raw+'/'+hashlib.md5((id+str(j)+C[j]['t']).encode()).hexdigest()
        for j in range(len(C)):
            if os.path.exists(rf(j)+'.json'):best[j]=(json.load(open(rf(j)+'.json')),sf.read(rf(j)+'.flac',dtype='float32')[0])
            else:todo.append(j)
        for go in range(4):
            todo.sort(key=lambda j:len(C[j]['t']));bad=[]
            for a in range(0,len(todo),B):
                if time.time()>end:print('시간이 다 됨',id,flush=True);return
                q=todo[a:a+B];k=len(q);t=time.time();torch.manual_seed(go*1000+int(hashlib.md5((id+str(q)).encode()).hexdigest()[:6],16)%900);tp=(.85,.85,.75,.7)[go]
                mx=int(max(len(C[j]['t'].split()) for j in q)*12.5*.62)+60
                with torch.inference_mode():w,_=m.generate_voice_clone(text=[C[j]['t'] for j in q],language=['English']*k,voice_clone_prompt=[P]*k,max_new_tokens=mx,temperature=tp,subtalker_temperature=tp)
                gen+=time.time()-t
                for j,y in zip(q,w):
                    y=np.asarray(y,'f');sec=len(y)/SR;made+=sec;h,e,p=ear(y) if sec>.5 else ('',R*0,0.);D,r,g=diff(C[j]['t'],h);wpm=len(C[j]['t'].split())/max(sec,.1)*60;f=float(R@e);cut=float(np.sqrt((y[-1200:]**2).mean())/(np.sqrt((y**2).mean())+1e-9))
                    same=j in heard and D==heard[j];heard[j]=D
                    ok=[(r<=.05 and g<3) or same and g<4 and r<.2,120<=wpm<=285,76<=p<=130,f>=.6,cut<.3]
                    s=dict(ok=all(ok),sc=round(sum(ok)*2-min(r,1)*6-g*.5-abs(np.log2(max(p,50)/98)),2),d=round(sec,2),wpm=round(wpm),hz=round(p),f=round(f,2),cut=round(cut,2),D=D,go=go)
                    if j not in best or (s['ok'],s['sc'])>(best[j][0]['ok'],best[j][0]['sc']):best[j]=(s,y)
                    if not best[j][0]['ok']:bad.append(j)
                    if best[j][0]['ok'] or go==3:sf.write(rf(j)+'.flac',best[j][1],SR);json.dump(best[j][0],open(rf(j)+'.json','w'))
            todo=bad
            if not todo:break
        ps=[];pos=0;st={};info=[]
        for j,c in enumerate(C):
            y=best[j][1];iv=librosa.effects.split(y,top_db=45);y=y[max(iv[0][0]-1200,0):iv[-1][1]+1200];y=y*min(.1/np.sqrt((y[np.abs(y)>.01]**2).mean()),4);y=y.copy();y[:200]*=np.linspace(0,1,200);y[-200:]*=np.linspace(1,0,200)
            sil=[(a+b)/2 for a,b in zip([x[1] for x in librosa.effects.split(y,top_db=30)][:-1],[x[0] for x in librosa.effects.split(y,top_db=30)][1:]) if b-a>.12*SR];at=0
            for b,k in zip(c['b'],c['w']):
                x=at/sum(c['w'])*len(y);x=min(sil,key=lambda z:abs(z-x)) if at and sil else (x if at else 0);st.setdefault(b,round((pos+x)/SR,2));at+=k
            info.append({'t':c['t'],'s':round(pos/SR,2),**best[j][0]});ps+=[y,np.zeros(int(c['g']*SR),'f')];pos+=len(y)+int(c['g']*SR)
        z=np.concatenate(ps[:-1]);sf.write(f'{out}/{id}.flac',z,SR);json.dump({'d':round(len(z)/SR,2),'s':st,'c':info},open(f'{out}/{id}.json','w'),ensure_ascii=False)
        print(id,'초',round(len(z)/SR),'걸림',round(time.time()-T0),'만들기 배속',round(gen/made,2),'못 고친 것',sum(not i['ok'] for i in info),'다시',sum(i['go']>0 for i in info),flush=True)
if __name__=='__main__':main()
