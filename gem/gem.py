"""제미나이(무료)에게 글을 맡기고, 인용과 모양을 검사한다. python3 gem.py 일감.json 나갈폴더
일감: [{id, kind: pray|sum, models:[..], prompt, src, verses:{자리:본문}, mins:[lo,hi], ko}]"""
import json,os,re,sys,time,urllib.request,urllib.error
KEY=os.environ['GEMINI_API_KEY'];API='https://generativelanguage.googleapis.com/v1beta/'
n=lambda s:re.sub(r'\s','',s)
class Quota(Exception):pass
def call(path,body=None):
    for i in range(6):
        r=urllib.request.Request(API+path,json.dumps(body).encode() if body else None,{'x-goog-api-key':KEY,'content-type':'application/json'})
        try:return json.load(urllib.request.urlopen(r,timeout=600))
        except urllib.error.HTTPError as e:
            t=e.read().decode(errors='replace')
            if e.code==429:
                if 'PerDay' in t or i==5:raise Quota
                m=re.search(r'"retryDelay": "(\d+)',t);time.sleep(int(m[1])+3 if m else 30);continue
            if e.code>=500:time.sleep(20*(i+1));continue
            raise RuntimeError(f'{e.code} '+str((json.loads(t).get('error') or {}).get('status')) if t[:1]=='{' else str(e.code))
        except (urllib.error.URLError,TimeoutError):time.sleep(20)
    raise RuntimeError('연결 안 됨')
def ask(model,turns):
    d=call(f'models/{model}:generateContent',{'contents':[{'role':r,'parts':[{'text':t}]} for r,t in turns],'generationConfig':{'responseMimeType':'application/json','maxOutputTokens':60000}})
    c=(d.get('candidates') or [{}])[0];return ''.join(p.get('text','') for p in c.get('content',{}).get('parts',[]) if not p.get('thought')),d.get('usageMetadata',{})
def secs(v):return sum(len(n(x['t']))/5.3+x.get('w',0) for x in v)
def pray(o,j):
    E=[]
    if not isinstance(o,list) or not all(isinstance(x,dict) and {'m','t','w'}<=set(x) for x in o):return ['JSON 배열의 토막마다 m, t, w가 있어야 합니다.']
    for i,x in enumerate(o,1):
        t=x['t']
        if x.get('v'):
            V=j['verses'].get(x.get('r',''));A=[V] if V else list(j['verses'].values())
            if not any(n(t) in n(a) for a in A):E.append(f'{i}번째 토막 성경 글자가 드린 본문과 다릅니다: {t}')
        elif x.get('q'):
            if n(t) not in n(j['src']):E.append(f'{i}번째 토막은 원고에 그대로 있는 문장이 아닙니다: {t}')
        else:
            if re.search('습니다|습니까|옵소서|나이다|당신|여러분|!',t):E.append(f'{i}번째 토막 말투: {t[:60]}')
            if t.count('?')>1:E.append(f'{i}번째 토막에 물음이 둘 이상입니다.')
            if len(t)>190:E.append(f'{i}번째 토막이 {len(t)}자로 깁니다. 190자 안으로 줄이거나 나누세요.')
    s=secs(o);a,b=j['mins']
    if not a*60<=s<=b*60:E.append(f'길이가 약 {s/60:.1f}분입니다. {a}~{b}분이 되게 하세요.')
    if not o[0].get('title'):E.append('첫 토막에 title이 없습니다.')
    if o[-1].get('h')!='마침 기도' or not o[-1]['t'].endswith('아멘.'):E.append('마지막 토막은 h가 "마침 기도"이고 "아멘."으로 끝나야 합니다.')
    if not 4<=len({x['m'] for x in o})<=7:E.append('걸음(m)은 네다섯 개여야 합니다.')
    if sum(1 for x in o if x.get('v'))<4:E.append('말씀 토막이 너무 적습니다.')
    return E
def summ(o,j):
    if not isinstance(o,list) or [x[0] for x in o if isinstance(x,list) and len(x)==2]!=['title','p','p','p','q','one','word']:return ['Shape must be title, p, p, p, q, one, word.']
    E=[];A=' '.join(x[1] for x in o)
    if re.search('[가-힣]',A):E.append('Korean letters remain.')
    if re.search('[—–;!]',' '.join(x[1] for x in o if x[0]!='q')):E.append('Remove dashes, semicolons and exclamation marks.')
    if not o[0][1].endswith('?'):E.append('The title must be a question.')
    for x in o[1:4]:
        k=len(x[1].split())
        if not 30<=k<=72:E.append(f'Paragraph of {k} words; keep 40 to 60: {x[1][:50]}')
        if len(x[1].split('. ')[0].split())>14:E.append('First sentence of a paragraph is too long for the bold line: '+x[1][:80])
    m=re.fullmatch(r'(.*) \(([^()]+)\)',o[4][1],re.S);V=j['verses'].get(m[2]) if m else None
    if not V or m[1].strip('“”"') not in V:E.append('The verse must be letter for letter from the supplied text, followed by its place in parentheses.')
    if len(o[6][1].split())>4:E.append('"word" is too long.')
    return E
REV={'pray':'''이제 까다로운 편집자가 되어 위의 글을 다시 보세요. 속으로 따져 본 뒤 고친 전체 JSON만 내세요.
1) 강의의 논지와 문단 차례가 뼈대인가, 아니면 낱말만 빌린 흔한 기도인가. 다른 강의에 붙여도 되는 토막은 이 강의의 사람과 일로 다시 쓰세요.
2) 설명이 길어져 강의 요약이 된 곳은 없는가. 그 말을 하나님께 드리는 말로 바꾸세요.
3) 소리 내어 읽었을 때 어색하거나 번역투인 문장, 주어와 서술어가 안 맞는 문장, 같은 꼴이 되풀이되는 문장을 고치세요.
4) 본보기의 문장을 베낀 곳은 없는가. 있으면 새로 쓰세요.
5) 멈춤 앞의 말이 정말 그 시간 동안 기도할 거리를 주는가.''','sum':'''Now be a demanding native-English editor. Check silently, then output the complete corrected JSON only.
1) Compare with the Korean line by line: any fact, name, number or contrast lost, added or turned around? Is the doer of every action right?
2) Read it aloud. Fix anything that sounds translated, stiff or vague.
3) Does each bold first sentence stand alone and carry the point? Is the final answer still held back until "one"?'''}
def run(j,model):
    chk={'pray':pray,'sum':summ}[j['kind']];turns=[('user',j['prompt'])];log=[];o=None;best=None
    for step in range(5):
        t,u=ask(model,turns)
        try:o=json.loads(re.sub(r'^```\w*|```$','',t.strip()));E=chk(o,j)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError) as e:o=None;E=['JSON 모양이 잘못되었습니다: '+type(e).__name__]
        log.append({'step':step,'out':o,'errors':E,'use':u})
        if o is not None and step and (best is None or len(E)<=len(best['errors'])):best=log[-1]
        if step and not E:break
        turns+=[('model',t),('user',(REV[j['kind']] if step==0 else '')+('\n\n프로그램 검사에서 걸린 것입니다. 모두 고쳐 전체 JSON을 다시 내세요.\n- '+'\n- '.join(E) if E else ''))]
    return {'id':j['id'],'model':model,'final':best and best['out'],'errors':best['errors'] if best else ['실패'],'log':log}
if __name__=='__main__':
    have=[m['name'][7:] for m in call('models?pageSize=1000').get('models',[]) if 'generateContent' in m.get('supportedGenerationMethods',[])]
    os.makedirs(sys.argv[2],exist_ok=True);json.dump(have,open(sys.argv[2]+'/models.json','w'))
    for j in json.load(open(sys.argv[1])):
        done=0
        for m in j['models']:
            if m not in have or done>=j.get('n',1):continue
            f=f"{sys.argv[2]}/{j['id']}--{m}.json"
            if os.path.exists(f):done+=1;continue
            try:r=run(j,m)
            except Quota:print(j['id'],m,'무료 한도');continue
            except RuntimeError as e:print(j['id'],m,'오류',e);continue
            json.dump(r,open(f,'w'),ensure_ascii=False,indent=1);done+=1;print(j['id'],m,'요청',len(r['log']),'걸린 것',len(r['errors']))
