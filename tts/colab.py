"""구글 Colab GPU에서 강의 원고를 녹음한다. colab.py 묶음.json 목소리.pt 결과폴더 ...
녹음은 gpu.py가 하고, 여기서는 켜고 지켜보기만 한다. 조각 하나가 끝날 때마다 드라이브에 저장되어 끊겨도 남는다."""
import sys,os,subprocess,time,shutil
HERE=os.path.dirname(os.path.abspath(__file__));OUT=sys.argv[3]+'/원고';os.makedirs(OUT,exist_ok=True)
if shutil.disk_usage(OUT).free<8e8:print('방식: 드라이브 빈 공간이 0.8GB보다 적어 멈춥니다');sys.exit()
LOG=OUT+'/progress0.txt';pos=os.path.getsize(LOG) if os.path.exists(LOG) else 0;done=lambda:sum(f.endswith('.json') for f in os.listdir(OUT));t0=time.time();tail=b''
print('방식: 원고 녹음. 이미 저장된 조각',done(),flush=True)
for go in range(12):
    p=subprocess.Popen([sys.executable,'-W','ignore',HERE+'/gpu.py',*sys.argv[1:3],OUT],stdout=subprocess.DEVNULL,stderr=open('/tmp/gerr.txt','w'),env={**os.environ,'WORK':'/content/gw','ROT':os.environ.get('ROT','0.5')})
    last=0
    while True:
        r=p.poll()
        try:
            with open(LOG,'rb') as f:f.seek(pos);z=f.read()
        except OSError:z=b''
        if z:
            pos+=len(z)
            for l in z.decode('utf8','ignore').splitlines():
                if any(w in l for w in ('시작','준비','오류','끝','묶음 1:','멈춰')):print('소리 녹음:',l,flush=True)
        if time.time()-last>120:last=time.time();print(f'소리 저장된 조각 {done()}개, {(time.time()-t0)/60:.0f}분째',flush=True)
        if r is not None:break
        if shutil.disk_usage(OUT).free<4e8:p.kill();subprocess.run(['pkill','-9','-f','tts/gpu.py']);print('소리 드라이브가 거의 차서 멈춥니다. 만든 조각은 저장되어 있습니다',flush=True);sys.exit(0)
        time.sleep(10)
    if r==0:print('소리 모두 끝났습니다');sys.exit(0)
    print('소리 녹음을 다시 켭니다',r,flush=True);subprocess.run(['pkill','-9','-f','tts/gpu.py']);time.sleep(5)
sys.stderr.write(open('/tmp/gerr.txt').read()[-1500:]);sys.exit(1)
