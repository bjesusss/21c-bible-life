"""첫 받아쓰기에서 어긋난 구절을 다른 받아쓰기(whisper)로 다시 듣는다. 앞뒤 구절까지 붙여 들려주고, 둘 다 어긋나면 글 잘못으로 본다.
second/<글>.json : [[구절번호, 시작, 끝, 원고, 첫 받아쓰기, 둘째 받아쓰기, 빠짐, 더함],...]"""
import os,sys,json,time,unicodedata,difflib;sys.path.insert(0,'/tmp/k')
import numpy as np,librosa,score as S,judge as Jd,voice as V
A=os.environ.get('DST','/tmp/k/audit');D=os.environ.get('SRC','/tmp/k/got');O=A+'2';os.makedirs(O,exist_ok=True);ear=None
class Fast:
    def __init__(s):
        from faster_whisper import WhisperModel
        s.m=WhisperModel('large-v3-turbo',device='cuda',compute_type='float16')
    def __call__(s,y):
        x=librosa.resample(np.asarray(y,'f'),orig_sr=24000,target_sr=16000);g,_=s.m.transcribe(x,language='ko',beam_size=2,condition_on_previous_text=False,temperature=0.,without_timestamps=False);return ' '.join(z.text.strip() for z in g)
def worst(t,h):
    """원고 조각과 들은 말에서 가장 길게 빠진 낱자, 더 들어간 낱자(양 끝은 여유)"""
    a,b=Jd.J(t),Jd.J(h);o=difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes();de=ins=0
    for x,a1,a2,b1,b2 in o:
        if x=='equal':continue
        edge=a1==0 or a2==len(a);d=(a2-a1)-(b2-b1)
        if d>0:de=max(de,d)
        elif not edge:ins=max(ins,-d)
        if min(a2-a1,b2-b1)>=6:de=max(de,min(a2-a1,b2-b1))
    return de,ins
def one(k):
    global ear;t0=time.time();R=S.feats(k,A);B=[r['i'] for r in R if 'mm' in r];out=[];G=[]
    for i in B:
        if G and i-G[-1][1]<=2 and R[i]['b']-R[max(0,G[-1][0]-1)]['a']<22:G[-1][1]=i
        else:G.append([i,i])
    y=librosa.load(f'{D}/{k}.flac',sr=24000)[0] if G else None;ear=ear or (Fast() if os.environ.get('EARGPU') else V.Ear());a_=json.load(open(f'{A}/{k}.json'));full=' '.join(V.clean(x) for x in S.docs[k])
    for a,b in G:
        lo=max(0,a-1);hi=min(len(R)-1,b+1);h=ear(np.pad(y[int(max(0,R[lo]['a']-.15)*24000):int((R[hi]['b']+.15)*24000)],4800)).strip()
        # 원고에서 이 자리: 앞 구절의 첫 글자부터 뒤 구절의 끝 글자까지
        t=span(R,lo,hi,full);d,i=worst(t,h)
        if d>=4 or i>=5:out.append([a,R[lo]['a'],R[hi]['b'],t,' '.join(r['h'] for r in R[lo:hi+1]),h,d,i])
    json.dump(out,open(f'{O}/{k}.json','w'),ensure_ascii=False);print(k,len(B),'구절',len(G),'곳 다시 들음',len(out),'남음',round(time.time()-t0),'초',flush=True)
def span(R,lo,hi,full):
    p=0;s=e=None
    for j,r in enumerate(R[:hi+1]):
        if not r['t']:continue
        q=full.find(r['t'],max(0,p-3));q=q if q>=0 else full.find(r['t']);
        if j>=lo and s is None:s=min(q,p+1) if p else q
        e=q+len(r['t']);p=e
    if hi==len(R)-1:e=len(full)
    return full[max(0,s or 0):e]
if __name__=='__main__':
    K=sys.argv[1:]
    while 1:
        k_=K or sorted(f[:-5] for f in os.listdir(A) if f.endswith('.json') and not(os.path.exists(f'{O}/{f}') and os.path.getmtime(f'{O}/{f}')>os.path.getmtime(f'{A}/{f}')))
        for k in k_:
            try:one(k)
            except Exception as e:print(k,type(e).__name__,e,flush=True)
        if K:break
        time.sleep(30)
