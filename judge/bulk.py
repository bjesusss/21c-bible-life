"""영어 글 전체를 구글 공개 모델(Gemma 4 31B)이 여러 대에서 나눠 채점한다. council.py와 같은 물음, 같은 설정.
맥북에서: modal run judge/bulk.py --n 4   --n은 대 수, 첫 시험은 1대. 결과는 judge/전체결과.json.gz (묶음마다 바로 저장, 볼륨 noeul-judge에도 남음)
한 대마다 많아야 LIMIT분에서 스스로 멈춘다. 다시 시도하지 않는다."""
import modal,os,json,gzip,re
G='google/gemma-4-31B-it-qat-w4a16-ct';O='openai/gpt-oss-20b'
# council.py와 같은 그림을 써서 다시 내려받지 않는다
image=(modal.Image.debian_slim(python_version='3.12').pip_install('vllm==0.26.0','transformers==5.14.1','huggingface_hub')
 .run_commands(*[f"python -c \"from huggingface_hub import snapshot_download as d;d('{m}',ignore_patterns=['original/*','metal/*'])\"" for m in(O,G)])
 .pip_install('flashinfer-jit-cache==0.6.14',extra_options='--index-url https://flashinfer.ai/whl/cu130 --no-deps').env({'VLLM_USE_FLASHINFER_SAMPLER':'0'}))
app=modal.App('noeul-bulk',image=image)
vol=modal.Volume.from_name('noeul-judge',create_if_missing=True)
A="""You are a native-English editor of Christian teaching texts. The samples below are lecture manuscripts written by a native English speaker. They are the standard and each of them scores 100.

=== SAMPLES (score 100) ===
%s
=== END OF SAMPLES ===

Score the passage below against the samples. You are not told who wrote it. Any way of writing that the samples also use (loose connections, repetition, shifts of pronoun or tense, short fragments, unusual wording) must NOT lower a score. Ignore the topic, religious content and Bible quotations.
- "feel": 0-100, how much it sounds like the same teacher as the samples.
- "ai": 0-100, 100 = nothing sounds written by an AI (stock phrases, slogans, neat balanced contrasts, polished closing lines).
- "word": 0-100, 100 = every word and phrase is what an American or British speaker would use, judged by the samples.
For each score under 97 list the sentences that lowered it.
Answer with JSON only: {"feel":n,"ai":n,"word":n,"flags":[{"n":<sentence number>,"item":"feel"|"ai"|"word","why":"<under 15 words>"}]}

Passage:
"""

@app.function(gpu='A100-40GB',cpu=3.,memory=32*1024,timeout=32*60,max_containers=8,retries=0,volumes={'/out':vol})
def grade(x):
    import subprocess,time,re,urllib.request as U
    from concurrent.futures import ThreadPoolExecutor
    k,ref,L=x;t0=time.time();log=open('/tmp/v.log','w')
    p=subprocess.Popen(['vllm','serve',G,'--max-model-len','8192','--gpu-memory-utilization','0.92','--max-num-seqs','64','--port','8000','--reasoning-parser','gemma4','--limit-mm-per-prompt','{"image":0,"audio":0,"video":0}'],stdout=log,stderr=log)
    while 1:
        try:U.urlopen('http://127.0.0.1:8000/health',timeout=3);break
        except Exception:
            if p.poll() is not None or time.time()-t0>720:return dict(k=k,error='\n'.join([l for l in open('/tmp/v.log').read().split('\n') if re.search('Error|error|ERROR|memory',l)][:40])[:6000],one=[])
            time.sleep(5)
    t1=time.time();P=A%('\n\n'.join(ref))
    def ask(t):
        b=dict(model=G,temperature=0,seed=1,max_tokens=3500,chat_template_kwargs={'enable_thinking':True},messages=[dict(role='user',content=t.get('q') or P+'\n'.join(f'{i+1}. {s}' for i,s in enumerate(t['s'])))])
        for _ in range(2):
            if time.time()-t0>28*60:return dict(g=t['g'],id=t['id'],r=None)
            try:
                r=json.load(U.urlopen(U.Request('http://127.0.0.1:8000/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=400))['choices'][0]['message']['content'] or ''
                m=re.search(r'\{.*\}',r,re.S)
                if m:return dict(g=t['g'],id=t['id'],r=json.loads(m.group(0)))
            except Exception:pass
        return dict(g=t['g'],id=t['id'],r=None)
    one=[];cut=[L[:8]]+[L[i:i+96] for i in range(8,len(L),96)]
    for part in cut:
        with ThreadPoolExecutor(64) as e:one+=list(e.map(ask,part))
        R=dict(k=k,load=t1-t0,run=time.time()-t1,one=one)
        with gzip.open(f'/out/new100-{k}.json.gz','wt') as f:json.dump(R,f,ensure_ascii=False)
        vol.commit();print(len(one),'/',len(L),'빈 답',sum(x['r'] is None for x in one),round(R['run']),'초',flush=True)
        if len(one)<=8 and sum(x['r'] is None for x in one)>3:R['error']='첫 8토막에서 답이 비어 멈춤';break
    p.kill();return R
@app.local_entrypoint()
def main(n:int=1,sets:str='new'):
    H=os.path.dirname(os.path.abspath(__file__));J=json.load(open(H+'/council.json'));F=json.load(open(H+'/new100.json'))
    L=[t for g in sets.split(',') for t in F if t['g'].split('-')[0]==g];R=[]
    for r in grade.map([(k,[re.sub(r'^\[본 \d+\] ','',x) for x in json.load(open(H+'/ref100.json'))],L[k::n]) for k in range(n)],order_outputs=False,return_exceptions=True):
        if isinstance(r,Exception):print('오류',str(r)[:300]);continue
        R.append(r);print(r['k'],len(r['one']),sum(x['r'] is None for x in r['one']),round(r.get('load',0)),round(r.get('run',0)),(r.get('error') or '')[:3000],flush=True)
        with gzip.open(H+'/전체결과.json.gz','wt') as f:json.dump(R,f,ensure_ascii=False)
    from collections import defaultdict
    K=defaultdict(list)
    for r in R:
        for x in r['one']:
            if x['r'] and all(isinstance(x['r'].get(a),(int,float)) for a in('feel','ai','word')):K[x['g']].append(x['r'])
    print('new100_table',{g:[len(v)]+[round(sum(y[a] for y in v)/len(v),1) for a in('feel','ai','word')]+[sum(min(y['feel'],y['ai'],y['word'])>=97 for y in v)] for g,v in K.items()})
