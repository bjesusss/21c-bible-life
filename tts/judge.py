"""잰 값으로 의심되는 곳을 고른다"""
import os,sys,json,re,difflib,unicodedata;os.environ.setdefault('MODELS','/tmp/k/models');sys.path.insert(0,'/tmp/k/job')
import numpy as np,voice as V
docs=json.load(open('/tmp/k/docs2.json'));A=os.environ.get('DST','/tmp/k/audit')
J=lambda t:unicodedata.normalize('NFD',V.key(t))
def align(k,a):
    """구절마다: 원고에서 맞는 자리, 닮은 정도, 빠진 낱자, 더 들어간 낱자의 가장 긴 줄"""
    full=' '.join(V.clean(x) for x in docs[k]);ch=[];
    for i,c in enumerate(full):
        for z in J(c):ch.append((z,i))
    T=''.join(z for z,_ in ch);H='';own=[]
    for n,q in enumerate(a['q']):
        j=J(q[2]);H+=j;own+=[n]*len(j)
    out=[dict(n=len(J(q[2])),ok=0,lo=1e9,hi=-1,ins=0,dele=0) for q in a['q']];last=0
    # 긴 글은 창으로 나누어 맞춘다
    M=difflib.SequenceMatcher(None,T,H,autojunk=False) if len(T)<4000 else None
    ops=M.get_opcodes() if M else chunked(T,H)
    miss=[]
    for op,a1,a2,b1,b2 in ops:
        if op=='equal':
            for d in range(b2-b1):
                o=out[own[b1+d]];o['ok']+=1;o['lo']=min(o['lo'],a1+d);o['hi']=max(o['hi'],a1+d)
        else:
            n=own[min(b1,len(own)-1)];x=(a2-a1)-(b2-b1)
            if x>0:out[n]['dele']=max(out[n]['dele'],x)
            if x<0:out[n]['ins']=max(out[n]['ins'],-x)
            miss.append((a2-a1,b2-b1,n,full[ch[a1][1]:ch[a2-1][1]+1] if a2>a1 else '',H[b1:b2]))
    for o in out:
        if o['hi']>=0:o['t']=full[ch[o['lo']][1]:ch[o['hi']][1]+1]
    return out,miss,full
def chunked(T,H,w=1500):
    ops=[];i=j=0
    while i<len(T) or j<len(H):
        t=T[i:i+w];h=H[j:j+w]
        o=difflib.SequenceMatcher(None,t,h,autojunk=False).get_opcodes()
        if i+w>=len(T) and j+w>=len(H):ops+=[(x,a+i,b+i,c+j,d+j) for x,a,b,c,d in o];break
        # 뒤쪽 3분의 1 앞의 마지막 긴 일치에서 끊는다
        g=[x for x in o if x[0]=='equal' and x[2]-x[1]>=8 and x[2]<w*.75] or [x for x in o if x[0]=='equal'][:1]
        if not g:ops.append(('replace',i,min(len(T),i+w),j,min(len(H),j+w)));i+=w;j+=w;continue
        c=o.index(g[-1]);ops+=[(x,a+i,b+i,c_+j,d+j) for x,a,b,c_,d in o[:c+1]];i+=g[-1][2];j+=g[-1][4]
    return ops
if __name__=='__main__':
    ks=sys.argv[1:] or sorted(f[:-5] for f in os.listdir(A));S=[];n=0;big=0;h=0
    for k in ks:
        a=json.load(open(f'{A}/{k}.json'));o,m,_=align(k,a);n+=len(o);h+=a['d'];B={x[2] for x in m if abs(x[0]-x[1])>=4 or min(x[0],x[1])>=6};big+=len(B)
        S+=[(k,*x) for x in m if abs(x[0]-x[1])>=4 or min(x[0],x[1])>=6]
    print(len(ks),'편',round(h/3600,1),'시간',n,'구절, 다시 들을 구절',big);S.sort(key=lambda x:-abs(x[1]-x[2]));[print(x[0],x[1],x[2],x[3],x[4][:60],'|',unicodedata.normalize('NFC',x[5])[:60]) for x in S[:25]]
