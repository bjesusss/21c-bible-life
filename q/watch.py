"""10분마다: 멈춘 녹음을 다시 켜고, 상태를 진행 화면에 적는다. Claude 없이 돈다."""
import json,os,time,urllib.request as U
R='https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY'];Q='https://noeul-queue.jesuswaymaker.workers.dev'
T0=time.time()
def call(u,d=None,h={},m=None):
    r=U.Request(u,None if d is None else json.dumps(d).encode(),{'content-type':'application/json','user-agent':'noeul-watch',**h},method=m)
    with U.urlopen(r,timeout=60) as f:b=f.read();return json.loads(b) if b else {}
def gh(p,d=None,m=None):return call(R+p,d,{'authorization':'Bearer '+os.environ['GH'],'accept':'application/vnd.github+json'},m)
def q(d):
    t=call(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+'&audience=noeul-queue',None,{'authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})['value']
    return call(Q+'/watch',d,{'authorization':'Bearer '+t})
def once():
    ext=[];act=''
    for name,i in json.load(open('q/watch.json')):
        r=gh(f'/actions/runs/{i}');J=[j for j in gh(f'/actions/runs/{i}/jobs?per_page=100')['jobs'] if j['name']!='plan']
        d=sum(j['conclusion']=='success' for j in J);b=sum(j['conclusion'] in('failure','timed_out','cancelled') for j in J)
        ext.append({'name':name,'run':i,'text':f'컴퓨터 {len(J)}대 가운데 {sum(j["status"]=="in_progress" for j in J)}대 도는 중, {d}대 끝남'+(f', {b}대 멈춤(열쇠가 필요해 저절로 켜지 못함)' if b else '')})
    s=q({});w=gh('/actions/workflows/queue.yml/runs?per_page=1')['workflow_runs']
    # 사람이 멈춘(cancelled) 실행은 다시 켜지 않는다
    if s['open'] and s['left'] and w and w[0]['status']=='completed' and w[0]['conclusion']!='cancelled' and w[0]['run_attempt']<12:
        gh(f'/actions/runs/{w[0]["id"]}/rerun',{}, 'POST');act=f'녹음이 끊겨 다시 켰습니다. 남은 {s["left"]}개'
    q({'save':1,'ext':ext,'act':act});print(time.strftime('%H:%M:%S'),s,act,flush=True)
bad=0
while time.time()-T0<5.6*3600:
    a=time.time()
    try:once();bad=0
    except Exception as e:
        bad+=1;print('확인 실패',bad,type(e).__name__,getattr(e,'code',''),flush=True)
    time.sleep(max(5,(600 if not bad else 120)-(time.time()-a)))
