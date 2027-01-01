"""깃허브 밖의 컴퓨터(작업 컴퓨터, 맥북)에서 대기열의 편을 가져와 run.py의 many()로 만든다. 깃허브와 같은 방법, 같은 검사, 겹치지 않음.
mac.py 작업폴더 [시험할 편 ...]. 작업폴더: 번호(대기열 번호), lock(key, v1.pt, mean.npy), models. 결과는 작업폴더/완성"""
import os,sys,json,time,threading,shutil,glob,tarfile,urllib.request as U,uuid,subprocess
H=os.path.dirname(os.path.abspath(__file__));W=os.path.abspath(sys.argv[1]);ids=sys.argv[2:];CODE=open(W+'/번호').read().strip();ME=os.environ.get('NAME','home')+'-'+uuid.uuid4().hex[:6];OUT=W+'/완성';os.makedirs(OUT,exist_ok=True)
say=lambda *a:print(time.strftime('%H:%M',time.gmtime(time.time()+32400)),*a,flush=True)
os.environ.update(GITHUB_RUN_ID=ME,N='1',T0=str(time.time()));os.environ.setdefault('MODELS',W+'/models');sys.argv=['run.py','seed']
def call(p,**b):
    for t in range(8):
        try:return json.load(U.urlopen(U.Request('https://noeul-queue.jesuswaymaker.workers.dev'+p,json.dumps({'code':CODE,'who':ME,**b}).encode(),{'content-type':'application/json','user-agent':'noeul-home'}),timeout=60))
        except Exception:
            if t==7:raise
            time.sleep(min(120,4*2**t))
src=open(H+'/run.py').read().rsplit('\nmain()',1)[0];src=src.replace("open('/proc/cpuinfo').read()","(open('/proc/cpuinfo').read() if os.path.exists('/proc/cpuinfo') else '')").replace("KEY='/tmp/lock/key'",f"KEY={W+'/lock/key'!r}").replace("'/tmp/lock/",f"'{W}/lock/").replace("'/tmp/w/list.json'",f"{W+'/w/list.json'!r}")
g={'__file__':H+'/run.py','__name__':'r'};exec(compile(src,'run.py','exec'),g);g.update(W=W+'/w',UP=W+'/up',LIM=1e12);size={r[0]:r[3] for r in json.load(open(H+'/list.json'))}
while True:
    if os.path.exists(W+'/멈춤'):say('멈춤 파일이 있어 마칩니다');break
    J=ids or call('/gtake',n=int(os.environ.get('TAKE','3300')),lease=1080).get('jobs',[])
    if not J:say('남은 일이 없습니다');break
    shutil.rmtree(W+'/up',ignore_errors=True);g['ST'].update(Z={},best={});shutil.rmtree(W+'/w',ignore_errors=True);os.makedirs(W+'/up');os.makedirs(W+'/w',exist_ok=True);t=time.time();end=threading.Event();say('맡은 편',J)
    def beat():
        while not end.wait(240):
            if time.time()-g['LAST'][0]>g['STALL']+120:say('멈춤: 처음부터 다시 켬');os.execv(sys.executable,[sys.executable,'-W','ignore',H+'/mac.py',W])
            try:ids or call('/gfail',beat=1)
            except Exception:pass
    threading.Thread(target=beat,daemon=True).start()
    try:
        R=g['many']([dict(id=i,n=size.get(i,900)) for i in J])
        for m in R:
            for x in('.flac','.json','.m4a'):shutil.copy(f'{W}/w/m/p-{m["id"]}/{m["id"]}{x}',OUT+'/.t');os.replace(OUT+'/.t',f'{OUT}/{m["id"]}{x}')
        if not ids:call('/gdone',list=[dict(id=m['id'],sec=m['sec'],flag=m['flag'],note=(m['note']+' ' if m['note'] else '')+os.environ.get('NAME','home')+' 컴퓨터') for m in R])
        say('완성',[(m['id'],m['flag'],m['like']) for m in R],f'{sum(size.get(i,900) for i in J)}자에 {time.time()-t:.0f}초')
    except Exception as e:
        say('실패',type(e).__name__,str(e)[:200]);ids or call('/gfail');end.set();time.sleep(60)
        if ids:break
        continue
    finally:end.set()
    if ids:break
