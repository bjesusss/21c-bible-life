"""영어 글(["h"|"p"|"q",글] 목록)을 읽을 덩어리로. chunk: {'t':글,'g':쉼,'b':[덩이 번호..],'w':[덩이별 낱말 수]}"""
import re
from num2words import num2words
O={'1':'First','2':'Second','3':'Third'}
BK=r'(?:[123] )?(?:Song of (?:Songs|Solomon)|[A-Z][a-z]+)'
def span(v):
    v=[x.strip().replace('–','-').replace('-',' to ') for x in v.split(',')]
    return ' and '.join(v) if len(v)<3 else ', '.join(v[:-1])+' and '+v[-1]
def one(b,r):
    """책 이름(없을 수 있음)과 장절 하나를 말로"""
    r=r.strip().replace('–','-');ps=bool(b) and b.startswith('Psalm')
    b=re.sub(r'^([123]) ',lambda n:O[n[1]]+' ',b or '')
    m=re.fullmatch(r'(\d+):(\d+)-(\d+):(\d+)',r)
    if m:s=f'chapter {m[1]}, verse {m[2]}, to chapter {m[3]}, verse {m[4]}'
    elif ':' in r:
        c,v=r.split(':',1);w='verses' if re.search(r'[-,]',v) else 'verse'
        s=(f'{c}, {w} {span(v)}' if ps else f'chapter {c}, {w} {span(v)}')
    else:s=(f'{span(r)}' if ps else ('chapters ' if re.search(r'[-,]',r) else 'chapter ')+span(r))
    return (b+(' ' if ps else ', ') if b else '')+s
UNIT=r'\d+:\d+[-–]\d+:\d+|\d+:\d+(?:[-–]\d+)?(?:, ?\d+(?:[-–]\d+)?(?![:\d]| [A-Z]))*|\d+(?:[-–]\d+)?(?![:\d])'
def refs(s):
    """괄호 안이 모두 성경 구절이면 말로 바꿈"""
    x=s.strip();out=[];b=None;i=0;last=None
    while i<len(x):
        m=re.match(r'\s*(?:[;,/]|and)?\s*(see also )?\s*('+BK+r')?\s*('+UNIT+')',x[i:])
        if not m or (not m[2] and not last):return None
        if m[2]:last=m[2]
        out.append(('see also ' if m[1] else '')+one(m[2] or ('Psalm' if last.startswith('Psalm') and i else None),m[3]));i+=m.end()
    return out
def num(s):
    s=re.sub(r'\b(1[5-9]\d)0s\b',lambda m:num2words(int(m[1][:2]))+' '+{'0':'hundreds','2':'twenties','3':'thirties','4':'forties','5':'fifties','6':'sixties','7':'seventies','8':'eighties','9':'nineties'}.get(m[1][2],''),s)
    s=re.sub(r'\b\d{1,3}(?:,\d{3})+\b',lambda m:num2words(int(m[0].replace(',',''))).replace(' and ',' '),s)
    s=re.sub(r'\b(1[5-9]\d\d)\b',lambda m:num2words(int(m[1]),to='year'),s)
    return re.sub(r'\b(\d+)\.(\d)\b',lambda m:f'{m[1]} point {m[2]}',s)
def say(s):
    def par(m):
        r=refs(m[1])
        if r is None:return ', '+m[1].strip('.')+',' if not re.fullmatch(r'\d+',m[1]) else ' '+m[1]+','
        L=[]
        for i in range(0,len(r),2):L.append(', and '.join(r[i:i+2]) if len(r)<3 else ', '.join(r[i:i+2]))
        return ' '+'. '.join(x[0].upper()+x[1:] for x in L)+'.'
    s=re.sub(r'(?:(?<=[.?!])|(?<=[.?!][”’]))\s*\(([^()]*)\)[.,]?',lambda m:par(m),s)     # 문장 뒤의 구절
    s=re.sub(r'\s*\(([^()]*)\)([.,]?)',lambda m:(lambda q,r:(', '+', '.join(r)+(q or ',')) if r else par(m)+('' if q!='.' else '.'))(m[2],refs(m[1])),s)
    s=re.sub(r'\b('+BK+r') (\d+:\d+(?:[-–]\d+(?::\d+)?)?(?:, ?\d+(?![:\d]| [A-Z])(?:[-–]\d+)?)*)',lambda m:one(m[1],m[2]),s)
    s=re.sub(r'(?<![\d:])(\d+:\d+(?:[-–]\d+)?)(?![\d:])',lambda m:one('',m[1]),s)
    s=num(s).replace('%',' percent').replace('LORD','Lord').replace('GOD','God').replace('**','').replace('…',', ').replace('→',', ')
    s=re.sub(r'\s*—\s*',', ',s).replace('“','').replace('”','').replace('‘','')
    s=re.sub(r"’(?!\w)",'',s).replace('’',"'").replace('"','');s=re.sub(r"(?<!\w)'|'(?!\w)",'',s)
    s=re.sub(r'\s*–\s*',' to ',s)
    s=re.sub(r'[\[\]()]','',s)
    s=re.sub(r',(\s*[,.;:?!])',r'\1',s);s=re.sub(r',\s*,',',',s);s=re.sub(r'([.?!])\s*[.,]',r'\1',s);s=re.sub(r'\s+([,.;:?!])',r'\1',s);s=re.sub(r'\s+',' ',s).strip(' ,')
    return s[:1].upper()+s[1:]
n=lambda s:len(s.split())
def prep(D,lim=58):
    out=[];pt='';pb=[];pw=[]
    for i,(t,s) in enumerate(D):
        if t=='i':continue
        L=refs(s) if len(s)>25 else None;lm=lim
        if L:   # 구절만 늘어놓은 글은 둘씩 끊고 짧은 덩어리로
            lm=30;s=' '.join('. '.join(y[0].upper()+y[1:] for y in [', '.join(L[a:a+2])])+'.' for a in range(0,len(L),2))
        else:s=say(s)
        if not re.search('[A-Za-z]',s):continue
        if t in 'hH' or s.endswith(',') or s.endswith(':') and n(s)<12:
            s=s if re.search(r'[.,?!:]$',s) else s+'.';pt+=s+' ';pb.append(i);pw.append(n(s));continue
        if not re.search(r'[.?!:;]$',s):s+='.'
        sen=[]
        for x in re.split(r'(?<=[.?!:;]) (?=\S)',s):
            while n(x)>lim+12:
                w=x.split();c=[k+1 for k in range(20,min(len(w)-8,lim)) if w[k].endswith(',')];c=c[-1] if c else lim
                sen.append(' '.join(w[:c]));x=' '.join(w[c:])
            sen.append(x)
        cur=pt.strip();b=pb[:];w=pw[:];pt='';pb=[];pw=[];base=n(cur);first=len(out)
        for x in sen:
            if cur and n(cur)-base>0 and n(cur)+n(x)>lm and (n(cur)>7 or n(cur)+n(x)>lim+14):
                out.append({'t':cur,'g':.35,'b':b+[i],'w':w+[n(cur)-base]});cur=x;b=[];w=[];base=0
            else:cur=(cur+' '+x).strip()
        if n(cur)<7 and len(out)>first:o=out[-1];o['t']+=' '+cur;o['w'][-1]+=n(cur);o['g']=.8
        elif n(cur)<9 and base==0 and out and out[-1]['g']==.8 and n(out[-1]['t'])+n(cur)<=lim+6:o=out[-1];o['t']+=' '+cur;o['b'].append(i);o['w'].append(n(cur))
        else:out.append({'t':cur,'g':.8,'b':b+[i],'w':w+[n(cur)-base]})
    if pt:out.append({'t':pt.strip(),'g':.8,'b':pb,'w':pw})
    return out
