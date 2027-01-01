"""강의 원고 녹음. ms.py 글.json 목소리.pt 결과폴더
문단을 되도록 통째로 읽히고, 높이가 튀거나 받아쓰기가 다른 것만 다시 읽혀 가장 고른 것을 고른다. 높이를 바꾸는 처리는 하지 않는다.
기록에는 숫자만 남긴다."""
import sys,os,json,time,re,difflib,numpy as np,librosa
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import voice as V
LIMC=int(os.environ.get('LIMC','280'));TRY=int(os.environ.get('TRY','5'));HZ=float(os.environ.get('HZ','131'))
NEED=(2.2,2.3,2.6,2.9);LATE=.7;SEMI=2.1;MX=5.2   # 몇 번째까지는 이만큼 고르면 그만둔다(반음)
def pit(y,sr=V.SR):
    """쉼으로 나눈 구절마다 가운데 높이를 재고 전체 가운데값에서 벗어난 정도(반음)를 본다"""
    y=librosa.resample(y,orig_sr=sr,target_sr=16000);P=[]
    for a,b in librosa.effects.split(y,top_db=36,frame_length=512,hop_length=128):
        if P and (a-P[-1][1]<.22*16000 or P[-1][1]-P[-1][0]<16000):P[-1][1]=int(b)
        else:P.append([int(a),int(b)])
    f,v,_=librosa.pyin(y,fmin=65,fmax=350,sr=16000,frame_length=1024,hop_length=256);F=np.where(v,f,np.nan)
    if np.isfinite(F).sum()<20:return 0.,9.,9.
    m=float(np.nanmedian(F));x=[];w=[]
    for a,b in P:
        z=F[a//256:b//256];z=z[np.isfinite(z)]
        if len(z)>15:x.append(12*np.log2(np.median(z)/m));w.append(b-a)
    if not x:return m,0.,0.
    x=np.array(x);w=np.array(w,'f');return m,float(np.sqrt((w*x**2).sum()/w.sum())),float(abs(x).max())
def gap(t,h):
    """원고에서 잇달아 빠진 글자의 가장 긴 길이, 더 들어간 글자의 가장 긴 길이"""
    a,b=V.key(t),V.key(h);de=ins=0
    for x,a1,a2,b1,b2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if x!='equal':d=(a2-a1)-(b2-b1);de=max(de,d);ins=max(ins,-d)
    return de,ins
def main():
    docs=json.load(open(sys.argv[1]));out=sys.argv[3];os.makedirs(out,exist_ok=True);import torch
    from qwen_tts import Qwen3TTSModel
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    kind,B=V.cpu();B=int(os.environ.get('BATCH',0)) or {10:6,8:5,5:3}[B];torch.set_num_threads(int(os.environ.get('THREADS',0)) or os.cpu_count() or 4);kt={'bf':torch.bfloat16}.get(kind,torch.float32)
    v=torch.load(sys.argv[2],weights_only=True);check=V.Voice(v.pop('check'));v['ref_spk_embedding']=v['ref_spk_embedding'].to(kt);P=VoiceClonePromptItem(**v)
    m=Qwen3TTSModel.from_pretrained(V.M+'/qwen',device_map='cpu',dtype=kt);ear=V.Ear();tk=m.model.speech_tokenizer;dec=tk.decode
    def one(xs):
        r=[dec([x]) for x in xs];return [a[0][0] for a in r],r[0][1]
    tk.decode=one;L=open(out+'/stat.txt','a');T0=time.time();soft=T0+float(os.environ.get('SOFT','1e9'));seed=int(os.environ.get('SEED','5'));made=kept=0.
    print('방식',kind,B,'글',len(docs),flush=True)
    todo=[k for k in docs if not os.path.exists(f'{out}/{k}.json')];G={};X={};best={};n={};pool=[];tot={}
    def settle(k):
        nonlocal kept
        if all((k,j) in best and best[k,j][-1] for j in range(len(G[k]))):
            V.finish(k,docs,G[k],X[k],{j:best[k,j][:-1] for j in range(len(G[k]))},out,check,tot[k],T0);kept+=json.load(open(f'{out}/{k}.json'))['d']
            [best.pop((k,j)) for j in range(len(G[k]))];print(f'{(time.time()-T0)/60:.0f}분: 만든 소리 {made/60:.1f}분, 완성 {kept/60:.1f}분',flush=True)
    r=0
    while True:
        while todo and len(pool)<2*B and time.time()<soft:
            k=todo.pop(0);G[k]=V.pieces(docs[k],lim=LIMC);X[k]=[' '.join(t for _,t in g) for g in G[k]];tot[k]=0;pool+=[(k,j) for j in range(len(G[k]))]
        if not pool:break
        # 먼저 온 것 하나와 길이가 비슷한 것끼리 묶는다
        h=len(X[pool[0][0]][pool[0][1]]);q=[pool[0]]+sorted(pool[1:],key=lambda p:abs(len(X[p[0]][p[1]])-h))[:B-1];pool=[p for p in pool if p not in q];t=[X[k][j] for k,j in q]
        go=min(n.get(q[0],0),4);tp=(.7,.6,.7,.5,.6)[(go+r)%5];torch.manual_seed(seed+r);r+=1;t1=time.time()
        with torch.inference_mode():w,_=m.generate_voice_clone(text=t,language=['Korean']*len(t),voice_clone_prompt=[P]*len(t),max_new_tokens=int(max(map(len,t))*3+40),temperature=tp,subtalker_temperature=tp)
        t2=time.time()
        for p,x,y in zip(q,t,w):
            y=np.asarray(y,'float32');sec=len(y)/V.SR;made+=sec;i=n[p]=n.get(p,0)+1;tot[p[0]]+=1
            hz,sd,mx=pit(y);f,l=check(y);semi=12*np.log2(max(hz,50)/HZ);okv=f>=.8 and l>=.6;okl=len(x)*.075<sec+.6<len(x)*.26+2.2
            J=sd+.6*max(0,abs(semi)-1)+.12*mx;good=okv and okl and sd<=NEED[min(i,4)-1] and abs(semi)<=SEMI and mx<=MX;b=best.get(p)
            s=de=0;h=''
            if okl and (good or i>=TRY-1 or b is None or not b[0][0] or J<-b[0][1]):   # 받아쓰기는 쓸 만한 것만
                h=ear(y);s=V.like(x,h);de,ins=gap(x,h)
                if s<.92 or de>=6 or ins>=8:   # 받아쓰기가 끝까지 못 갔을 수 있어 둘로 나눠 한 번 더 듣는다
                    c=len(y)//2;e=int(V.SR*1.5);z=np.abs(y[c-e:c+e]);u=V.SR//20;c=c-e+int(np.argmin([z[a:a+u].mean() for a in range(0,len(z)-u,u)]))*u+u//2 if len(z)>2*u else c
                    h2=ear(y[:c])+' '+ear(y[c:]);s2=V.like(x,h2);d2,i2=gap(x,h2)
                    if s2-.01*d2>s-.01*de:h,s,de,ins=h2,s2,d2,i2
                okt=s>=.92 and de<6 and ins<8
            else:okt=False
            sc=(okv and okl and okt,-J if okt else -J-10*(1-s)-.3*de)
            if b is None or sc>b[0]:b=best[p]=(sc,y,round(s,2),round(f,2),round(l,2),h,False)
            done=(good and okt) or (i>=2 and b[0][0] and -b[0][1]<=NEED[min(i,4)-1]+LATE) or i>=TRY
            if done:best[p]=b[:-1]+(True,)
            else:pool.insert(0,p)
            L.write(json.dumps([len(x),round(sec,1),tp,i,round(hz),round(sd,2),round(mx,1),round(f,2),round(l,2),round(s,3),de,int(okt),int(done)])+'\n');L.flush()
        print(f'묶음 {r}: {len(q)}개 만들기 {t2-t1:.0f}초, 검사 {time.time()-t2:.0f}초, 소리 {sum(len(y) for y in w)/V.SR:.0f}초',flush=True)
        for k in {p[0] for p in q}:settle(k)
        if time.time()>soft and not any(n.get(p) for p in pool) and not any((k,j) in best for k in G for j in range(len(G[k]))):break
if __name__=='__main__':main()
