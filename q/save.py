"""검사를 통과한 편을 잠근 파일(이름.enc) 그대로 audio 릴리스에 올린다. Claude 없이 돈다. 사용자가 2027-01-02에 허락함"""
import json,os,re,time,shutil,subprocess,urllib.request as U,zipfile,datetime as D
R='repos/'+os.environ['GITHUB_REPOSITORY'];Q='https://noeul-queue.jesuswaymaker.workers.dev/done.json';T0=time.time()
def gh(*a):return subprocess.run(['gh',*a],check=True,capture_output=True,text=True).stdout
nm=lambda i:i[:-2]+'-s' if i.endswith('-n') else i   # 폐기한 첫 번째 것(-n)과 섞이지 않게 새 요약은 -s로 올린다
def have():
    r=json.loads(gh('api',R+'/releases/tags/audio'))['id'];o={};p=1
    while True:
        L=json.loads(gh('api',f'{R}/releases/{r}/assets?per_page=100&page={p}'))
        for a in L:o[a['name']]=D.datetime.fromisoformat(a['updated_at'].replace('Z','+00:00')).timestamp()
        if len(L)<100:return o
        p+=1
def once():
    q=json.load(U.urlopen(U.Request(Q,headers={'user-agent':'noeul-save'}),timeout=60));h=have();G={};n=0;bad=0
    for j in q['done']:
        if re.fullmatch(r'[\w-]+',j['id']) and re.fullmatch(r'\d+',j['art'] or '') and h.get(nm(j['id'])+'.enc',0)<j['upd']:G.setdefault(j['art'],[]).append(j['id'])
    for art,ids in G.items():
        shutil.rmtree('/tmp/s',ignore_errors=True);os.makedirs('/tmp/s')
        try:
            with open('/tmp/s/a.zip','wb') as f:subprocess.run(['gh','api',f'{R}/actions/artifacts/{art}/zip'],check=True,stdout=f)
            z=zipfile.ZipFile('/tmp/s/a.zip')
            for i in ids:
                with z.open(i+'.enc') as s,open(f'/tmp/s/{nm(i)}.enc','wb') as d:shutil.copyfileobj(s,d)
                gh('release','upload','audio',f'/tmp/s/{nm(i)}.enc','--clobber','-R',os.environ['GITHUB_REPOSITORY']);n+=1
        except Exception as e:bad+=1;print('못 올림',art,ids,type(e).__name__,str(getattr(e,'stderr','') or '')[:200],flush=True)
    print(time.strftime('%H:%M:%S'),'올림',n,'못 올림',bad,'남은 녹음',q['left'],flush=True);return q['left']==0 and not bad
while time.time()-T0<5.5*3600:
    try:
        if once():break
    except Exception as e:print('다시 해 봄',type(e).__name__,str(getattr(e,'stderr','') or e)[:200],flush=True)
    time.sleep(900)
