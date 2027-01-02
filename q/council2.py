"""영어 글 회의: 구글(Gemma 4 31B)과 OpenAI(gpt-oss-20b)의 공개 모델이 서로 가린 채 채점하고, 엇갈린 문장은 이유를 보고 다시 답한다.
맥북에서: modal run judge/council.py   결과는 judge/회의결과.json (모달 볼륨 noeul-judge에도 단계마다 남는다).
A100 40GB 한 대. 많아야 55분, 약 2.4달러에서 스스로 멈춘다. 다시 시도하지 않는다."""
import modal,os,json
G='google/gemma-4-31B-it-qat-w4a16-ct';O='openai/gpt-oss-20b'
image=(modal.Image.debian_slim(python_version='3.12').pip_install('vllm==0.26.0','transformers==5.14.1','huggingface_hub')
 .run_commands(*[f"python -c \"from huggingface_hub import snapshot_download as d;d('{m}',ignore_patterns=['original/*','metal/*'])\"" for m in(O,G)]))
app=modal.App('noeul-council',image=image)
vol=modal.Volume.from_name('noeul-judge',create_if_missing=True)
A="""You are a careful native-English editor checking Christian teaching texts. Three samples show the HOUSE VOICE: the spoken lecture manuscripts of one teacher.

=== HOUSE VOICE SAMPLES ===
%s
=== END OF SAMPLES ===

Below is a passage with numbered sentences. You are not told who wrote it. Flag a sentence only when it has a real problem under one of these items:
- "voice": it clearly does not sound like the same teacher as the samples (different register, tone or way of speaking). Different content is not a problem.
- "ai": it sounds written by an AI: stock phrases, inflated or slogan-like wording, neat balanced contrasts, empty closing lines.
- "word": an educated American or British speaker would not use this word, phrase or structure: wrong or odd word choice, unnatural collocation, wrong article or preposition, translated-sounding structure.
Do not flag for opinions, religious content, Bible quotations, plainness or repetition typical of speech, or only because you would phrase it another way. Most sentences may be fine.
Answer with JSON only: {"flags":[{"n":<sentence number>,"item":"voice"|"ai"|"word","why":"<under 15 words>","fix":"<your corrected sentence, changing as little as possible>"}]}

Passage:
"""
B="""You are a careful native-English editor in a discussion with another editor. The text is Christian teaching in the plain spoken voice of one lecturer.
Passage:
%s

Sentence under discussion: %s

%s

Weigh the other editor's view honestly. Agree if they are right, and hold your view if they are not. Change a sentence only for a real problem (not the lecturer's voice, sounds like AI, or not what an American or British speaker would say), because every change must be recorded again.
Answer with JSON only: {"final":"keep"|"change","why":"<under 25 words, answering the other editor>","fix":"<corrected sentence, or empty if keep>"}"""
@app.function(gpu='A100-40GB',cpu=3.,memory=32*1024,timeout=55*60,max_containers=1,retries=0,volumes={'/out':vol})
def council(J):
    import subprocess,time,re,signal,urllib.request as U
    from concurrent.futures import ThreadPoolExecutor
    t0=time.time();R={'seconds':{}};left=lambda:50*60-(time.time()-t0)
    def save():
        json.dump(R,open('/out/회의결과.json','w'),ensure_ascii=False);vol.commit()
    def why(m):
        L=open('/tmp/v.log',errors='replace').read().split('\n');k=[i for i,l in enumerate(L) if re.search(r'Error|error:|CUDA|Traceback|driver',l)]
        keep=sorted({j for i in k[:12] for j in range(i-1,i+4) if 0<=j<len(L)});t=m+'\n'+subprocess.run(['nvidia-smi'],capture_output=True,text=True).stdout[:900]+'\n'.join(L[j][:400] for j in keep)[:9000]+'\n...\n'+'\n'.join(L)[-1500:]
        print(t,flush=True);return t
    def serve(m):
        log=open('/tmp/v.log','w');c=['vllm','serve',m,'--max-model-len','8192','--gpu-memory-utilization','0.92','--max-num-seqs','48','--port','8000']
        if m==G:c+=['--reasoning-parser','gemma4','--limit-mm-per-prompt','{"image":0,"audio":0,"video":0}']
        p=subprocess.Popen(c,stdout=log,stderr=log,start_new_session=True);s=time.time()
        while 1:
            try:U.urlopen('http://127.0.0.1:8000/health',timeout=3);break
            except Exception:
                if p.poll() is not None or time.time()-s>720:stop(p);raise RuntimeError(why(m))
                time.sleep(5)
        print(m,'준비',round(time.time()-t0),flush=True);return p
    def stop(p):
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.wait();time.sleep(8)
    def ask(m,q):
        b=dict(model=m,temperature=0,seed=1,max_tokens=3500,messages=[dict(role='user',content=q)])
        if m==G:b['chat_template_kwargs']={'enable_thinking':True}
        else:b['reasoning_effort']='medium'
        for _ in range(2):
            if left()<30:return None
            try:
                r=json.load(U.urlopen(U.Request('http://127.0.0.1:8000/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=400))['choices'][0]['message']['content'] or ''
                x=re.search(r'\{.*\}',r,re.S)
                if x:return json.loads(x.group(0))
            except Exception:pass
    P=A%('\n\n'.join(J['ref']));num=lambda s:'\n'.join(f'{i+1}. {x}' for i,x in enumerate(s));L=J['T']+J['F']
    def first(m):
        """먼저 8토막으로 답이 나오는지 보고, 96토막마다 저장한다"""
        x=[];a=time.time()
        with ThreadPoolExecutor(48) as e:
            for i,j in [(0,8)]+[(k,k+96) for k in range(8,len(L),96)]:
                x+=list(e.map(lambda t:ask(m,P+num(t['s'])),L[i:j]));R['partial']=x;save();print('답',sum(y is not None for y in x),'/',len(x),'초',round(time.time()-a),flush=True)
                if i==0 and not any(x):raise RuntimeError('첫 8토막에 답이 없음')
        return x
    def table(x):
        S={}
        for g in sorted({t['g'] for t in L}):
            X=[(t,r) for t,r in zip(L,x) if t['g']==g and r];n=sum(len(t['s']) for t,_ in X) or 1
            S[g]=dict(passages=len(X),sentences=n,**{k:round(100-100*len({(i,f.get('n')) for i,(t,r) in enumerate(X) for f in r.get('flags') or [] if f.get('item')==k})/n,1) for k in('voice','ai','word')})
        return S
    def debate(m,me,other):
        """엇갈린 문장마다 상대의 이유를 보여 주고 다시 묻는다"""
        q=[]
        for i,t in enumerate(L):
            if t['g']!='fw' or not R[me][i] or not R[other][i]:continue
            a={f.get('n'):f for f in R[me][i].get('flags') or []};b={f.get('n'):f for f in R[other][i].get('flags') or []}
            for n in sorted(set(a)^set(b),key=str):
                if not isinstance(n,int) or not 1<=n<=len(t['s']):continue
                say=lambda f,who:f"{who} flagged it ({f.get('item')}): {f.get('why')} Suggested: {f.get('fix')}"
                v=(say(a[n],'You')+'\nThe other editor sees no problem with it.') if n in a else 'You saw no problem with it.\n'+say(b[n],'The other editor')
                q.append((i,n,B%(num(t['s']),t['s'][n-1],v)))
        with ThreadPoolExecutor(48) as e:z=list(e.map(lambda x:ask(m,x[2]),q))
        return [dict(i=i,n=n,r=r) for (i,n,_),r in zip(q,z)]
    try:
        for m,n in((G,'google'),):
            try:
                p=serve(m);a=time.time();R[n]=first(m);R['seconds'][n]=time.time()-a;R[n+'_table']=table(R[n]);print(n+'_table',json.dumps(R[n+'_table']),'채점 초',round(time.time()-a),'토막',len(L),flush=True);save()
                if n=='openai' and 'google' in R:R['openai2']=debate(O,'openai','google');save()
                stop(p)
            except Exception as x:R[n+'_error']=str(x);save()
        if 'google' in R and 'openai' in R and left()>420:p=serve(G);R['google2']=debate(G,'google','openai');save();stop(p)
    except Exception as x:R['error']=str(x)
    R['seconds']['all']=time.time()-t0;save();return R
@app.local_entrypoint()
def main():
    H=os.path.dirname(os.path.abspath(__file__));r=council.remote(json.load(open(H+'/council.json')))
    json.dump(r,open(H+'/회의결과.json','w'),ensure_ascii=False)
    print(r.get('error') or 'ok');print(json.dumps({k:r.get(k) for k in('openai_table','google_table','seconds')},ensure_ascii=False))
