"""구절마다 까닭을 모은다. score.scan(글들, 소리폴더, 잰폴더) -> [(글,시작,끝,까닭,심한정도,원고,들은말)]"""
import os,sys,json,re,difflib,unicodedata;sys.path.insert(0,'/tmp/k');os.environ['MODELS']='/tmp/k/models'
import numpy as np,judge as Jd,voice as V
docs=Jd.docs;med=lambda x:float(np.median(x))
def feats(k,A):
    a=json.load(open(f'{A}/{k}.json'));o,m,full=Jd.align(k,a);Q=a['q'];lv=np.array([q[7] for q in Q]);F=np.array([q[4] for q in Q]);R=[]
    sp=[x['n']/max(.3,q[1]-q[0]) for x,q in zip(o,Q)]
    for i,(q,x) in enumerate(zip(Q,o)):
        w=[j for j in range(max(0,i-4),min(len(Q),i+5)) if j!=i];f=[F[j] for j in w if F[j]>0]
        R.append(dict(k=k,i=i,a=q[0],b=q[1],h=q[2],t=x.get('t',''),n=x['n'],sim=x['ok']/max(1,x['n']),ins=x['ins'],dele=x['dele'],v=q[3],f=q[4],f9=q[5],f1=q[6],df=float(np.log2(q[4]/med(f))*12) if q[4]>0 and f else 0,lv=q[7]-med(lv),pk=q[8],clk=q[9],lo=q[10]-med(lv),hi=q[11]-med(lv),hb=q[12],s9=q[13],s1=q[14],sp=sp[i]/med(sp),d=q[1]-q[0],gap=a['gap'][i] if i<len(a['gap']) else None))
    bad=[(x,d) for x,d in [(m_,None) for m_ in m]]
    for a_,b_,n,t,h in m:
        if abs(a_-b_)>=4 or min(a_,b_)>=6:R[n].setdefault('mm',[]).append((a_,b_,t,unicodedata.normalize('NFC',h)))
    return R
def pct(R,key,q):return np.percentile([r[key] for r in R],q)
if __name__=='__main__':
    T=json.load(open('/tmp/k/ft/truth.json'));R=[]
    for k in T['docs']:R+=feats(k,'/tmp/k/ft/audit')
    tag=lambda r:[t for t in T['t'] if t[0]==r['k'] and r['a']<t[3]+.3 and r['b']>t[2]-.3]
    C=[r for r in R if not tag(r)];print('보통 구절',len(C),'잘못 곁',len(R)-len(C))
    for key in('lo','hi','hb','s9','s1','v','df','lv','clk','sp','f9','f1','d','pk','sim'):print(key,[round(float(pct(C,key,p)),2) for p in(.5,2,10,50,90,98,99.5)])
    print('쉼',[round(float(np.percentile([r['gap'][1] for r in C if r['gap']],p)),2) for p in(50,98,99.8)],'mm 비율',sum('mm' in r for r in C)/len(C))
    from collections import defaultdict
    G=defaultdict(list)
    for t in T['t']:
        rs=[r for r in R if r['k']==t[0] and r['a']<t[3]+.1 and r['b']>t[2]-.1];G[t[1]].append([(round(r['v'],2),round(r['df'],1),round(r['lv'],1),r['clk'],r['lo'],r['hi'],r['hb'],r['s9'],r['s1'],round(r['gap'][1],1) if r['gap'] else 0,'mm' if 'mm' in r else '') for r in rs][:3])
    for x in G:print(x);[print('   ',y) for y in G[x][:5]]
def why(r):
    w=[]
    if r['v']<(.6 if r['d']>2.2 else .52):w.append(('목소리',1+(.6-r['v'])*5))
    if abs(r['df'])>7 or r['f9']>300:w.append(('높이',abs(r['df'])/8))
    if r['hi']>6:w.append(('크게 튐',r['hi']/6))
    if -60<r['lo']<-7.5 or r['lv']<-5:w.append(('작아짐',max(-r['lo']/7.5,-r['lv']/5)))
    if r['clk']>50:w.append(('딸깍',r['clk']/50))
    if r['clk']<10 or r['hb']>-28.1:w.append(('잡음',max(10/r['clk'],(r['hb']+38)/10)))
    if r['sp']>1.29 or r['s9']>11.3:w.append(('빨라짐',max(r['sp']/1.33,r['s9']/11.3)))
    if r['sp']<.72 and r['n']>12 or 0<r['s1']<3.6:w.append(('느려짐',.66/max(.1,r['sp'])))
    if r['gap'] and r['gap'][1]>1.7:w.append(('긴 침묵',r['gap'][1]/1.7))
    if r['gap'] and r['gap'][3] is not None and r['gap'][3]>-26:w.append(('쉼 속 소리',(r['gap'][3]+36)/10))
    return w
def test():
    T=json.load(open('/tmp/k/ft/truth.json'));R=[]
    for k in T['docs']:R+=feats(k,'/tmp/k/ft/audit')
    from collections import Counter
    n=Counter();h=Counter();m=Counter();fp=Counter();used=set()
    for t in T['t']:
        n[t[1]]+=1;rs=[r for r in R if r['k']==t[0] and r['a']<t[3]+1.2 and r['b']>t[2]-1.2];used|={(r['k'],r['i']) for r in rs}
        a=any(why(r) for r in rs);b=any('mm' in r for r in rs);h[t[1]]+=a or b;m[t[1]]+=a
    C=[r for r in R if (r['k'],r['i']) not in used]
    for r in C:
        for x,_ in why(r):fp[x]+=1
        fp['글']+='mm' in r
    print({k:f'{h[k]}/{n[k]} (소리로 {m[k]})' for k in n});print('모두',sum(h.values()),'/',sum(n.values()),'성한 구절',len(C),'에서 걸린 수',dict(fp))
if __name__=='__main__':test()
