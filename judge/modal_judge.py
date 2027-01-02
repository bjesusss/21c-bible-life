"""영어 글이 원어민 글 같은지 가리고 채점한다(OpenAI가 공개한 gpt-oss-20b, 모달 A10 한 대).
맥북에서: modal run judge/modal_judge.py   결과는 judge/결과.json.  많아야 75분, 약 1.7달러에서 스스로 멈춘다. 다시 시도하지 않는다.
먼저 시험 묶음을 채점해 원어민 글과 고치기 전 글을 가르는지 보고, 가를 때만 나머지를 이어서 채점한다."""
import modal,os,json
M='openai/gpt-oss-20b'
image=(modal.Image.debian_slim(python_version='3.12').pip_install('vllm==0.10.2','transformers>=4.55.2,<5','huggingface_hub')
 .run_commands(f"python -c \"from huggingface_hub import snapshot_download as d;d('{M}',ignore_patterns=['original/*','metal/*'])\""))
app=modal.App('noeul-judge',image=image)
A="""You are a strict native-English copy editor. Below is a short passage with numbered sentences. You are not told who wrote it. It may be by a native speaker, or by someone writing in a second language, or translated.
For each sentence decide whether an educated native speaker could have written it exactly as it stands. Mark it bad only for a real problem of language: wrong or odd word choice, unnatural collocation, wrong article or preposition, translated-sounding structure, or unclear reference. Do not mark a sentence for its opinions, topic, religious content, plainness, or old-fashioned but correct English. Do not mark it just because you would phrase it another way.
Answer with JSON only: {"bad":[{"n":<sentence number>,"why":"<under 15 words>"}],"native":<0-100, how likely a native speaker wrote this passage>,"ai":<0-100, how likely an AI wrote it>}

"""
B="""Two versions, A and B, say the same thing in English. Which one reads more like it was written by an educated native speaker, in natural plain English? Judge the language only.
Answer with JSON only: {"better":"A" or "B" or "same","why":"<under 20 words>"}

"""
@app.function(gpu='A10',cpu=3.,memory=20*1024,timeout=75*60,max_containers=1,retries=0)
def judge(J):
    import subprocess,time,re,sys,urllib.request as U
    from concurrent.futures import ThreadPoolExecutor
    t0=time.time();log=open('/tmp/v.log','w')
    p=subprocess.Popen(['vllm','serve',M,'--max-model-len','8192','--gpu-memory-utilization','0.92','--max-num-seqs','48','--port','8000'],stdout=log,stderr=log)
    while 1:
        try:U.urlopen('http://127.0.0.1:8000/health',timeout=3);break
        except Exception:
            if p.poll() is not None or time.time()-t0>900:return dict(error=open('/tmp/v.log').read()[-4000:])
            time.sleep(5)
    print('준비',round(time.time()-t0),flush=True)
    def ask(q):
        b=json.dumps(dict(model=M,temperature=0,seed=1,max_tokens=4000,reasoning_effort='medium',messages=[dict(role='user',content=q)])).encode()
        for _ in range(2):
            try:
                r=json.load(U.urlopen(U.Request('http://127.0.0.1:8000/v1/chat/completions',b,{'Content-Type':'application/json'}),timeout=400))['choices'][0]['message']['content'] or ''
                m=re.search(r'\{.*\}',r,re.S)
                if m:return json.loads(m.group(0))
            except Exception as e:x=e
    def one(t):return dict(n=t['n'],g=t['g'],id=t['id'],k=len(t['s']),r=ask(A+'\n'.join(f'{i+1}. {s}' for i,s in enumerate(t['s']))))
    def two(x):
        d,f=x;q=(d['b'],d['a']) if f else (d['a'],d['b']);r=ask(B+f'A:\n{q[0]}\n\nB:\n{q[1]}') or {};w=r.get('better')
        return dict(id=d['id'],f=f,w={'A':'before' if f else 'after','B':'after' if f else 'before'}.get(w,w),why=r.get('why'))
    R={}
    with ThreadPoolExecutor(48) as e:
        R['one']=list(e.map(one,J['T']));R['two']=list(e.map(two,[(d,f) for d in J['D'] for f in(0,1)]))
        S={}
        for g in sorted({t['g'] for t in J['T']}):
            X=[x for x in R['one'] if x['g']==g and x['r']];n=sum(x['k'] for x in X) or 1
            num=lambda k:round(sum(float(x['r'].get(k) or 0) for x in X)/(len(X) or 1),1)
            S[g]=dict(토막=len(X),문장=n,흠=round(100*sum(len(x['r'].get('bad') or []) for x in X)/n,1),원어민=num('native'),AI=num('ai'))
        b,a=S['before']['흠'],S['native']['흠'];S['가름']=False;R['시험']=S;print(json.dumps(S,ensure_ascii=False),flush=True)
        if S['가름']:
            R['full']=[]
            for i in range(0,len(J['F']),200):
                if time.time()-t0>68*60:break
                R['full']+=list(e.map(one,J['F'][i:i+200]));print(len(R['full']),round(time.time()-t0),flush=True)
    p.kill();return R
@app.local_entrypoint()
def main():
    H=os.path.dirname(os.path.abspath(__file__));r=judge.remote(json.load(open(H+'/tasks.json')))
    json.dump(r,open(H+'/결과.json','w'),ensure_ascii=False);print(r.get('error') or json.dumps(r['시험'],ensure_ascii=False),len(r.get('full',[])))
