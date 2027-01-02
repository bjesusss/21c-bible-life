"""새로 완성된 녹음을 새 주소에 올릴 준비를 한다.
python3 deploy/sync.py prepare : 녹음 폴더를 받아 배포 폴더를 만들고, 바뀐 것이 있으면 올릴 이름을 알려 준다
python3 deploy/sync.py upload <열쇠 이름> <묶음 이름> : 파일을 올리고 전체 목록을 전달용 Worker에 맡긴다
python3 deploy/sync.py check <묶음 이름> : 새 주소에 그대로 나왔는지 본다
올린 녹음이 빠지거나, 말없이 바뀌는 배포는 만들지 않는다."""
import concurrent.futures as cf, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
W = pathlib.Path(os.environ.get('CF_WORK', '/tmp/cf'))
SRC = pathlib.Path('/mnt/project-files/말씀의삶-앱/녹음-앱용')
SRCS = [SRC, SRC.with_name('녹음-앱용-영어')]  # 영어는 이름 앞에 en-. 폴더마다 자기 voice.json이 있어 서로 덮어쓰지 않는다
SITE, RELAY = 'https://21c-bible-life.pages.dev', 'https://noeul-deploy.jesuswaymaker.workers.dev/'


def get(url, headers={}, data=None):
    r = urllib.request.Request(url, data, {'User-Agent': 'site-upload/1', **headers}, method='PUT' if data else 'GET')
    return urllib.request.urlopen(r, timeout=60).read()


def live():
    """지금 새 주소에 있는 녹음 목록. 읽지 못하면 멈춘다(빈 것으로 여기면 녹음이 빠질 수 있다)"""
    return json.loads(get(f'{SITE}/audio/voice.json?t={time.time()}'))


def sound(man, k):
    return {p: h for p, h in man.items() if p == f'/audio/{k}.json' or p.startswith(f'/voice/{k}/')}


def prepare():
    rec = W / 'rec'
    (rec / 'audio').mkdir(parents=True, exist_ok=True)
    srcs = [d for d in SRCS if (d / 'audio/voice.json').exists()]
    if SRC not in srcs:
        raise SystemExit('멈춤: 한글 녹음 목록을 읽지 못함')
    src = [f for d in srcs for f in sorted(d.glob('*.m4a')) if f.name[0] != '.' and f.name.startswith('en-') == (d != SRC)]  # 점으로 시작하면 쓰는 중
    size = {f.name: f.stat().st_size for f in src}
    time.sleep(12)  # 쓰는 중인 파일은 크기가 바뀐다
    table = {k: v for d in srcs for k, v in json.loads((d / 'audio/voice.json').read_text()).items() if k.startswith('en-') == (d != SRC)}
    # 글이 바뀐 편의 옛 녹음(stale.json: 이름과 옛 글자 수)은 올리지 않는다. 파일은 폴더에 그대로 두고, 새 녹음이 와서 글자 수가 달라지면 저절로 올라간다
    old = live()
    stale = {k for k, n in json.loads((HERE / 'stale.json').read_text()).items() if table.get(k, old.get(k, n)) == n}
    table = {k: v for k, v in table.items() if k not in stale}
    if (W / 'wait').exists():  # 아직 넣지 않을 녹음(이름의 꼴). 이미 올린 것은 그대로 둔다
        rule = re.compile((W / 'wait').read_text().strip())
        skip = [k for k in table if k not in old and rule.fullmatch(k)]
        table = {k: v for k, v in table.items() if k not in skip}
        print(f'기다리라고 적어 둔 녹음 {len(skip)}편은 넣지 않음')
    names, late, jobs = set(), [], []
    for f in src:
        if f.stem not in table:  # 검사 중: 이미 올린 것이 있으면 아래에서 그대로 둔다
            continue
        s = f.stat()
        t = f.parent / 'audio' / (f.stem + '.json')
        if s.st_size != size[f.name] or not s.st_size or not t.exists():
            late.append(f.stem)
            continue
        d = rec / f.name
        if not d.exists() or d.stat().st_size != s.st_size or d.stat().st_mtime < s.st_mtime:
            jobs.append((f, d, t))
            continue
        shutil.copy(t, rec / 'audio' / t.name)
        names.add(f.stem)

    def take(j):  # 받은 뒤 소리가 있는지 보고 바꾼다. 깨진 것이면 앞서 받은 것을 그대로 둔다
        f, d, t = j
        n = d.with_suffix('.part')
        shutil.copy(f, n)
        p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', n], capture_output=True, text=True)
        if 'aac' not in p.stdout:
            n.unlink()
            return late.append(f.stem + '(깨짐)')
        n.rename(d)
        shutil.copy(t, rec / 'audio' / t.name)
        names.add(f.stem)
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(take, jobs))
    drop = stale | (set((W / 'drop').read_text().split()) if (W / 'drop').exists() else set())  # 일부러 내릴 녹음의 이름
    hold = sorted(k for k in old.keys() - names - drop if (rec / f'{k}.m4a').exists() and (rec / f'audio/{k}.json').exists())
    names = (names | set(hold)) - drop
    table.update({k: old[k] for k in hold})
    (rec / 'audio/voice.json').write_text(json.dumps(table))
    for f in rec.glob('*.m4a'):
        if f.stem not in names:
            f.unlink()
    if hold:
        print(f'목록에서 빠졌지만 올라간 녹음을 그대로 두는 것 {len(hold)}편: {hold}')
    lost = sorted(old.keys() - names - drop)
    if lost:
        raise SystemExit(f'멈춤: 이미 올린 녹음 {len(lost)}편이 폴더에 없습니다: {lost[:10]}')
    subprocess.run([sys.executable, HERE / 'build.py', W / 'site', rec], check=True)
    man = json.loads((W / 'manifest.json').read_text())
    b = json.dumps({'manifest': man, 'headers': (W / '_headers').read_text()})
    name = 'm-' + hashlib.sha256(b.encode()).hexdigest()[:12]
    (W / f'{name}.json').write_text(b)
    done = W / 'deployed'
    # 이미 올린 녹음의 소리나 시각이 바뀌면 멈춘다. 일부러 바꾼 편은 이름을 $CF_WORK/replace 에 적는다
    if done.exists() and (W / f'{done.read_text()}.json').exists():
        was = json.loads((W / f'{done.read_text()}.json').read_text())['manifest']
        allow = drop | (set((W / 'replace').read_text().split()) if (W / 'replace').exists() else set())
        diff = sorted(k for k in old.keys() - allow if sound(was, k) != sound(man, k))
        if diff:
            raise SystemExit(f'멈춤: 이미 올린 녹음 {len(diff)}편이 바뀌었습니다: {diff[:10]}')
    same = done.exists() and done.read_text() == name
    print(f'녹음 {len(names)}편 (새로 더함 {len(names - old.keys())}편), 아직 덜 온 것 {late}')
    print('바뀐 것 없음' if same else f'올릴 묶음 {name} 파일 {len(man)}개')


def upload(jwtname, name):
    key = {'x-key': (W / 'key').read_text().strip()}
    for i in range(12):
        try:
            (W / 'jwt').write_text(json.loads(get(RELAY + jwtname, key))['jwt'])
            break
        except urllib.error.HTTPError:
            time.sleep(5)
    else:
        raise SystemExit('열쇠를 받지 못함')
    subprocess.run([sys.executable, HERE / 'upload.py', W / 'files.json', W / 'jwt'], check=True)
    (W / 'jwt').unlink()
    print(get(RELAY + name, key, (W / f'{name}.json').read_bytes()).decode())


def check(name):
    want = json.loads((W / 'site/audio/voice.json').read_text())
    for i in range(30):
        if live() == want:
            break
        time.sleep(3)
    else:
        raise SystemExit('새 주소의 녹음 목록이 다릅니다')
    man, bad = json.loads((W / f'{name}.json').read_text())['manifest'], []
    lists = [p for p in man if p.endswith('.m3u8')]

    def one(p):
        try:
            return get(SITE + p) == (W / 'site' / p[1:]).read_bytes()
        except Exception:
            return False
    with cf.ThreadPoolExecutor(6) as ex:
        bad = lists
        for i in range(6):  # 새로 올린 직후에는 잠시 안 열리는 것이 있어 다시 본다
            bad = [p for p, ok in zip(bad, ex.map(one, bad)) if not ok]
            if not bad:
                break
            time.sleep(10)
    if bad:
        raise SystemExit(f'열리지 않는 녹음 {len(bad)}: {bad[:5]}')
    (W / 'deployed').write_text(name)
    print(f'새 주소에서 녹음 {len(want)}편 확인')


{'prepare': prepare, 'upload': upload, 'check': check}[sys.argv[1]](*sys.argv[2:])
